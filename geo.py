import math

def ring_contains(x, y, ring):
    inside = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > y) != (b[1] > y):
            if x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
                inside = not inside
    return inside

def contains(geometry, lon, lat):
    polygons = geometry['coordinates'] if geometry['type'] == 'MultiPolygon' else [geometry['coordinates']]
    return any(ring_contains(lon, lat, p[0]) and not any(ring_contains(lon, lat, r) for r in p[1:]) for p in polygons)

def distance(a, b):
    p, q = math.radians(a['lat']), math.radians(b['lat'])
    d = math.sin((q-p)/2)**2 + math.cos(p)*math.cos(q)*math.sin(math.radians(b['lon']-a['lon'])/2)**2
    return 12742000 * math.asin(min(1, math.sqrt(d)))

ALIASES = {
    'tokbor': ['tok bor','tokbor','tok-bor','ток бор','токбор'],
    'kwatt': ['k watt','k-watt','kwatt'], 'voltauto':['voltauto','volt auto'],
    'megawatt':['megawatt'], 'pulseev':['pulse'], 'quwatt':['quwatt'],
    'nd':['nd charger','ndcharger','nd energy'], 'trianon':['trianon'],
    'spectre':['spectre'], 'mustang':['mustang'], 'yashil':['yashil'],
    'teztok':['teztok','tez tok'], 'energo':['energo'],
    'telecom':['telecom charg'], 'beon':['beon'], 'ebb':['ebb charg'],
    'apollix':['apollix'], 'greente':['greente'], 'urbanpower':['urban power','urban-power'],
    'zty':['zty'], 'protok':['pro-tok','protok'], 'amppal':['amppal'], 'uenergy':['u. energy'],
}

def operator(text):
    text = text.lower()
    return next((k for k, words in ALIASES.items() if any(w in text for w in words)), "noma'lum")
