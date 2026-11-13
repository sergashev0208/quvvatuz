import json
from math import radians, sin, cos, asin, sqrt
from collections import Counter

RADIUS_M = 60

def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000
    p1, p2 = radians(lat1), radians(lat2)
    dp = p2 - p1
    dl = radians(lon2 - lon1)
    a = sin(dp / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    return 2 * R * asin(sqrt(a))

with open("snapshots/yandex_stations.json", encoding="utf-8") as f:
    records = json.load(f)

clusters = []  # har biri: bitta haqiqiy stansiya

for rec in records:
    placed = False
    for c in clusters:
        if c["operator"] != rec["operator"]:
            continue
        if haversine_m(c["lat"], c["lon"], rec["lat"], rec["lon"]) <= RADIUS_M:
            c["source_ids"].append(rec["id"])
            c["records"] += 1
            placed = True
            break
    if not placed:
        clusters.append({
            "operator": rec["operator"],
            "name": rec["name"],
            "address": rec["address"],
            "lat": rec["lat"],
            "lon": rec["lon"],
            "url": rec.get("url"),
            "phone": rec.get("phone"),
            "hours": rec.get("hours"),
            "source": "yandex",
            "source_ids": [rec["id"]],
            "records": 1,
        })

with open("snapshots/stations_dedup.json", "w", encoding="utf-8") as f:
    json.dump(clusters, f, ensure_ascii=False, indent=2)

before = Counter(r["operator"] for r in records)
after = Counter(c["operator"] for c in clusters)

print(f"Yozuvlar: {len(records)}  ->  Noyob stansiyalar: {len(clusters)}\n")
print("Operator        oldin  keyin")
for op, n in before.most_common():
    print(f"{op:<14} {n:6d} {after[op]:6d}")