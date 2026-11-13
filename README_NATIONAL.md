# Quvvat — O‘zbekiston bo‘yicha baza

2026-11-11: 1 955 manba yozuvi, 1 902 qabul qilingan kuzatuv, 1 394 taxminiy joy.
53 yozuv alohida saqlangan: 44 ta inactive/construction/commissioning, 8 ta
koordinatasiz, 1 ta test nuqtasi. Barcha 14 ma’muriy hududda nuqtalar mavjud.
To‘liq milliy inventar ekanligi **tasdiqlanmagan**. TezTok aniqlanmagan.

## Ishlatish

`map_national.html` — operator va viloyat filtri bilan yangi xarita.
Internet Leaflet va xarita qatlamlari uchun kerak.
`snapshots/stations_national.json` — botga import qilish uchun ma’lumot.
`snapshots/coverage_report.json` — operator/hudud sonlari, cheklovlar, navbat.
`snapshots/excluded_national.json` — chiqarilgan yozuvlar, sabab va manba.

Bot kodida `stations_dedup.json` o‘rniga `stations_national.json` o‘qilishi mumkin:
asosiy operator/name/address/lat/lon/url/phone/hours/source_ids/records maydonlari
saqlangan. Ushbu topshirilgan papkada Telegram handlerlari yo‘q edi, shuning uchun
Telegram botga ulanish bajarilgani da’vo qilinmaydi.

Papka ichida:

```sh
python3 collect_national.py --max-requests 20
python3 build_national.py
python3 make_national_map.py
python3 -m unittest discover -p test_national.py
```

Yig‘uvchi `.env` ichidagi `YANDEX_KEY` ni o‘qiydi. Python 3.9+ va curl kerak;
qo‘shimcha Python paketi talab qilinmaydi. So‘rovlar orasida 2.1 soniya bor.
Kalit konsolga, URL argumentiga va saqlanadigan javob metama’lumotiga chiqarilmaydi.
Mahalliy kunlik himoya chegarasi 100; bu haqiqiy akkaunt kvotasi/kafolati emas.
Eski yandex_q*_skip*.json fayllarining bugungi sanalilari ham so‘rov sifatida
hisoblanadi. Boshqa dasturlarning sarfi noma’lum. `--daily-budget` bilan hisobingiz
limitiga moslang. 2026-11-11 kuni 80 eski + 20 yangi so‘rov hisoblandi.

Navbat saqlangan: Toshkent matnli qidiruvining qolgan sahifasi va 14 hududning
geografik chegaralari bo‘yicha ikkinchi qidiruv. Har navbat bitta sahifadan olib,
to‘liq 50 javob qaytsa davomini navbat oxiriga qo‘shadi. Shu sabab bir Toshkent
qidiruvi qolgan viloyatlar uchun ajratilgan so‘rovlarni yeb qo‘ymaydi.
Kutilmagan javob/HTTP xatosida navbat o‘chmaydi. Avtomatik kundalik jadval o‘rnatilmagan.

## Talqin va cheklovlar

- Avvalgi kod 69.10,41.20~69.40,41.40 bbox bilan faqat Toshkent atrofini qidirgan.
- Manbalar: mavjud Yandex yozuvlari, 2026-11-11 hududiy Yandex qidiruvlari,
  2026-11-10 rasmiy operator kuzatuvlari. Operator fayli hozircha snapshot;
  bu skript uni har kuni yangilamaydi.
- Bir operatorning 30 m ichidagi yozuvlari taxminiy joyga birlashtiriladi.
  Eski kod 60 m ishlatgan; sonlarni bevosita “yangi ochilgan stansiyalar” deb ayirmang.
  Turli operator va noma’lum yozuvlar avtomatik birlashtirilmaydi. Takrorlar qolishi mumkin.
- `observations` ichida asl narxlar, qurilmalar, holat, vaqt va manbalar saqlanadi.
  Joy identifikatori manba tarkibi o‘zgarsa yangilanishi mumkin; doimiy integratsiya
  kaliti sifatida `source_ids` dan foydalaning.
- Narxlar va bandlik jonli tekshirilmagan. Eski inactive kuzatuv chiqarilsa ham,
  shu joyning boshqa manbadagi yozuvi qolishi mumkin; statuslar o‘rtasidagi
  ziddiyatlarni operator tasdiqlashi kerak. Xarita “ishlayapti” deb ko‘rsatmaydi.
- 661 joy eski bbox tashqarisida; “Toshkent shahri tashqarisida” degani emas.
- Barcha viloyatda yozuv borligi hamma stansiya topilganini anglatmaydi.
  Nomsiz, yangi, yopilgan yoki xaritaga kiritilmagan joylar bo‘lishi mumkin.
- OSM Overpass ikki serverdan yuklanmadi; undan yangi stansiyalar qo‘shilmagan.
- Chegaralar geoBoundaries UZB ADM0/ADM1 (2017 ma’muriy geometriya).
  Chegara yaqinidagi nuqtalar qo‘lda tekshirilishi kerak.

Manbalar: https://www.geoboundaries.org/ (OSM chegara ma’lumotlari, ODbL),
https://www.openstreetmap.org/copyright, https://search-maps.yandex.ru/v1/,
operator kuzatuvlarining `source_url` maydonlari. Qayta tarqatishdan oldin
har bir manbaning foydalanish shartlari alohida tekshiriladi.

## Xaritani ochish (403 tuzatildi)

`Kartani ochish.command` faylini ikki marta bosing yoki `python3 start_map.py` ishlating.
Brauzer http://127.0.0.1:8765/map_national.html manzilini ochadi. Terminal oynasi ochiq qolsin.
HTML faylini file:// orqali bevosita ochish xarita fonini yuklamaydi.
