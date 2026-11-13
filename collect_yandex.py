import os, json, time, httpx
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("YANDEX_KEY")
URL = "https://search-maps.yandex.ru/v1/"
PAGE = 10
MAX_REQUESTS = 80  # kunlik 100 ta limitdan oshmaslik uchun
BBOX = "69.10,41.20~69.40,41.40"

QUERIES = [
    "зарядная станция", "станция зарядки электромобилей",
    "Tok bor", "K Watt", "Voltauto", "Megawatt Energy", "Pulse EV",
    "Quwatt", "ND Charger", "Trianon Energy", "Spectre Energy",
    "Mustang Energy", "Yashil Energiya", "TezTok", "Energo",
]

os.makedirs("snapshots", exist_ok=True)
used = 0
seen = {}

for qi, q in enumerate(QUERIES):
    skip = 0
    while used < MAX_REQUESTS:
        params = {
            "apikey": KEY, "text": q, "lang": "ru_RU", "type": "biz",
            "bbox": BBOX, "rspn": 1, "results": PAGE, "skip": skip,
        }
        r = httpx.get(URL, params=params, timeout=20)
        used += 1
        if r.status_code != 200:
            print(f"{q}: xato {r.status_code}")
            break

        with open(f"snapshots/yandex_q{qi}_skip{skip}.json", "w", encoding="utf-8") as f:
            f.write(r.text)

        data = r.json()
        found = data["properties"]["ResponseMetaData"]["SearchResponse"]["found"]
        for ft in data["features"]:
            meta = ft["properties"]["CompanyMetaData"]
            lon, lat = ft["geometry"]["coordinates"]
            seen[meta["id"]] = {
                "name": meta.get("name"),
                "address": meta.get("address"),
                "lat": lat, "lon": lon,
                "url": meta.get("url"),
                "phone": (meta.get("Phones") or [{}])[0].get("formatted"),
                "hours": (meta.get("Hours") or {}).get("text"),
            }

        print(f"{q}: skip={skip}, jami {found}, bazada {len(seen)} ta noyob")
        skip += PAGE
        time.sleep(2)
        if skip >= found:
            break

with open("snapshots/yandex_all.json", "w", encoding="utf-8") as f:
    json.dump(list(seen.values()), f, ensure_ascii=False, indent=2)

print("Jami so'rov:", used, "| Noyob stansiya:", len(seen))