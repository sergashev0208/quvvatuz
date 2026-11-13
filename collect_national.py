"""Resumable region-by-region Yandex collection. Never claims exhaustive coverage.

Uses existing YANDEX_KEY from environment or --env-file. Does not print keys.
Budget is conservative: historical same-day snapshots count as requests too.
"""
import argparse
from collections import deque
from datetime import datetime
import json
import os
from pathlib import Path
import time
from zoneinfo import ZoneInfo
import subprocess
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
REGIONS = ['Республика Каракалпакстан', 'Хорезмская область', 'Навоийская область',
           'Бухарская область', 'Самаркандская область', 'Кашкадарьинская область',
           'Сурхандарьинская область', 'Джизакская область', 'Сырдарьинская область',
           'Андижанская область', 'Наманганская область', 'Ферганская область',
           'Ташкентская область', 'Ташкент']

def save(path, data):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    tmp.replace(path)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--env-file', type=Path, default=ROOT / '.env')
    parser.add_argument('--legacy-dir', type=Path, default=ROOT / 'snapshots')
    parser.add_argument('--max-requests', type=int, default=20)
    parser.add_argument('--daily-budget', type=int, default=100,
                        help='Local safety cap; actual account quota may be lower')
    args = parser.parse_args()
    if args.env_file.exists():
        for line in args.env_file.read_text().splitlines():
            if line.strip().startswith("YANDEX_KEY="):
                os.environ.setdefault("YANDEX_KEY", line.split("=", 1)[1].strip().strip("\"'"))
    key = os.getenv('YANDEX_KEY')
    if not key:
        raise SystemExit('YANDEX_KEY topilmadi. Kalitni .env fayliga kiriting.')
    folder = ROOT / 'snapshots' / 'national'
    folder.mkdir(parents=True, exist_ok=True)
    state_path = folder / 'state.json'
    state = json.loads(state_path.read_text()) if state_path.exists() else {
        'queue': [[r, 0] for r in REGIONS], 'requests_by_day': {}, 'completed_queries': [],
        'coverage_complete': False,
    }
    today = datetime.now(ZoneInfo('Asia/Tashkent')).date().isoformat()
    old = sum(datetime.fromtimestamp(p.stat().st_mtime, ZoneInfo('Asia/Tashkent')).date().isoformat() == today
              for p in args.legacy_dir.glob('yandex_q*_skip*.json'))
    used = state['requests_by_day'].get(today, 0)
    budget = max(0, min(args.max_requests, args.daily_budget-old-used))
    print(f'Oldingi fayllar: {old}; yangi so‘rovlar: {used}; bu ishga limit: {budget}')
    boundaries = json.loads((ROOT / 'snapshots/uzbekistan_regions.geojson').read_text())['features']
    # A second independent pass uses geographical bounds, not region names.
    if not state.get('bbox_pass_scheduled'):
        state['queue'].extend([[f'bbox:{i}', 0] for i in range(len(boundaries))])
        state['bbox_pass_scheduled'] = True
        save(state_path, state)
    queue = deque(state['queue'])
    for _ in range(budget):
        if not queue:
            break
        region, skip = queue.popleft()
        bbox = '55.9,37.1~73.2,45.7'
        query = f'Узбекистан {region} зарядная станция электромобилей'
        cache_name = f'region_{REGIONS.index(region):02d}_{skip}' if not region.startswith('bbox:') else f'bbox_region_{region[5:]}_{skip}'
        if region.startswith('bbox:'):
            geometry = boundaries[int(region[5:])]['geometry']
            def points(value):
                if isinstance(value[0], (int, float)):
                    yield value
                else:
                    for child in value: yield from points(child)
            coords = list(points(geometry['coordinates']))
            xs, ys = zip(*[(p[0], p[1]) for p in coords])
            bbox = f'{min(xs)},{min(ys)}~{max(xs)},{max(ys)}'
            query = 'зарядная станция электромобилей'
        state['requests_by_day'][today] = state['requests_by_day'].get(today, 0) + 1
        state['queue'] = [[region, skip], *list(queue)]
        save(state_path, state)  # counts even timeout/error against budget
        try:
            params = {
                'apikey': key, 'text': query,
                'lang': 'ru_RU', 'type': 'biz', 'bbox': bbox,
                'rspn': 1, 'results': 50, 'skip': skip,
            }
            url = 'https://search-maps.yandex.ru/v1/?' + urlencode(params)
            result = subprocess.run(['curl', '-sS', '--max-time', '30', '-K', '-', '-w', '\n%{http_code}'],
                input='url = ' + json.dumps(url), capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError('network')
            body, status = result.stdout.rsplit('\n', 1)
        except (RuntimeError, ValueError):
            print('Tarmoq xatosi; navbat saqlandi.'); break
        if status != '200':
            print(f'HTTP {status}; navbat saqlandi, davom ettirilmadi.'); break
        try:
            data = json.loads(body)
            features = data['features']
        except (ValueError, KeyError):
            print('Kutilmagan javob; navbat saqlandi.'); break
        # Response may contain request metadata: do not persist API key.
        entry = {'query_region': region, 'skip': skip,
                 'fetched_at': datetime.now(ZoneInfo('Asia/Tashkent')).isoformat(),
                 'features': features}
        save(folder / (cache_name + '.json'), entry)
        print(f'{region}: skip={skip}, {len(features)} yozuv')
        if len(features) == 50:
            queue.append([region, skip+50])
        else:
            state['completed_queries'].append(region)
        state['queue'] = list(queue)
        save(state_path, state)
        time.sleep(2.1)
    print('Qidiruv navbati:', len(state['queue']), 'ta. Tugagan qidiruv ham to‘liq inventar degani emas.')

if __name__ == '__main__':
    main()
