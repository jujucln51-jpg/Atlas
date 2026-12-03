"""Recalcule la politique de sécurité (CSP) de index.html : empreinte SHA-256 de chaque script en ligne.
À lancer après TOUTE modification d'un <script> de index.html :   python3 tests/maj_csp.py
(sans cela le navigateur bloquerait l'application ; tests/test_securite.py le vérifie)."""
import re, hashlib, base64, os, sys
P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html')
POLICY = ("default-src 'self'; script-src 'self' {H} https://accounts.google.com; "
          "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://accounts.google.com; "
          "font-src https://fonts.gstatic.com; img-src 'self' data: blob:; "
          "connect-src 'self' https://apdcwunulakkylcyspgm.supabase.co https://api.open-meteo.com https://geocoding-api.open-meteo.com https://api.bigdatacloud.net https://www.googleapis.com https://accounts.google.com; "
          "frame-src https://accounts.google.com; object-src 'none'; base-uri 'none'; form-action 'self'; worker-src 'self'; manifest-src 'self'")
def hashes(html):
    return ["'sha256-" + base64.b64encode(hashlib.sha256(m.encode('utf-8')).digest()).decode() + "'" for m in re.findall(r'<script>(.*?)</script>', html, re.S)]
def build(html):
    return POLICY.replace('{H}', ' '.join(hashes(html)))
if __name__ == '__main__':
    s = open(P, encoding='utf-8').read()
    rx = re.compile(r'(<meta http-equiv="Content-Security-Policy" content=")[^"]*(">)')
    assert rx.search(s), 'balise CSP absente de index.html'
    n = rx.sub(lambda m: m.group(1) + build(s) + m.group(2), s)
    open(P, 'w', encoding='utf-8').write(n); print('CSP mise à jour :', len(hashes(n)), 'script(s) en ligne')
