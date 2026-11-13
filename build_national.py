"""Merge observations into conservative 30 m, same-operator site groups.

All original observations and exclusions are retained. Counts are approximate
locations, not a certified national inventory or a count of working chargers.
"""
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from geo import contains, distance, operator

ROOT = Path(__file__).resolve().parent
SNAP = ROOT / 'snapshots'

def read(path):
    return json.loads(path.read_text())

def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2))

def main():
    boundary = read(SNAP / 'uzbekistan_boundary.geojson')['features'][0]['geometry']
    regions = read(SNAP / 'uzbekistan_regions.geojson')['features']
    observations = {}
    def put(record):
        observations[record['observation_id']] = record

    for r in read(SNAP / 'yandex_tashkent.json'):
        r = dict(r)
        r.update(observation_id='yandex:' + r.pop('id'), source='yandex', fetched_at=None,
                 source_url='https://search-maps.yandex.ru/v1/', status_as_reported=None,
                 price_uzs_per_kwh=None)
        r['operator'] = operator((r.get('name') or '') + ' ' + (r.get('url') or ''))
        put(r)
    for path in sorted((SNAP / 'national').glob('*region_*.json')):
        entry = read(path)
        for f in entry['features']:
            meta = f.get('properties', {}).get('CompanyMetaData', {})
            categories = meta.get('Categories', [])
            if not any('зарядки электромобилей' in c.get('name','').lower() for c in categories):
                continue
            if f.get('geometry', {}).get('type') != 'Point' or not meta.get('id'):
                continue
            lon, lat = f['geometry']['coordinates']
            put(dict(observation_id='yandex:'+meta['id'], source='yandex',
                source_url='https://yandex.com/maps/org/'+meta['id']+'/',
                fetched_at=entry['fetched_at'], name=meta.get('name'), address=meta.get('address'),
                lat=lat, lon=lon, url=meta.get('url'),
                phone=(meta.get('Phones') or [{}])[0].get('formatted'),
                hours=(meta.get('Hours') or {}).get('text'),
                operator=operator((meta.get('name') or '')+' '+(meta.get('url') or '')),
                status_as_reported=None, price_uzs_per_kwh=None))
    for original in read(SNAP / 'operator_sources.json')['records']:
        r = dict(original)
        r.update(observation_id='operator:'+r['operator']+':'+r['record_id'],
            source='operator', operator=operator(r['operator']), lat=r['latitude'], lon=r['longitude'],
            hours=r['opening_hours'], url=r['source_url'], phone=None)
        put(r)

    accepted, excluded = [], []
    for r in observations.values():
        reason = None
        if r.get('exclude_from_default_results'):
            reason = 'source_quality_flag'
        elif r['lat'] is None or r['lon'] is None:
            reason = 'missing_coordinates'
        elif not contains(boundary, r['lon'], r['lat']):
            reason = 'outside_boundary_review'
        elif r.get('status_as_reported') in ('construction', 'commissioning', 'inactive'):
            reason = 'not_active_at_source_fetch'
        if reason:
            excluded.append(dict(r, exclusion_reason=reason)); continue
        r['region'] = next((f['properties']['shapeName'] for f in regions if contains(f['geometry'], r['lon'], r['lat'])), 'Chegara yaqinida / aniqlanmadi')
        accepted.append(r)

    clusters = []
    for r in sorted(accepted, key=lambda r: (r['source'] != 'operator', r['observation_id'])):
        # Never merge unknown operators just because their points are nearby.
        candidates = [(distance(c, r), c) for c in clusters
                      if c['operator'] == r['operator'] and r['operator'] != "noma'lum"]
        nearest = min(candidates, key=lambda t: t[0], default=None)
        if nearest and nearest[0] <= 30:
            c = nearest[1]
            c['observations'].append(r)
            for key in ('address', 'hours', 'phone'):
                if not c.get(key): c[key] = r.get(key)
        else:
            c = {k:r.get(k) for k in ('operator','name','address','lat','lon','url','phone','hours','region')}
            c.update(observations=[r], source=r['source'])
            clusters.append(c)
    for c in clusters:
        ids = sorted(r['observation_id'] for r in c['observations'])
        c.update(id='site:'+hashlib.sha256('|'.join(ids).encode()).hexdigest()[:16],
                 source_ids=ids, records=len(ids),
                 location_verified=False, live_status_verified=False)

    report = {
        'generated_at': datetime.now(ZoneInfo('Asia/Tashkent')).isoformat(),
        'coverage_complete': False, 'raw_observations':len(observations),
        'accepted_observations':len(accepted), 'approximate_sites':len(clusters),
        'excluded_observations':len(excluded),
        'excluded_reasons':dict(Counter(r['exclusion_reason'] for r in excluded)),
        'by_operator':dict(Counter(c['operator'] for c in clusters)),
        'by_region':{f['properties']['shapeName']:sum(c['region']==f['properties']['shapeName'] for c in clusters) for f in regions},
        'outside_old_tashkent_bbox':sum(not (41.2<=c['lat']<=41.4 and 69.1<=c['lon']<=69.4) for c in clusters),
        'notes':[
            'Barcha stansiyalar topilgani tasdiqlanmagan. Qidiruv natijalari to‘liq inventar emas.',
            '30 metr ichidagi bir operator yozuvlari taxminiy joyga birlashtirildi; asl kuzatuvlar saqlandi.',
            'Turli operatorlar va noma’lum operatorlar masofa bilangina birlashtirilmaydi.',
            'Narx/holat faqat manba tekshirilgan vaqtga tegishli; hozirgi jonli holat deb ko‘rsatilmaydi.',
            'Chegara geoBoundaries UZB ADM0/ADM1 (2017); chegaraga yaqin chiqarilgan nuqtalarni tekshirish kerak.',
            'OSM Overpass yuklanmadi; OSM stansiyalari bu bazaga qo‘shilmagan.',
        ],
        'attribution':'geoBoundaries (https://www.geoboundaries.org), OSM boundary data ODbL; Yandex Maps and linked operator sources.',
    }
    state = SNAP / 'national/state.json'
    if state.exists(): report['collection_state'] = read(state)
    write(SNAP / 'stations_national.json', clusters)
    write(SNAP / 'excluded_national.json', excluded)
    write(SNAP / 'coverage_report.json', report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('collection_state','notes')},ensure_ascii=False,indent=2))

if __name__ == '__main__': main()
