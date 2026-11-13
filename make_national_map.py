import json
import os
from pathlib import Path
from live_data import dataset
ROOT=Path(__file__).resolve().parent

def browser_key():
    key=os.environ.get('YANDEX_MAPS_JS_KEY','')
    env=ROOT/'.env'
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith('YANDEX_MAPS_JS_KEY='):
                key=line.split('=',1)[1].strip().strip('"').strip("'")
                break
    return key

def main():
    data=dataset()
    (ROOT/'snapshots/stations_enriched.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    template=(ROOT/'map_template.html').read_text()
    payload=json.dumps(data,ensure_ascii=False).replace('<','\\u003c')
    (ROOT/'map_national.html').write_text(template.replace('__DATA__',payload).replace('__YANDEX_MAPS_JS_KEY__',json.dumps(browser_key()).replace('<','\\u003c')))
    legacy=ROOT/'map_previous_template.html'
    if legacy.exists():
        (ROOT/'map_previous.html').write_text(legacy.read_text().replace('__DATA__',payload))
    print('Xarita tayyor:',len(data['stations']),'ta taxminiy joy')
if __name__=='__main__': main()
