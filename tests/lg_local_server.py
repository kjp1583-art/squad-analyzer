#!/usr/bin/env python3
"""라이어 게임 통합 시험용 로컬 서버 — 봇의 실제 `# ==== BRLG:LIAR` 구역을 그대로 실행해 /lg/* 를 서비스하고,
`liar.html` 과 그 자원(img/, liar_audio.js)을 같은 주소에서 내준다. 시험은 /__lg/* 로 시계를 앞당긴다.

    python3 tests/lg_local_server.py --bot ../squad-naejeon-bot/bot.py --port 8791 --web .

  POST /lg/<route>      본문의 token `tok_<이름>` → 사람 `u_<이름>` (디스코드 확인 대신)
  POST /__lg/reset      방·전적 전부 비움
  POST /__lg/clock      {"add": 초} 서버 시계를 그만큼 앞으로
  POST /__lg/tick       봇의 2초 틱을 한 번
  GET  /__lg/state      방별 state·players·deadline·secret(제시어·라이어 — 시험만 봄)·errs
"""
import argparse, json, os, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ap = argparse.ArgumentParser()
ap.add_argument('--bot', required=True)
ap.add_argument('--port', type=int, default=8791)
ap.add_argument('--web', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap.add_argument('--no-tick', action='store_true', help='(호환용) 이 서버는 배경 틱을 돌리지 않는다 — 시험이 /__lg/tick 으로 직접 돌린다')
A = ap.parse_args()
WEB = os.path.abspath(A.web)
DATA = tempfile.mkdtemp(prefix='lgls_')

T = [time.time()]
class _Clock:
    def __getattr__(self, n): return getattr(time, n)
    def time(self): return T[0]
def _save(path, obj, count=None, guard=False, **k):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path); return True
def _load(path, default, kind, **k):
    try: return json.load(open(path, encoding='utf-8')), {}
    except Exception: return default(), {}
class _Ctx: pass

SRC = open(A.bot, encoding='utf-8').read()
REGION = SRC[SRC.index('# ==== BRLG:LIAR BEGIN'):SRC.index('# ==== BRLG:LIAR END')]
G = dict(os=os, json=json, time=_Clock(), threading=threading, BASE=DATA, _atomic_json_save=_save, _safe_json_load=_load,
         _p6_client_ip=lambda h: None, _P6_CTX=_Ctx(), P6_ORIGIN='*')
exec(REGION, G)
LG = G['_LG']; LOCK = G['_LG_LOCK']

MIME = {'.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.json': 'application/json; charset=utf-8', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg',
        '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.ico': 'image/x-icon', '.woff2': 'font/woff2'}


def room_state():
    with LOCK:
        rooms = {}
        for code, r in LG['rooms'].items():
            g = r.get('g') or {}
            rooms[code] = {'state': r['state'], 'deadline': r.get('deadline'), 'rounds': (g or {}).get('rounds'),
                           'players': [{'uid': u, 'name': r['pi'][u]['name']} for u in r['order']],
                           'secret': {'liars': list(g.get('liars') or []), 'word': g.get('word'), 'cat': g.get('cat')} if g else None,
                           'hint_n': len(g.get('hints') or []) if g else 0, 'ask': (g.get('ask') or None) if g else None, 'skip': (g.get('skip') or None) if g else None}
        return {'rooms': rooms, 'errs': list(LG['errs'])[-5:]}


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def _send(self, obj, code=200, ctype='application/json; charset=utf-8'):
        b = json.dumps(obj, ensure_ascii=False).encode() if not isinstance(obj, bytes) else obj
        self.send_response(code)
        self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204)
        for k, v in (('Access-Control-Allow-Origin', '*'), ('Access-Control-Allow-Headers', 'Content-Type'),
                     ('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')): self.send_header(k, v)
        self.send_header('Content-Length', '0'); self.end_headers()
    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/__lg/state': return self._send(room_state())
        rel = 'liar.html' if p in ('', '/') else p.lstrip('/')
        f = os.path.normpath(os.path.join(WEB, rel))
        if not f.startswith(WEB + os.sep) or not os.path.isfile(f): return self._send({'ok': False, 'code': 'not_found'}, 404)
        with open(f, 'rb') as fh: b = fh.read()
        self._send(b, 200, MIME.get(os.path.splitext(f)[1].lower(), 'application/octet-stream'))
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        try: body = json.loads(self.rfile.read(n) or b'{}')
        except Exception: body = {}
        p = self.path.split('?')[0]
        if p == '/__lg/reset':
            with LOCK:
                for k in ('rooms', 'uroom', 'seen', 'rl', 'chat_t'): LG[k].clear()
                LG['stats'].clear(); LG['loaded'] = True; LG['dirty'] = False; LG['errs'].clear()
                for fn in os.listdir(DATA):
                    try: os.remove(os.path.join(DATA, fn))
                    except Exception: pass
            return self._send({'ok': True})
        if p == '/__lg/clock':
            T[0] += float(body.get('add') or 0); return self._send({'ok': True, 'now': T[0]})
        if p == '/__lg/tick':
            G['_lg_tick_all'](); return self._send({'ok': True})
        if p == '/__lg/restart':      # 봇 재시작 흥내: 저장된 방을 메모리에서 비우고 파일에서 다시 읽는다
            with LOCK:
                G['_lg_flush']()
                for k in ('rooms', 'uroom', 'seen'): LG[k].clear()
                LG['loaded'] = False
                G['_lg_load']()
            return self._send({'ok': True, 'rooms': list(room_state()['rooms'])})
        if not p.startswith('/lg/'):
            return self._send({'ok': False, 'code': 'not_found'}, 404)
        fn = G['LG_ROUTES'].get(p)
        if not fn: return self._send({'ok': False, 'code': 'not_found'}, 404)
        tok = str(body.get('token') or '')
        if not tok.startswith('tok_'): return self._send({'ok': False, 'code': 'auth'}, 401)
        uid = 'u_' + tok[4:]
        now = T[0]
        try:
            with LOCK:
                G['_lg_load']()
                LG['seen'][uid] = now
                code, obj = fn(uid, tok[4:], body, now)
                G['_lg_flush']()
        except Exception as e:
            import traceback; traceback.print_exc()
            return self._send({'ok': False, 'code': 'error', 'detail': f'{type(e).__name__} {e}'}, 500)
        self._send(obj, code)


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', A.port), H)
    print('lg local server', srv.server_address[1], 'web', WEB, flush=True)
    srv.serve_forever()
