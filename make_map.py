import json

with open("snapshots/stations_dedup.json", encoding="utf-8") as f:
    stations = json.load(f)

data = json.dumps(stations, ensure_ascii=False).replace("</", "<\\/")

HTML = """<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Quvvat - Toshkent zaryad stansiyalari</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
  html, body { height: 100%; margin: 0; font-family: system-ui, sans-serif; }
  #bar { padding: 10px 14px; background: #111; color: #fff; display: flex;
         gap: 12px; align-items: center; flex-wrap: wrap; }
  #bar select { padding: 6px; font-size: 15px; }
  #map { height: calc(100% - 52px); }
  a.nav { margin-right: 8px; }
</style>
</head>
<body>
<div id="bar">
  <b>Quvvat</b>
  <select id="op"><option value="">Hamma operatorlar</option></select>
  <span id="count"></span>
</div>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const stations = __DATA__;

const map = L.map("map").setView([41.2995, 69.2401], 12);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19, attribution: "&copy; OpenStreetMap"
}).addTo(map);

function color(op) {
  let h = 0;
  for (const c of op) h = (h * 31 + c.charCodeAt(0)) % 360;
  return "hsl(" + h + ",70%,45%)";
}
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c];
  });
}

const layer = L.layerGroup().addTo(map);
const select = document.getElementById("op");
const ops = Array.from(new Set(stations.map(function (s) { return s.operator; }))).sort();
ops.forEach(function (o) {
  const n = stations.filter(function (s) { return s.operator === o; }).length;
  const opt = document.createElement("option");
  opt.value = o; opt.textContent = o + " (" + n + ")";
  select.appendChild(opt);
});

function draw() {
  layer.clearLayers();
  const f = select.value;
  const list = stations.filter(function (s) { return !f || s.operator === f; });
  list.forEach(function (s) {
    const g = "https://www.google.com/maps/dir/?api=1&destination=" + s.lat + "," + s.lon;
    const y = "https://yandex.com/maps/?rtext=~" + s.lat + "," + s.lon + "&rtt=auto";
    const d = "https://2gis.uz/tashkent?m=" + s.lon + "%2C" + s.lat + "%2F17";
    const html =
      "<b>" + esc(s.name) + "</b><br>" +
      "Operator: " + esc(s.operator) + "<br>" +
      (s.address ? esc(s.address) + "<br>" : "") +
      (s.hours ? "Ish vaqti: " + esc(s.hours) + "<br>" : "") +
      (s.phone ? "Tel: " + esc(s.phone) + "<br>" : "") +
      "Narx: noma'lum<br>" +
      '<a class="nav" href="' + g + '" target="_blank">Google</a>' +
      '<a class="nav" href="' + y + '" target="_blank">Yandex</a>' +
      '<a class="nav" href="' + d + '" target="_blank">2GIS</a>';
    L.circleMarker([s.lat, s.lon], {
      radius: 7, color: "#fff", weight: 1.5,
      fillColor: color(s.operator), fillOpacity: 0.9
    }).bindPopup(html).addTo(layer);
  });
  document.getElementById("count").textContent = list.length + " ta stansiya";
}
select.addEventListener("change", draw);
draw();
</script>
</body>
</html>
"""

with open("map.html", "w", encoding="utf-8") as f:
    f.write(HTML.replace("__DATA__", data))

print("Tayyor: map.html,", len(stations), "ta stansiya")