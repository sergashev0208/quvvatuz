"""Serve only the map on loopback; never expose .env or directory listings."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser
import json
from live_data import dataset, refresh

ROOT = Path(__file__).resolve().parent

class MapHandler(BaseHTTPRequestHandler):
    def send_json(self, data):
        body=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != '/api/refresh':
            self.send_error(404);return
        if self.headers.get('X-Quvvat-Refresh') != '1':
            self.send_error(403);return
        refresh()
        self.send_json({'ok':True})

    def do_GET(self):
        if self.path.split('?',1)[0] == '/api/stations':
            self.send_json(dataset());return
        if self.path.split('?', 1)[0] not in ('/', '/map_national.html', '/map_previous.html'):
            self.send_error(404)
            return
        try:
            name='map_previous.html' if self.path.split('?',1)[0]=='/map_previous.html' else 'map_national.html'
            body = (ROOT / name).read_bytes()
        except FileNotFoundError:
            self.send_error(404, 'Run make_national_map.py first')
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(body)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), MapHandler)
    except OSError:
        raise SystemExit('Port band. Boshqa port bilan boshlang: python3 start_map.py --port 8766')
    url = f'http://localhost:{server.server_port}/map_national.html'
    print('Xarita: ' + url, flush=True)
    print('Xarita ochiq turganda shu oynani yopmang. To‘xtatish: Ctrl+C.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == '__main__':
    main()
