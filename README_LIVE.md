# Quvvat — ulagich va holat qo‘shimchasi

`Kartani ochish.command` orqali xaritani oching. **Holatlarni yangilash** tugmasi
K Watt, EnerGo va Pulse EV ochiq endpointlaridan yangi kuzatuv oladi.
Har manba uchun urinishlar orasida kamida 5 daqiqa bor; tez-tez bosish yangi
tashqi so‘rov yubormaydi. Avtomatik davriy yig‘ish yoqilmagan.

## Qo‘shildi

- K Watt: ulagich turi/quvvati/tarifi, holati, parking/kutish to‘lovlari,
  chegirma qiymati (muddati tasdiqlanmagan).
- EnerGo: manzil, maksimal quvvat, ulagich turlari, jami/bo‘sh soni.
- Pulse: manzil va manbadagi holat; 90 km Toshkent radiusi, butun respublika emas.
- Oldingi Spectre, Yashil Energiya, Quwatt va boshqa manbalar texnik ma’lumotlari
  kartochkalarda ochildi. Eski tariflar tarixiy deb belgilandi.
- Open Charge Map OCM-459383 — Rishton: tekshirilmagan, operator/ulagich turi noma’lum
  nuqta qo‘shildi. Manba: https://openchargemap.org/poi/details/459383,
  Open Charge Map Contributors, CC BY 4.0. Bu OCM API integratsiyasi emas, bitta
  ochiq sahifadan olingan kuzatuv. Noma’lum operator sabab takror nuqta bo‘lishi mumkin.
- Qidiruv, operator/viloyat/ulagich/minimal quvvat/holat filtrlari va ma’lum
  birlikdagi ulagich tarifi bo‘yicha saralash. Saralashda tanlangan tur/quvvat
  hisobga olinadi; narxi noma’lum joylar oxiriga tushadi, eng arzoni ochiladi.

## Holatni to‘g‘ri talqin qilish

Holat javob olinganidan 300 soniya o‘tgach eskiradi. Brauzer har 30 soniyada
eskirishni qayta hisoblaydi, ammo yangi tashqi so‘rov yubormaydi.
K Watt heartbeat 10 daqiqadan eski, noma’lum yoki kelajak vaqti bo‘lsa bo‘sh deb
ko‘rsatilmaydi. Uzilgan/nofaol qurilma ham bo‘sh hisoblanmaydi.
Yangilash xatosi bo‘lsa eski vaqt o‘zgarmaydi va holat noma’lum ko‘rsatiladi.

EnerGo jami bo‘sh ulagichlar sonini beradi, ularning aynan qaysi turi bo‘shligini
bermaydi. Shu sabab `CCS2 + bo‘sh` yoki `100 kW + bo‘sh` filtri EnerGo’ni
tasdiqlangan mos natija sifatida ko‘rsatmaydi. Pulse status null bo‘lsa noma’lum.
EnerGo/Pulse narx birligi javobda ko‘rsatilmagan: ular so‘m/kWh deb belgilanmaydi
va narx saralashiga qo‘shilmaydi. Sayt ishlashi, HTTP 200 va yangi fetched_at
operator holati haqiqatan shu onda yangilangani kafolati emas.

Asosiy baza 1394 taxminiy joy. Joriy qo‘shimchalar bilan sinovda 1405 joy ko‘rindi;
bu aniq faol stansiyalar soni emas, nofaol joylar ham holati bilan ko‘rsatiladi.
Yangi yozuvlar avvalo manba identifikatori, keyin bir xil operator va 30 m radius
bo‘yicha mavjud joyga moslashtiriladi. Asosiy baza o‘zgartirilmagan.

## Fayllar va yangilash

- `live_data.py`: xavfsiz maydonlarni ajratadigan 3 ta o‘quvchi va birlashtirish.
- `snapshots/live_status.json`: so‘nggi operator kuzatuvlari va urinish natijalari.
- `snapshots/additional_sources.json`: qo‘shimcha OCM yozuvi.
- `map_template.html`: interfeys; `make_national_map.py` HTML yaratadi.
- `snapshots/stations_enriched.json`: HTML yaratilgan paytdagi birlashtirilgan eksport.
- `GET /api/stations`: ishlayotgan serverdagi birlashtirilgan ma’lumot.
- `POST /api/refresh`: faqat `X-Quvvat-Refresh: 1` bilan, 5 daqiqalik cheklov ostida.

```sh
python3 live_data.py
python3 make_national_map.py
python3 start_map.py
python3 -m unittest discover -p test_live_data.py
```

Server faqat 127.0.0.1 da ishlaydi. `.env`, kataloglar va boshqa fayllar HTTP orqali
berilmaydi. charging_info, booking_info, foydalanuvchi yoki sessiya tafsilotlari
yangi keshga yozilmaydi. Telegram bot kodi berilmagan; xarita va ma’lumot qatlami
yangilandi. Bot integratsiyasida expires_at va refresh_ok ham tekshirilishi shart.

OSM Overpass qayta so‘raldi, serverga ulanib bo‘lmadi; OSM stansiyalari qo‘shilmadi.
Google Places kaliti/billingi yo‘q, pulli so‘rov yuborilmadi. Yopiq operatorlar
holati taxmin qilinmaydi. Ochiq endpointlarning ruxsat/limitlari kelgusidagi
doimiy ommaviy foydalanish uchun operator bilan aniqlashtiriladi.

## Joylashuv, radius va logotiplar — 2026-11-12

`Mening joylashuvim` tugmasi brauzer Geolocation ruxsatini so‘raydi. Avtomatik
kuzatish yo‘q: getCurrentPosition orqali bir marta aniqlanadi. Joylashuv dastur
serveriga yuborilmaydi yoki diskka saqlanmaydi. Yangilash uchun tugmani yana bosing.
Aniqlik ±metr bilan ko‘rsatiladi. Kompyuterda aniqlik past bo‘lishi mumkin.
GPS yo‘q yoki ruxsat rad etilsa `Xaritadan markaz tanlash` ni bosib xaritaga bosing.
`Joylashuvni tozalash` markaz, radius va aniqlik halqalarini olib tashlaydi.

Radius 100–2000 metr, qadam 100 metr. `Faqat shu radiusda` yoqilganda boshqa
operator/viloyat/ulagich filtrlari bilan birgalikda ishlaydi. Masofa Haversine
formulasi bilan, to‘g‘ri chiziq bo‘yicha hisoblanadi. Chegaradagi nuqta kiritiladi.
`Eng yaqin avval` va kartochkada masofa ko‘rsatilishi qo‘shildi. Saytni internetga
chiqarsangiz geolocation uchun HTTPS kerak; mahalliy 127.0.0.1 ishlatiladi.

12 operatorning rasmiy sayt logotiplari/faviconlari `operator_logos.json` da
manba URLlari bilan saqlanadi. Logotip topilmagan tarmoqlar nom qisqartmasi bilan,
operatori noma’lum joylar ? belgisi bilan chiqadi. Kichik rangli nuqta holatni
bildiradi. Istasangiz `Xarita belgilari` orqali eski rangli rejimga o‘tasiz.
Xarita logotiplarni mahalliy keshdan oladi; har marker uchun tashqi saytga so‘rov yo‘q.

Sinov: qo‘lda tanlangan 41.31572,69.33051 markazi va Toshkent filtri bilan
100m=0, 1000m=7, 2000m=41 nuqta. Bu foydalanuvchining haqiqiy lokatsiyasi emas.
Haqiqiy GPS natijasi brauzer/OS ruxsati va qurilma aniqligiga bog‘liq.
