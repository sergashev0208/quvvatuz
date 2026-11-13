import json
from collections import Counter

OPERATORS = {
    "tokbor": ["tok bor", "tokbor", "tok-bor", "ток бор", "токбор"],
    "kwatt": ["k watt", "kwatt", "k-watt"],
    "voltauto": ["voltauto", "volt auto"],
    "megawatt": ["megawatt"],
    "pulseev": ["pulse"],
    "quwatt": ["quwatt"],
    "nd": ["nd charger", "nd energy"],
    "trianon": ["trianon"],
    "spectre": ["spectre"],
    "mustang": ["mustang"],
    "yashil": ["yashil"],
    "teztok": ["teztok", "tez tok"],
    "energo": ["energo"],
    "telecom": ["telecom charg"],
    "beon": ["beon"],
    "ebb": ["ebb charg"],
    "apollix": ["apollix"],
    "greente": ["greente"],
    "urbanpower": ["urban power", "urban-power"],
    "zty": ["zty"],
    "protok": ["pro-tok", "protok"],
    "amppal": ["amppal"],
    "uenergy": ["u. energy"],
}

with open("snapshots/yandex_stations.json", encoding="utf-8") as f:
    stations = json.load(f)

def operator_of(s):
    text = ((s.get("name") or "") + " " + (s.get("url") or "")).lower()
    for code, words in OPERATORS.items():
        if any(w in text for w in words):
            return code
    return "noma'lum"

for s in stations:
    s["operator"] = operator_of(s)

with open("snapshots/yandex_stations.json", "w", encoding="utf-8") as f:
    json.dump(stations, f, ensure_ascii=False, indent=2)

print("Operatorlar bo'yicha:")
for op, n in Counter(s["operator"] for s in stations).most_common():
    print(f"  {n:3d}  {op}")

print("\nNoma'lum nomlar:")
unknown = Counter(s["name"] for s in stations if s["operator"] == "noma'lum")
for name, n in unknown.most_common(30):
    print(f"  {n:3d}  {name}")