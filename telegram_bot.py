"""QuvvatUZ Telegram bot. Long polling; location is kept only in memory for 30 minutes."""
import json
import fcntl
import math
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlencode, urlparse
from geo import distance
from live_data import dataset

ROOT = Path(__file__).resolve().parent
RADII = (100, 500, 1000, 1500, 2000)


def load_env():
    p = ROOT / '.env'
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip() and not line.lstrip().startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def nearest(stations, latitude, longitude, radius):
    if not (math.isfinite(latitude) and math.isfinite(longitude) and -90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError('Invalid coordinates')
    origin = {'lat': latitude, 'lon': longitude}
    rows = [(distance(origin, s), s) for s in stations]
    rows.sort(key=lambda row: row[0])
    return [(d, s) for d, s in rows if d <= radius][:5]


def station_text(d, station):
    name = str(station.get('name') or 'Stansiya')[:150]
    address = str(station.get('address') or station.get('region') or '')[:220]
    return f"⚡ {name}\n📍 {address}\nMasofa: {round(d)} m (to‘g‘ri chiziq bo‘yicha)"


class TelegramAPI:
    def __init__(self, token):
        if not re.fullmatch(r'\d+:[A-Za-z0-9_-]+', token):
            raise ValueError('TELEGRAM_BOT_TOKEN noto‘g‘ri yoki kiritilmagan')
        self.token = token

    def call(self, method, payload=None):
        # Token is not passed as a process argument and is never printed.
        config = 'url = ' + json.dumps(f'https://api.telegram.org/bot{self.token}/{method}') + '\n'
        config += 'header = "Content-Type: application/json"\nrequest = "POST"\n'
        config += 'data = ' + json.dumps(json.dumps(payload or {}, ensure_ascii=False), ensure_ascii=False) + '\n'
        result = subprocess.run(['curl', '--silent', '--show-error', '--max-time', '40', '--config', '-'],
                                input=config, text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError('Telegram tarmoq ulanishida xato')
        try:
            body = json.loads(result.stdout)
        except ValueError:
            raise RuntimeError('Telegram javobi o‘qilmadi') from None
        if not body.get('ok'):
            code = body.get('error_code', '?')
            raise RuntimeError(f'Telegram API xatosi: {code}')
        return body.get('result')


class Bot:
    def __init__(self, api, public_url=''):
        self.api = api
        self.sessions = {}
        self.stations = dataset()['stations']
        self.loaded = time.monotonic()
        parsed = urlparse(public_url)
        self.public_url = public_url if parsed.scheme == 'https' and parsed.hostname not in ('localhost', '127.0.0.1') else ''

    def send(self, chat, text, markup=None):
        body = {'chat_id': chat, 'text': text, 'link_preview_options': {'is_disabled': True}}
        if markup:
            body['reply_markup'] = markup
        return self.api.call('sendMessage', body)

    def menu(self, chat):
        if self.public_url:
            self.send(chat, 'QuvvatUZ — zaryadlash stansiyalari xaritasi ⚡', {'remove_keyboard': True})
            self.send(chat, 'Xaritani oching va yaqin stansiyalarni toping:', {'inline_keyboard': [[{'text': '🗺 Xaritani ochish', 'web_app': {'url': self.public_url}}]]})
            return
        keyboard = [[{'text': '📍 Joylashuvimni yuborish', 'request_location': True}], [{'text': '📏 Radius'}, {'text': 'ℹ️ Yordam'}]]
        self.send(chat, 'QuvvatUZ ga xush kelibsiz! ⚡\nYaqin zaryadlash stansiyalarini topish uchun joylashuvingizni yuboring.\nBoshlang‘ich radius: 1 km.\nJoylashuv qidiruv uchun vaqtincha ishlatiladi va diskka saqlanmaydi.',
                  {'keyboard': keyboard, 'resize_keyboard': True})
        if self.public_url:
            self.send(chat, 'Stansiyalarni xaritada ko‘ring:', {'inline_keyboard': [[{'text': '🗺 Xaritani ochish', 'web_app': {'url': self.public_url}}]]})

    def radius_menu(self, chat):
        self.send(chat, 'Qidiruv radiusini tanlang:', {'inline_keyboard': [[{'text': f'{r} m', 'callback_data': f'radius:{r}'} for r in RADII[:3]], [{'text': f'{r} m', 'callback_data': f'radius:{r}'} for r in RADII[3:]]]})

    def results(self, chat, session):
        if not session.get('point'):
            self.send(chat, 'Avval 📍 Joylashuvimni yuborish tugmasini bosing.'); return
        if time.monotonic() - self.loaded > 300:
            self.stations = dataset()['stations']; self.loaded = time.monotonic()
        found = nearest(self.stations, *session['point'], session['radius'])
        if not found:
            self.send(chat, f"{session['radius']} metr radiusda stansiya topilmadi. Radiusni oshiring yoki boshqa joylashuv yuboring.")
            self.radius_menu(chat); return
        self.send(chat, f"{session['radius']} metr radiusdagi eng yaqin {len(found)} ta stansiya:")
        for d, station in found:
            url = 'https://yandex.com/maps/?' + urlencode({'rtext': f"~{station['lat']},{station['lon']}", 'rtt': 'auto'})
            self.send(chat, station_text(d, station), {'inline_keyboard': [[{'text': '🧭 Yo‘nalish', 'url': url}]]})

    def handle(self, update):
        now = time.monotonic()
        self.sessions = {k: v for k, v in self.sessions.items() if now - v['seen'] < 1800}
        callback = update.get('callback_query')
        message = callback.get('message', {}) if callback else update.get('message', {})
        if message.get('chat', {}).get('type') != 'private':
            return
        chat = message['chat']['id']
        if chat not in self.sessions and len(self.sessions) >= 1000:
            self.sessions.pop(min(self.sessions, key=lambda k: self.sessions[k]['seen']))
        session = self.sessions.setdefault(chat, {'radius': 1000, 'point': None, 'seen': now})
        session['seen'] = now
        if callback:
            self.api.call('answerCallbackQuery', {'callback_query_id': callback['id']})
            value = callback.get('data', '')
            if value.startswith('radius:') and value[7:].isdigit() and int(value[7:]) in RADII:
                session['radius'] = int(value[7:]); self.results(chat, session)
            return
        text = message.get('text', '').strip()
        if text == '/forget':
            self.sessions.pop(chat, None); self.send(chat, 'Joylashuvingiz va radius sozlamasi tozalandi.'); return
        if 'location' in message:
            loc = message['location']; lat, lon = float(loc['latitude']), float(loc['longitude'])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180): return
            session['point'] = (lat, lon); self.results(chat, session); return
        if text in ('/radius', '📏 Radius'):
            self.radius_menu(chat)
        elif text in ('/help', 'ℹ️ Yordam'):
            self.send(chat, 'Joylashuv yuboring → radius tanlang → stansiyaga yo‘nalish oling.\n/radius — 100–2000 m\n/forget — joylashuvni tozalash\nBaza barcha stansiyalarni qamrab olmasligi mumkin. Bo‘sh/band holati va amaldagi tarif operator ilovasida tekshiriladi.')
        else:
            self.menu(chat)


def main():
    load_env()
    runtime=ROOT/'.runtime';runtime.mkdir(exist_ok=True)
    lock=(runtime/'telegram_bot.lock').open('w')
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('QuvvatUZ bot allaqachon ishlamoqda.')
    api = TelegramAPI(os.environ.get('TELEGRAM_BOT_TOKEN', ''))
    me = api.call('getMe')
    if api.call('getWebhookInfo').get('url'):
        raise SystemExit('Webhook mavjud. Uni o‘chirmasdan polling ishga tushirilmaydi.')
    api.call('setMyCommands', {'commands': [{'command': 'start', 'description': 'Botni boshlash'}, {'command': 'radius', 'description': 'Qidiruv radiusi'}, {'command': 'forget', 'description': 'Joylashuvni tozalash'}, {'command': 'help', 'description': 'Yordam'}]})
    bot = Bot(api, os.environ.get('PUBLIC_MAP_URL', ''))
    offset = 0
    print('QuvvatUZ bot ishlamoqda: @' + me['username'], flush=True)
    while True:
        try:
            updates = api.call('getUpdates', {'offset': offset, 'timeout': 25, 'allowed_updates': ['message', 'callback_query']})
            for update in updates:
                try:
                    bot.handle(update)
                except Exception as exc:
                    print('Xabar qayta ishlanmadi: ' + type(exc).__name__, flush=True)
                offset = update['update_id'] + 1
        except KeyboardInterrupt:
            break
        except Exception as exc:
            print('Ulanish qayta tekshiriladi: ' + type(exc).__name__, flush=True)
            time.sleep(5)


if __name__ == '__main__':
    main()
