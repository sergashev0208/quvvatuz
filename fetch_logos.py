import base64,concurrent.futures,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
URLS={
 'tokbor':'https://tokbor.uz/themes/tokbor-oz/assets/favicon/apple-touch-icon.png',
 'kwatt':'https://framerusercontent.com/images/oYAsMxIyxLHmAfNpWAHZ2Tby0.svg',
 'energo':'https://energocharge.uz/favicon.svg',
 'spectre':'https://spectre-energy.uz/favicon.svg',
 'quwatt':'https://quwattstations.uz/themes/assets/favicon/apple-touch-icon.png',
 'pulseev':'https://pulseev.uz/favicon.png?v=2',
 'yashil':'https://yashil-energiya.uz/logo_cut.svg',
 'trianon':'https://trianonenergy.uz/images/logo-white.svg',
 'voltauto':'https://static.tildacdn.one/tild6461-3561-4330-b836-616438336137/image_6.png',
 'megawatt':'https://megawatt-energy.uz/assets/img/logo-mark.png',
 'nd':'https://static.tildacdn.one/tild6565-3865-4236-b935-623865376435/270x270.png',
 'mustang':'https://framerusercontent.com/images/qugL49ZfdRki7xTydxw6QLVwKs.svg',
}
def get(item):
 name,url=item
 p=subprocess.run(['curl','-sSL','--fail','--max-time','25',url],capture_output=True)
 raw=p.stdout
 mime='image/png' if raw.startswith(b'\x89PNG') else 'image/svg+xml' if b'<svg' in raw[:1500] else None
 if p.returncode or not mime:return name,{'source_url':url,'error':'Logo yuklanmadi'}
 return name,{'source_url':url,'data_url':'data:'+mime+';base64,'+base64.b64encode(raw).decode(),'background':'#123c32' if name=='trianon' else '#ffffff'}
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:result=dict(pool.map(get,URLS.items()))
 (ROOT/'snapshots/operator_logos.json').write_text(json.dumps(result,indent=2))
 print({k:'OK' if 'data_url' in v else v['error'] for k,v in result.items()})
