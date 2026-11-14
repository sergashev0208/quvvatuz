# QuvvatUZ

O‘zbekiston zaryadlash stansiyalari xaritasi va Telegram bot.

## Ishga tushirish

Python 3.10+ va `curl` kerak. Botning ishga tushishi uchun tashqi Python kutubxonasi talab qilinmaydi.

1. `.env.example` ni `.env` nomi bilan nusxalang.
2. BotFather bergan tokenni `TELEGRAM_BOT_TOKEN` ga kiriting.
3. `python3 telegram_bot.py` ni ishga tushiring.
4. Telegram’da botga `/start` yuboring.

Bot lokatsiya qabul qiladi, 100–2000 metr radiusda eng yaqin 5 ta stansiyani va yo‘nalish havolalarini chiqaradi. Lokatsiya xotirada 30 daqiqa saqlanadi, diskka yozilmaydi; `/forget` bilan o‘chiriladi. Kompyuter o‘chsa yoki uxlab qolsa, mahalliy bot ham ishlamaydi. 24/7 ishlash uchun doimiy worker/server kerak.

## Xarita

`YANDEX_MAPS_JS_KEY` ni `.env` ga kiriting, keyin:

```sh
python3 make_national_map.py
python3 start_map.py
```

Mahalliy manzil: http://localhost:8765/map_national.html. Yandex kabinetida HTTP Referer `localhost` bo‘lishi kerak. Yandex kaliti faollashgan; 2026-11-14 tekshiruvida localhost uchun HTTP 200 qaytdi.

Telegram ichida xarita tugmasi uchun xaritani HTTPS hostingga joylashtirib `PUBLIC_MAP_URL` ni sozlash kerak. `localhost` boshqa foydalanuvchilarga ishlamaydi. Ommaviy domen Yandex kalitining ruxsatlariga ham qo‘shiladi.

## Tekshirish

```sh
python3 -m unittest test_telegram_bot test_live_data test_national
```

## Ma’lumotlar

Baza to‘liq qamrov kafolati emas. Statik va operator kuzatuvlari birlashtiriladi; eskirgan holatlar jonli holat sifatida ko‘rsatilmaydi. Bot amaldagi tarif yoki bo‘shlikni taxmin qilmaydi. Manba tafsilotlari `README_NATIONAL.md`, `README_LIVE.md` va snapshotlarda bor; bu eski texnik hujjatlarda ayrim avvalgi UI elementlari tasvirlangan.

`.env`, bot tokeni va kalit kiritilgan yaratilgan HTML fayllar Git’ga qo‘shilmaydi. `map_template.html` kalitsiz shablondir. Loyiha kodining ochiq litsenziyasi hozircha belgilanmagan; manba ma’lumotlarining huquqlari ularning egalariga tegishli.

## Telegram Mini App

Bot: https://t.me/QuvvatUZMapBot

Ommaviy xarita: https://quvvatuz-map.fruitysouffle4.chatgpt.site

Telegram menyusidagi **Xaritani ochish** Mini App’ni ochadi. Xarita Sites hostingida turadi va mahalliy kompyuterga bog‘liq emas. `/start` javobi uchun mahalliy bot worker ishlashi kerak. Hostingdagi 1405 yozuv statik nusxa; operatorlarning jonli API yangilanishi hostingga ulanmagan. Yandex ishlamasa, avvalgi xaritaga o‘tish havolasi mavjud.
