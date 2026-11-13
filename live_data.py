"""Public operator readers. Only station/connector fields are retained.

Refresh is user-triggered, with a five-minute cache and no login/session data.
HTTP success is an observation, not an operator guarantee of live accuracy.
"""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import threading
import time
from geo import contains, distance

ROOT = Path(__file__).resolve().parent
LOCK = threading.Lock()
TTL = 300
URLS = {
 'kwatt': 'https://app.k-watt.uz/api/v1/core/charge-point-list/',
 'energo': 'https://api.energocharge.uz/partner-branching-service/api/v1/partners/points?page=0&size=300',
 'pulseev': 'https://api-prod.pulseev.uz/api/station/list/?latitude=41.3111&longitude=69.2797&distance_min=0.001&distance_max=90&vendor=pulseev&page_size=200',
}

def timestamp(): return datetime.now(timezone.utc).isoformat()

def number(value):
    try: return float(str(value).replace(' ', '').replace(',', '.'))
    except (TypeError, ValueError): return None

def epoch(value):
    try: return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
    except (TypeError, ValueError, AttributeError): return 0

def normalize(name, data, fetched):
    rows = data['results'] if name == 'kwatt' else data['content'] if name == 'energo' else data['data']
    if not isinstance(rows, list): raise ValueError('Invalid rows')
    result = []
    for row in rows:
        title = row.get('name') or row.get('label') or name
        if 'test' in title.lower() or 'тест' in title.lower(): continue
        lat, lon = number(row.get('latitude')), number(row.get('longitude'))
        if lat is None or lon is None: continue
        item = dict(operator=name, record_id=str(row['id']), name=title, address=row.get('address'),
                    lat=lat, lon=lon, source_url=URLS[name], fetched_at=fetched,
                    expires_at=epoch(fetched)+TTL, connectors=[], availability_scope='unknown',
                    available_count=None, total_count=None, power_kw=None,
                    reported_price=None, price_unit=None, raw_status=None)
        if name == 'kwatt':
            item['availability_scope'] = 'connector'
            for point in row['charge_points']:
                heartbeat = epoch(point.get('last_heartbeat'))
                for c in point['connectors']:
                    tariff = c.get('price') or {}
                    raw_status = c.get('status')
                    status = {'Available':'available','Charging':'busy','Preparing':'busy',
                              'Finishing':'busy','Reserved':'reserved','Unavailable':'unavailable',
                              'Faulted':'faulted'}.get(raw_status,'unknown')
                    if point.get('connected') is not True or point.get('status') is not True or c.get('disconnect_connector'):
                        status = 'unavailable'
                    elif not heartbeat or epoch(fetched)-heartbeat > 600 or heartbeat > epoch(fetched)+60:
                        status = 'unknown'
                    price = number(tariff.get('price_connector'))
                    if price is not None and price < 500: price = None
                    item['connectors'].append(dict(id=str(c['id']), type=c.get('type_connection_name'),
                        power_kw=number((c.get('power_name') or '').lower().replace('kw','')),
                        status=status, raw_status=raw_status, heartbeat=point.get('last_heartbeat'),
                        expires_at=min(item['expires_at'], heartbeat+600) if heartbeat else 0,
                        price=price, price_unit=tariff.get('price_type'),
                        discount_price_raw=c.get('discount_price'),
                        parking_price=tariff.get('price_parking'), parking_unit=tariff.get('price_parking_type'),
                        waiting_price=tariff.get('price_waiting'), waiting_unit=tariff.get('price_waiting_type')))
        elif name == 'energo':
            brief = row.get('brief') or {}
            item.update(availability_scope='site_count', available_count=brief.get('connectorsAvailable'),
                total_count=brief.get('connectorsTotal'), power_kw=number(brief.get('maxPower')),
                reported_price=brief.get('minPrice'), raw_status='active' if row.get('isActive') else 'inactive')
            names = {'GB_T_DC':'GB/T DC','GB_T_AC':'GB/T AC','CCS_2':'CCS2','IEC_62196_T1_COMBO':'CCS1', 'IEC_62196_T2':'Type 2'}
            item['connectors'] = [dict(type=names.get(c['tp'],c['tp']),status='unknown') for c in brief.get('connectors',[])]
        else:
            item.update(availability_scope='source_record', raw_status=row.get('status'), reported_price=row.get('price'))
        result.append(item)
    return result

