import glob, json, re
from collections import Counter

stations = {}
all_ids = set()
queries_done = set()

for path in glob.glob("snapshots/yandex_q*_skip*.json"):
    qi = int(re.search(r"yandex_q(\d+)_", path).group(1))
    queries_done.add(qi)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for ft in data.get("features", []):
        meta = ft["properties"]["CompanyMetaData"]
        all_ids.add(meta["id"])
        cats = [c["name"].lower() for c in meta.get("Categories", [])]
        if not any("зарядки электромобилей" in c for c in cats):
            continue
        lon, lat = ft["geometry"]["coordinates"]
        stations[meta["id"]] = {
            "id": meta["id"],
            "name": meta.get("name"),
            "address": meta.get("address"),
            "lat": lat, "lon": lon,
            "url": meta.get("url"),
            "phone": (meta.get("Phones") or [{}])[0].get("formatted"),
            "hours": (meta.get("Hours") or {}).get("text"),
        }

with open("snapshots/yandex_stations.json", "w", encoding="utf-8") as f:
    json.dump(list(stations.values()), f, ensure_ascii=False, indent=2)

print("Hamma yozuv:", len(all_ids))
print("Zaryad stansiyasi:", len(stations))
print("Tugagan qidiruvlar (0-14):", sorted(queries_done))
print()
print("Eng ko'p nomlar:")
for name, n in Counter(s["name"] for s in stations.values()).most_common(15):
    print(f"  {n:3d}  {name}")