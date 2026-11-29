"""Faux serveur Supabase (auth + table atlas_state) pour tester la synchronisation en local.
Utilisation : importé par test_atlas.py. Lance un serveur sur 127.0.0.1:8124."""
import http.server, json, threading
DB = {}; USERS = {}
MODE = {'refresh_status': 200, 'refresh_calls': 0, 'valid_rt': set(), 'n': 0}  # MODE['refresh_status']=500 simule une panne ; refresh_calls compte les rafraîchissements
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def cors(self):
        for k, v in (('Access-Control-Allow-Origin', '*'), ('Access-Control-Allow-Headers', '*'), ('Access-Control-Allow-Methods', '*')):
            self.send_header(k, v)
    def out(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.cors()
        self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self.send_response(204); self.cors(); self.end_headers()
    def body(self): return json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
    def sess(self, e):
        u = USERS[e]; MODE['n'] += 1; rt = 'rt-%s-%d' % (u['id'], MODE['n']); MODE['valid_rt'].add(rt)
        return {'access_token': 'tok-' + u['id'], 'refresh_token': rt, 'expires_in': 3600, 'user': {'id': u['id'], 'email': e}}
    def do_POST(self):
        p = self.path; b = self.body()
        if p.startswith('/auth/v1/signup'):
            if b['email'] in USERS: return self.out(400, {'msg': 'User already registered'})
            USERS[b['email']] = {'pw': b['password'], 'id': 'u-' + str(len(USERS) + 1)}; return self.out(200, self.sess(b['email']))
        if p.startswith('/auth/v1/token'):
            if 'refresh_token' in p:
                MODE['refresh_calls'] += 1
                if MODE['refresh_status'] != 200: return self.out(MODE['refresh_status'], {'msg': 'panne simulée'})
                rt = b.get('refresh_token')
                if rt not in MODE['valid_rt']: return self.out(400, {'error_description': 'Invalid Refresh Token: Already Used'})
                MODE['valid_rt'].discard(rt)  # rotation : un jeton ne sert qu'une fois
                e = next(k for k, v in USERS.items() if v['id'] == rt.split('-')[1] + '-' + rt.split('-')[2])
                return self.out(200, self.sess(e))
            u = USERS.get(b.get('email'))
            if not u or u['pw'] != b['password']: return self.out(400, {'error_description': 'Invalid login credentials'})
            return self.out(200, self.sess(b['email']))
        if p.startswith('/rest/v1/atlas_state'):
            DB[b['user_id']] = {'data': b['data'], 'updated_at': b['updated_at']}; return self.out(201, {})
    def do_GET(self):
        if self.path.startswith('/rest/v1/atlas_state'):
            uid = self.headers['Authorization'].split()[1].replace('tok-', '')
            return self.out(200, [DB[uid]] if uid in DB else [])
        self.out(404, {})
def start():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8124), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