def load_cache():
    try: return json.loads((ROOT/'snapshots/live_status.json').read_text())
    except (FileNotFoundError, ValueError): return {'sources':{}}

def fetch_json(url):
    p = subprocess.run(['curl','-sS','--fail','--max-time','25','-A','QuvvatMap/1.0 (public station map)',url],capture_output=True)
    if p.returncode: raise ValueError('Manba javob bermadi yoki kirish cheklangan')
    return json.loads(p.stdout)

def refresh():
    with LOCK:
        cache = load_cache()
        for name, url in URLS.items():
            previous = cache['sources'].get(name,{})
            if time.time()-epoch(previous.get('attempted_at')) < TTL: continue
            attempted = timestamp()
            try:
                data = fetch_json(url)
                records = normalize(name, data, timestamp())
                cache['sources'][name] = dict(attempted_at=attempted, success=True, records=records,
                    error=None, source_url=url, pagination_complete=(not data.get('next') and data.get('last',True)))
            except (ValueError, KeyError, TypeError, OSError) as exc:
                # Preserve old observations for provenance, never refresh their timestamps.
                cache['sources'][name] = dict(previous, attempted_at=attempted, success=False,
                    error='Yangilash muvaffaqiyatsiz; eski holat ishonchli deb ko‘rsatilmaydi.', source_url=url)
        path=ROOT/'snapshots/live_status.json';path.parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_suffix('.tmp');temp.write_text(json.dumps(cache,ensure_ascii=False,indent=2));temp.replace(path)
        return cache

def dataset():
    stations=json.loads((ROOT/'snapshots/stations_national.json').read_text())
    additional=ROOT/'snapshots/additional_sources.json'
    if additional.exists(): stations.extend(json.loads(additional.read_text()))
    cache=load_cache()
    by_source={key:s for s in stations for key in s['source_ids']}
    names={'kwatt':'K Watt','energo':'Energo','pulseev':'Pulse EV'}
    country=json.loads((ROOT/'snapshots/uzbekistan_boundary.geojson').read_text())['features'][0]['geometry']
    regions=json.loads((ROOT/'snapshots/uzbekistan_regions.geojson').read_text())['features']
    for name, source in cache['sources'].items():
        for record in source.get('records',[]):
            if not contains(country,record['lon'],record['lat']): continue
            key='operator:'+names[name]+':'+record['record_id']
            station=by_source.get(key)
            if not station:
                nearby=[(distance(s,record),s) for s in stations if s['operator']==name]
                nearest=min(nearby,key=lambda pair:pair[0],default=None)
                if nearest and nearest[0]<=30:
                    station=nearest[1]
                    station['source_ids'].append(key)
                    by_source[key]=station
            if not station:
                # New points use their source identity; avoid silently joining unrelated sites.
                station={k:record.get(k) for k in ('operator','name','address','lat','lon')}
                station.update(id=key,source_ids=[key],records=1,observations=[],
                    region=next((f['properties']['shapeName'] for f in regions if contains(f['geometry'],record['lon'],record['lat'])),'Aniqlanmadi'),
                    hours=None,phone=None,url=record['source_url'])
                stations.append(station);by_source[key]=station
            station.setdefault('live',[]).append(dict(record, refresh_ok=source.get('success',False)))
    # If a cached operator record disappeared in a complete newer response, mark it unknown.
    source_summary={name:{k:v for k,v in s.items() if k!='records'} | {'record_count':len(s.get('records',[]))} for name,s in cache['sources'].items()}
    logo_file=ROOT/'snapshots/operator_logos.json'
    logos=json.loads(logo_file.read_text()) if logo_file.exists() else {}
    return dict(stations=stations, sources=source_summary, logos=logos, served_at=timestamp(), ttl_seconds=TTL)

if __name__=='__main__':
    data=refresh()
    print(json.dumps({k:{'ok':v['success'],'records':len(v.get('records',[])),'error':v.get('error')} for k,v in data['sources'].items()},ensure_ascii=False))
