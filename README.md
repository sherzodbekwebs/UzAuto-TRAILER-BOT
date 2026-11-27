# UzAuto TRAILER Bot va Mini App

Telegram bot va mahsulot katalogi Mini App kodi. Mini App mahsulotlarni bot backendidagi `/products` API'dan oladi. Foydalanuvchi mahsulot tanlab ariza yuborganda, bot telefon raqamini so'rash jarayonini davom ettiradi.

## Tuzilishi

- `main.py` — aiogram 2 Telegram bot.
- `passenger_wsgi.py` — `/uatbot/` sahifasi va mahsulotlar API proxy'si.
- `public/` — Mini App uchun HTML, CSS va JavaScript. Dastlabki til ruscha, tanlangan til keyingi kirishlarda saqlanadi.
- `main-integration.patch` — botga Mini App ulanishi qo'shilgan diff.

## Sozlamalar

Maxfiy qiymatlarni kodga yozmang va GitHub'ga yubormang. Botni ishga tushirish muhitida quyidagilarni sozlang:

- `API_TOKEN` — Telegram bot tokeni.
- `ADMIN_ID` — bot xabarnoma yuboradigan admin yoki kanal ID raqami.
- `DB_PATH` — ixtiyoriy SQLite fayl yo'li; berilmasa `users.db` bot papkasida yaratiladi.

`.env` fayli `.gitignore` bilan chiqarib tashlangan. Serverda kod yangilangach, bot jarayonini qayta ishga tushiring.

## O'rnatish

`requirements.txt` dagi kutubxonalarni o'rnating. cPanel Passenger uchun `passenger_wsgi.py` va `public/` papkasini shu loyiha joylashgan hosting katalogida saqlang. Bot va Passenger ilovasini o'z muhit sozlamalari bilan ishga tushiring.