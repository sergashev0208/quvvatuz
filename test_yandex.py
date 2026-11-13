import os, json, httpx
from dotenv import load_dotenv

load_dotenv()

params = {
    "apikey": os.getenv("YANDEX_KEY"),
    "text": "зарядная станция",
    "lang": "ru_RU",
    "type": "biz",
    "bbox": "69.10,41.20~69.40,41.40",
    "rspn": 1,
    "results": 50,
}

r = httpx.get("https://search-maps.yandex.ru/v1/", params=params, timeout=20)
print("Status:", r.status_code)
print("Kalit bormi:", bool(os.getenv("YANDEX_KEY")))
print(r.text[:500])

os.makedirs("snapshots", exist_ok=True)
with open("snapshots/yandex_test.json", "w", encoding="utf-8") as f:
    f.write(r.text)

if r.status_code == 200:
    for f in r.json()["features"]:
        name = f["properties"]["name"]
        lon, lat = f["geometry"]["coordinates"]
        print(name, lat, lon)