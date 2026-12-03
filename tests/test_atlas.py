"""Tests de non-régression d'ATLAS (Playwright + Chrome). Lancer :  python3 tests/test_atlas.py
Prérequis : python3 -m pip install playwright ; Chrome installé (chemin CHROME ci-dessous).
Chaque ligne affichée finit par OK ou ÉCHEC ; le script se termine par le nombre d'échecs."""
import os, sys, re, json, http.server, threading, functools
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mock_supabase
from playwright.sync_api import sync_playwright
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
# pas de proxy du système ; le faux Supabase répond sur supabase.localhost (résolu vers 127.0.0.1)
ARGS = ['--no-sandbox', '--no-proxy-server', '--host-resolver-rules=MAP supabase.localhost 127.0.0.1', '--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessSendPreflights,BlockInsecurePrivateNetworkRequests']
fails = []
def check(name, ok, detail=''):
    print(('OK     ' if ok else 'ÉCHEC ') + name + (' — ' + str(detail) if detail and not ok else '')); 
    if not ok: fails.append(name)

os.chdir(ROOT)
H = functools.partial(http.server.SimpleHTTPRequestHandler); H.func.log_message = lambda *a: None
web = http.server.ThreadingHTTPServer(('127.0.0.1', 8123), H); threading.Thread(target=web.serve_forever, daemon=True).start()
mock_supabase.start()
URL = 'http://127.0.0.1:8123/index.html'
def npage(b, **kw):
    # Ces tests branchent de faux serveurs (Supabase, Google) : on retire la CSP de la page pour eux.
    # La vraie CSP est testée à part dans tests/test_securite.py.
    pg = b.new_page(**kw)
    def strip(route):
        r = route.fetch(); body = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', r.text()); route.fulfill(response=r, body=body)
    pg.route('**/index.html', strip); return pg
def page(b, w=1400, h=900):
    pg = npage(b, viewport={'width': w, 'height': h}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(800); return pg, errs

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=ARGS)
    pg, errs = page(b)
    # 1. toutes les vues s'ouvrent sans erreur JS
    for v in ['dashboard', 'notes', 'brain', 'goals', 'calendar', 'finance', 'sport', 'habits', 'projects', 'settings', 'subs']:
        pg.evaluate(f"go('{v}')"); pg.wait_for_timeout(150)
    check('11 vues ouvertes sans erreur JavaScript', not errs, errs)
    # 2. blocs : ni coupés ni chevauchés, après un passage en mode modification
    for v in ['notes', 'calendar', 'sport', 'goals', 'habits', 'projects', 'finance', 'settings']:
        pg.evaluate(f"go('{v}')"); pg.wait_for_timeout(200)
        pg.evaluate("bSetEdit(true)"); pg.wait_for_timeout(200); pg.evaluate("bDirty=true;bSetEdit(false)"); pg.wait_for_timeout(250)
        r = pg.evaluate("""(()=>{const bk=[...document.querySelectorAll('#view .bk')];const cut=bk.filter(e=>e.scrollHeight>e.clientHeight+2).length;const r=bk.map(e=>e.getBoundingClientRect());let n=0;for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++){const a=r[i],c=r[j];if(a.left<c.right-1&&c.left<a.right-1&&a.top<c.bottom-1&&c.top<a.bottom-1)n++}return [bk.length,cut,n]})()""")
        check(f'blocs {v} : présents, non coupés, sans chevauchement', r[0] > 0 and r[1] == 0 and r[2] == 0, r)
    # 3. B1 : un bloc grossit avec son contenu
    pg.evaluate("go('notes')"); pg.wait_for_timeout(200)
    pg.evaluate("addNote('a');bSetEdit(true)"); pg.wait_for_timeout(200); pg.evaluate("bDirty=true;bSetEdit(false)")
    pg.evaluate("for(let i=0;i<25;i++)addNote('Note '+i+' '+'texte '.repeat(8));go('notes')"); pg.wait_for_timeout(500)
    check('B1 : liste de notes non coupée après ajout de 25 notes', pg.evaluate("[...document.querySelectorAll('#view .bk')].every(e=>e.scrollHeight<=e.clientHeight+2)"))
    # 3b. Notes : nettoyage du HTML, texte brut, éditeur riche, widget qui se remplit
    c = pg.evaluate("""rtClean('<img src=x onerror=alert(1)><script>boom()</script><b onclick="x()">a</b><span style="color:red;position:fixed">b</span><span style="color:#ff5a5f;background:url(x)">c</span><a href="javascript:1">d</a>')""")
    bad = ['<img', '<script', 'onclick', 'position', 'url(', 'href', '<a ']
    check('notes : HTML nettoyé (img, script, onclick, position, url, lien retirés ; gras, couleur et texte gardés)',
          not any(k in c for k in bad) and '<b>a</b>' in c and '255, 90, 95' in c and 'd' in c and '>b<' in c, c)
    t = pg.evaluate("""rtText('<div>Titre</div><ul><li>a</li><li>b</li></ul><ul class="cl"><li data-c="1">x</li><li data-c="0">y</li></ul><ol><li>un</li><li>deux</li></ol>')""")
    check('notes : texte brut (puces, cases, numéros)', t == 'Titre\n• a\n• b\n☑ x\n☐ y\n1. un\n2. deux', repr(t))
    check('notes : cocher une case dans le HTML enregistré', pg.evaluate("""rtToggleAt('<ul class="cl"><li data-c="0">x</li></ul>',0).includes('data-c="1"')"""))
    pg.evaluate("go('notes')"); pg.wait_for_timeout(300)
    n0 = pg.evaluate("S.notes.length")
    pg.click('#nfv .rte'); pg.keyboard.type('Bonjour'); pg.keyboard.press('Control+a')
    pg.click('#nfv [data-rt=b]'); pg.click('#nfv [data-rt=col]'); pg.click('#nfv [data-rtc]'); pg.wait_for_timeout(100)
    h = pg.evaluate("document.querySelector('#nfv .rte').innerHTML")
    check('éditeur : gras et couleur appliqués au texte sélectionné', '<b' in h and 'color' in h, h)
    pg.keyboard.press('End'); pg.keyboard.press('Enter'); pg.click('#nfv [data-rt=cl]'); pg.keyboard.type('tache'); pg.wait_for_timeout(100)
    check('éditeur : liste à cocher créée', pg.evaluate("!!document.querySelector('#nfv .rte ul.cl>li')"))
    pg.click('#nfv .rte ul.cl>li', position={'x': 8, 'y': 10}); pg.wait_for_timeout(100)
    check('éditeur : clic sur le rond coche la case', pg.evaluate("document.querySelector('#nfv .rte ul.cl>li').getAttribute('data-c')==='1'"))
    pg.evaluate("document.querySelector('#nfv').requestSubmit()"); pg.wait_for_timeout(400)
    nt = pg.evaluate("S.notes[0]")
    check('éditeur : note enregistrée avec son HTML et son texte brut', pg.evaluate("S.notes.length") == n0 + 1 and nt.get('html') and 'Bonjour' in nt['text'] and '☑ tache' in nt['text'], nt)
    pg.click('.nc:first-child .rtc ul.cl>li', position={'x': 8, 'y': 10}); pg.wait_for_timeout(300)
    check('liste de notes : cocher une case directement dans la carte', '☐ tache' in pg.evaluate("S.notes[0].text"))
    pg.click('.nc:first-child [data-nedit]'); pg.wait_for_timeout(300)
    check('modification : éditeur riche ouvert avec le contenu de la note', pg.evaluate("!!document.querySelector('.ov .rtf .rte')&&document.querySelector('.ov .rte').innerText.includes('Bonjour')"))
    pg.click('.ov .rte'); pg.keyboard.press('Control+End'); pg.keyboard.type(' fin'); pg.click('.ov form .btn:not(.ghost)'); pg.wait_for_timeout(300)
    check('modification : changement enregistré', 'fin' in pg.evaluate("S.notes[0].text"))
    pg.evaluate("S.layout.push({id:'wnT',type:'notes',x:0,y:0,w:6,h:10,opts:{}});go('dashboard')"); pg.wait_for_timeout(500)
    r = pg.evaluate("(()=>{const l=document.querySelector('.wnl');return l?[l.querySelectorAll('.nr').length,l.clientHeight]:null})()")
    check('widget Notes récentes : plus de 4 notes affichées quand il est grand', r is not None and r[0] > 4 and r[1] > 150, r)
    pg.evaluate("S.layout=S.layout.filter(w=>w.id!=='wnT')")
    # 3c. Notes : chaque note est un bloc libre (déplaçable, redimensionnable), comme un widget de l'accueil
    pg.evaluate("S.notes=[];S.vl={};for(let i=0;i<7;i++)addNote('Note '+i+' '+'mot '.repeat(40));go('notes')"); pg.wait_for_timeout(300)
    pg.click('#fabb'); pg.wait_for_timeout(400)
    check('bouton « Organiser » visible dans l’onglet Notes et active le mode blocs', pg.evaluate("bedit&&getComputedStyle(document.getElementById('fabb')).display!=='none'"))
    r = pg.evaluate("(()=>{const n=[...document.querySelectorAll('#view .bk.nc')];const r=n.map(e=>e.getBoundingClientRect());let ov=0;for(let i=0;i<r.length;i++)for(let j=i+1;j<r.length;j++){const a=r[i],c=r[j];if(a.left<c.right-1&&c.left<a.right-1&&a.top<c.bottom-1&&c.top<a.bottom-1)ov++}return [n.length,ov,new Set(r.map(x=>Math.round(x.left))).size]})()")
    check('notes : 7 cartes = 7 blocs indépendants, sans chevauchement, sur 3 colonnes', r[0] == 7 and r[1] == 0 and r[2] == 3, r)
    before = pg.evaluate("JSON.stringify(Object.fromEntries(Object.entries(S.vl.notes).filter(([k])=>k.startsWith('k:n-')).map(([k,v])=>[k,[v.x,v.y,v.w,v.h]])))")
    k0 = pg.evaluate("Object.keys(S.vl.notes).find(k=>k.startsWith('k:n-'))")
    pg.evaluate("(k)=>{const p=S.vl.notes[k];p.h=2;p.u=1;bDirty=true;bApply()}", k0); pg.wait_for_timeout(400)
    r = pg.evaluate("(k)=>{const e=[...document.querySelectorAll('#view .bk.nc')].find(x=>'k:n-'+x.dataset.bk.slice(2)===k);return [e.clientHeight,e.scrollHeight]}", k0)
    check('notes : une carte peut être rétrécie en dessous de son contenu (elle défile)', r[0] < r[1], r)
    pg.click('#fabb'); pg.wait_for_timeout(300)
    pg.evaluate("addNote('Nouvelle note');go('notes')"); pg.wait_for_timeout(400)
    after = pg.evaluate("JSON.stringify(Object.fromEntries(Object.entries(S.vl.notes).filter(([k])=>k.startsWith('k:n-')).map(([k,v])=>[k,[v.x,v.y,v.w,v.h]])))")
    b0, a0 = json.loads(before), json.loads(after)
    b0[k0][3] = 2
    check('notes : ajouter une note ne déplace pas les autres (clé par identifiant)', all(a0.get(k) == v for k, v in b0.items()) and len(a0) == len(b0) + 1, [before, after])
    check('notes : aucune erreur JavaScript', not errs, errs)
    pg.evaluate("S.vl={};S.notes=S.notes.slice(0,3);save();go('notes')")
    # 4. allures et cardio
    ok = pg.evaluate("""[paceErr('run','28 km/h')!=='',paceErr('run','330')!=='',paceErr('run','5:30')==='',paceErr('bike','28')==='',paceErr('bike','xyz')!=='',paceErr('swim','2:00')==='',paceErr('swim','200')!==''].every(Boolean)""")
    check('B4 : validation des allures', ok)
    check('B5 : autre cardio sans allure = pas de distance', pg.evaluate("segCalc({sp:'cardio',tg:'t',tv:20,tu:'min',reps:1}).dist===0"))
    # 5. B6 : bloc vide refusé dans le formulaire de programme
    pg.evaluate("go('sport');workoutForm()"); pg.wait_for_timeout(200); pg.click('[data-sp=run]'); pg.fill('input[name=name]', 'Test')
    pg.evaluate("document.querySelectorAll('.wks [data-f=dv],.wks [data-f=tv]').forEach(i=>{i.value='';i.dispatchEvent(new Event('input',{bubbles:true}))})")
    pg.evaluate("document.querySelector('.ov form').requestSubmit()"); pg.wait_for_timeout(200)
    check('B6 : message sur bloc sans distance ni durée', 'ni distance ni durée' in pg.inner_text('.wkerr')); pg.evaluate("document.querySelector('.ov').remove()")
    # 6. B3 : bouton d'en-tête actif en mode blocs
    pg.evaluate("go('habits')"); pg.wait_for_timeout(200); pg.evaluate("bSetEdit(true)"); pg.wait_for_timeout(200)
    pg.click('#view .vh button'); pg.wait_for_timeout(300)
    check('B3 : « Nouvelle habitude » ouvre le formulaire en mode blocs', pg.query_selector('.ov') is not None and pg.evaluate("bedit")); pg.evaluate("document.querySelector('.ov')&&document.querySelector('.ov').remove();bSetEdit(false)")
    # 6b. tâches facultatives dans un projet : hors avancement, cochables, saisie rapide
    pg.evaluate("S.plan='plus'"); pg.evaluate("S.projects.push({id:'pjT',name:'Projet test',goal:'',due:'',color:'#c9a96e',mode:'solo',status:'run',phases:[],miles:[]});projSel='pjT';go('projects')"); pg.wait_for_timeout(300)
    for t, o in [('A', False), ('B', False), ('C', True)]:
        pg.fill('#pq input[name=t]', t)
        if o: pg.check('#pq input[name=op]')
        pg.evaluate("document.querySelector('#pq').requestSubmit()"); pg.wait_for_timeout(150)
    pg.evaluate("toggleTask(S.tasks.find(t=>t.title==='A'&&t.project==='pjT').id);toggleTask(S.tasks.find(t=>t.title==='C').id)")
    r = pg.evaluate("[pjPct(pjOf('pjT')),S.tasks.find(t=>t.title==='C').opt,S.tasks.find(t=>t.title==='A'&&t.project==='pjT').opt,pjCount('pjT')]")
    check('projet : tâche facultative hors avancement (50 %, compteur à part)', r[0] == 0.5 and r[1] is True and r[2] is False and '1 / 1 facultative' in r[3], r)
    pg.evaluate("S.tasks.filter(t=>t.project==='pjT'&&!t.opt).forEach(t=>t.opt=true)")
    check('projet : seulement des facultatives → elles comptent', abs(pg.evaluate("pjPct(pjOf('pjT'))") - 2/3) < 1e-9)
    pg.evaluate("S.tasks.find(t=>t.title==='B'&&t.project==='pjT').opt=false;go('projects')"); pg.wait_for_timeout(300)
    pg.screenshot(path='/tmp/projet.png')
    check('projet : badge « Facultative » affiché, facultatives après les obligatoires', pg.evaluate("[...document.querySelectorAll('#view .pjt')].map(e=>e.classList.contains('opt')).join()") == 'false,true,true')
    pg.evaluate("S.tasks=S.tasks.filter(t=>t.project!=='pjT');S.projects=S.projects.filter(p=>p.id!=='pjT');projSel=null;S.plan='free';save()")
    # 6c. Google Agenda : synchronisation dans les deux sens (faux Google via page.route)
    import json as _j, datetime as _dt, re as _re
    G = {'ev': {}, 'n': 0, 'calls': []}
    def gstamp():
        G['n'] += 1; return '2026-12-01T00:00:%02d.000Z' % G['n']
    def groute(route):
        rq = route.request; G['calls'].append(rq.method)
        if rq.headers.get('authorization') != 'Bearer tok': return route.fulfill(status=401, body='{}')
        m = _re.search(r'/events/([^?]+)', rq.url); gid = m.group(1) if m else None
        if rq.method == 'GET':
            return route.fulfill(status=200, content_type='application/json', body=_j.dumps({'items': list(G['ev'].values())}))
        if rq.method == 'POST':
            b = _j.loads(rq.post_data); gid = b.get('id') or 'g%d' % G['n']
            if gid in G['ev']: return route.fulfill(status=409, body='{}')
            b.update(id=gid, status='confirmed', updated=gstamp()); G['ev'][gid] = b
            return route.fulfill(status=200, content_type='application/json', body=_j.dumps(b))
        if rq.method == 'PATCH':
            if gid not in G['ev']: return route.fulfill(status=404, body='{}')
            G['ev'][gid].update(_j.loads(rq.post_data)); G['ev'][gid]['updated'] = gstamp()
            return route.fulfill(status=200, content_type='application/json', body=_j.dumps(G['ev'][gid]))
        if rq.method == 'DELETE':
            G['ev'].pop(gid, None); return route.fulfill(status=204, body='')
    pg.route('https://www.googleapis.com/calendar/v3/**', groute)
    d1 = (_dt.date.today() + _dt.timedelta(days=3)).isoformat(); d2 = (_dt.date.today() + _dt.timedelta(days=5)).isoformat()
    G['ev']['iphone1'] = {'id': 'iphone1', 'status': 'confirmed', 'summary': 'Dentiste (iPhone)', 'updated': gstamp(), 'start': {'dateTime': d1 + 'T14:30:00+01:00'}, 'end': {'dateTime': d1 + 'T15:00:00+01:00'}}
    G['ev']['iphone2'] = {'id': 'iphone2', 'status': 'confirmed', 'summary': 'Anniversaire', 'updated': gstamp(), 'start': {'date': d2}, 'end': {'date': d2}}
    pg.evaluate("GC_CLIENT='test.apps.googleusercontent.com';localStorage.setItem('atlas.gc',JSON.stringify({on:true,tok:'tok',exp:Date.now()+3e6}));S.events=S.events.filter(e=>!e.gid);S.events.push({id:'loc1',title:'Match ATLAS',date:'%s',start:'18:00',end:'20:00',imp:0})" % d1)
    pg.evaluate("gcSync(true)"); pg.wait_for_timeout(600)
    r = pg.evaluate("[S.events.find(e=>e.gid==='iphone1'),S.events.find(e=>e.gid==='iphone2'),S.events.find(e=>e.id==='loc1')]")
    check('Google → ATLAS : événement de l’iPhone importé à la bonne heure', r[0] and r[0]['date'] == d1 and r[0]['start'] == '14:30' and r[0]['end'] == '15:00', r[0])
    check('Google → ATLAS : événement « toute la journée »', r[1] and r[1]['allDay'] is True and r[1]['date'] == d2, r[1])
    check('ATLAS → Google : événement créé dans ATLAS envoyé une seule fois', r[2] and r[2].get('gid') and G['ev'].get(r[2]['gid'], {}).get('summary') == 'Match ATLAS' and [e['summary'] for e in G['ev'].values()].count('Match ATLAS') == 1, [r[2], G['calls']])
    npost = G['calls'].count('POST')
    pg.evaluate("gcSync(true)"); pg.wait_for_timeout(500)
    check('deuxième synchro : ni doublon ni nouvel envoi', G['calls'].count('POST') == npost and pg.evaluate("S.events.filter(e=>e.gid==='iphone1').length") == 1, G['calls'])
    pg.evaluate("const e=S.events.find(e=>e.id==='loc1');e.title='Match ATLAS (modifié)';gcTouch(e);gcSync(true)"); pg.wait_for_timeout(500)
    gl = pg.evaluate("S.events.find(e=>e.id==='loc1').gid")
    check('modification dans ATLAS → Google', G['ev'][gl]['summary'] == 'Match ATLAS (modifié)')
    G['ev']['iphone1']['summary'] = 'Dentiste déplacé'; G['ev']['iphone1']['start'] = {'dateTime': d1 + 'T16:00:00+01:00'}; G['ev']['iphone1']['end'] = {'dateTime': d1 + 'T16:30:00+01:00'}; G['ev']['iphone1']['updated'] = gstamp()
    G['ev'].pop('iphone2')
    pg.evaluate("gcSync(true)"); pg.wait_for_timeout(500)
    r = pg.evaluate("[S.events.find(e=>e.gid==='iphone1'),!!S.events.find(e=>e.gid==='iphone2')]")
    check('modification et suppression sur l’iPhone → ATLAS', r[0]['title'] == 'Dentiste déplacé' and r[0]['start'] == '16:00' and r[1] is False, r)
    pg.evaluate("const e=S.events.find(e=>e.id==='loc1');S.events=S.events.filter(x=>x!==e);gcGone(e);gcSync(true)"); pg.wait_for_timeout(500)
    check('suppression dans ATLAS → Google', gl not in G['ev'] and not pg.evaluate("(S.gdel||[]).length"))
    G['ev']['atl6c6f6332'] = {'id': 'atl6c6f6332', 'status': 'confirmed', 'summary': 'Déjà envoyé par l’autre appareil', 'updated': gstamp(), 'start': {'dateTime': d1 + 'T08:00:00+01:00'}, 'end': {'dateTime': d1 + 'T09:00:00+01:00'}}
    pg.evaluate("S.events.push({id:'loc2',title:'Réunion',date:'%s',start:'08:00',end:'09:00',imp:0});gcSync(true)" % d1); pg.wait_for_timeout(600)
    check('deux appareils envoient le même événement : pas de doublon', pg.evaluate("S.events.filter(e=>e.gid==='atl6c6f6332').length") == 1 and G['ev']['atl6c6f6332']['summary'] == 'Réunion' and len([e for e in G['ev'] if e.startswith('atl6c6f6332')]) == 1)
    pg.evaluate("go('calendar')"); pg.wait_for_timeout(200)
    check('Calendrier : bouton Google affiché', pg.query_selector('#gcr') is not None)
    pg.evaluate("localStorage.setItem('atlas.gc',JSON.stringify({on:true,tok:'',exp:0}));go('calendar')"); pg.wait_for_timeout(200)
    check('jeton expiré : bouton « Reconnecter Google », rien n’est envoyé', pg.query_selector('#gcc') is not None)
    pg.evaluate("localStorage.removeItem('atlas.gc');GC_CLIENT='';S.events=S.events.filter(e=>!e.gid)"); pg.unroute('https://www.googleapis.com/calendar/v3/**')
    # 7. administrateur
    st = lambda: pg.evaluate("[isAdmin,!!document.querySelector('#nav [data-n=office]')]")
    check('visiteur non connecté : pas administrateur', st() == [False, False])
    pg.evaluate("SB.sess={at:'x',rt:'y',exp:9e9,email:'autre@x.fr',uid:'u'};detectAdmin('quiet')"); pg.wait_for_timeout(300)
    check('autre compte : pas administrateur', st() == [False, False])
    pg.evaluate("SB.sess={at:'x',rt:'y',exp:9e9,email:'Julien.CLN.2006@gmail.com',uid:'u'};detectAdmin('quiet')"); pg.wait_for_timeout(300)
    check('compte administrateur : accès Bureau', st() == [True, True])
    pg.evaluate("go('office')"); pg.wait_for_timeout(300)
    r = pg.evaluate("[document.querySelectorAll('#view .of-seat.on').length,OFFICE_AGENTS.length,document.querySelectorAll('#view .of-seat:not(.on)').length,document.querySelectorAll('#view .of-cat').length]")
    check('Bureau : chaque agent assis à son poste, un poste libre, plus de catalogue à part', r[0] == r[1] and r[1] > 0 and r[2] == 1 and r[3] == 0, r)
    pg.screenshot(path='/tmp/bureau.png', full_page=True)
    pg.evaluate("SB.sess=null;detectAdmin('quiet')"); pg.wait_for_timeout(300)
    check('après déconnexion : plus administrateur', st() == [False, False])
    # 8. export / import
    pg.evaluate("go('settings')"); pg.wait_for_timeout(300)
    with pg.expect_download() as d: pg.click('#exf')
    check('export : fichier atlas-AAAA-MM-JJ.json', d.value.suggested_filename.startswith('atlas-') and d.value.suggested_filename.endswith('.json'))
    # 9. barre de navigation (plan Gratuit) : pas de chevauchement, un cadenas par groupe
    r = pg.evaluate("""(()=>{const bs=[...document.querySelectorAll('#nav > *')].filter(e=>e.getBoundingClientRect().width);let ov=0;for(let i=0;i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const a=bs[i].getBoundingClientRect(),c=bs[j].getBoundingClientRect();if(a.left<c.right-1&&c.left<a.right-1&&a.top<c.bottom-1&&c.top<a.bottom-1)ov++}return [ov,document.querySelectorAll('.lkst').length]})()""")
    check('navigation : sans chevauchement, 2 groupes verrouillés', r == [0, 2], r)
    pm = npage(b, viewport={'width': 390, 'height': 800}); pm.goto(URL); pm.wait_for_timeout(600); pm.evaluate("go('calendar')"); pm.wait_for_timeout(300)
    check('Calendrier sur téléphone : la grille du mois tient dans l’écran', pm.evaluate("(()=>{const g=document.querySelector('.cg');return g.scrollWidth<=g.clientWidth+1&&g.closest('.panel').getBoundingClientRect().right<=innerWidth})()"))
    pm.close()
    # 9 bis. zoom des widgets et barre façon Dock
    pz, zerr = page(b)
    pz.evaluate("go('dashboard')"); pz.wait_for_timeout(1200)
    el = pz.query_selector('.w.zl'); el.scroll_into_view_if_needed(); pz.wait_for_timeout(300); bx = el.bounding_box()
    want = pz.evaluate("(()=>{const w=document.querySelector('.w.zl');return WVIEW[S.layout.find(x=>x.id===w.dataset.id).type]})()")
    pz.mouse.click(bx['x'] + bx['width'] - 30, bx['y'] + bx['height'] - 12); pz.wait_for_timeout(120)
    mid = pz.evaluate("document.querySelectorAll('.zgh').length")
    pz.wait_for_timeout(1300)
    check('zoom : clic sur un widget, son onglet s’ouvre avec l’animation', mid == 1 and pz.evaluate('view') == want and pz.evaluate("document.querySelectorAll('.zgh').length===0&&!zBusy&&!document.getElementById('view').style.zIndex"), [mid, want, pz.evaluate('view')])
    pz.evaluate("go('dashboard')"); pz.wait_for_timeout(1000)
    check('zoom : retour sur l’accueil sans reste d’animation', pz.evaluate("zBack===null&&!!document.querySelector('#grid .w')&&getComputedStyle(document.getElementById('grid')).opacity==='1'"))
    pz.evaluate("setEdit(true)"); pz.wait_for_timeout(300)
    check('zoom : désactivé en mode modification', pz.evaluate("document.querySelectorAll('.w.zl').length===0")); pz.evaluate("setEdit(false)")
    nb = pz.query_selector_all('#nav .nb')[2].bounding_box(); pz.mouse.move(nb['x'] + 20, nb['y'] + nb['height'] / 2); pz.wait_for_timeout(300)
    mg = pz.evaluate("[...document.querySelectorAll('#nav .nb')].slice(1,4).map(b=>+b.style.getPropertyValue('--mg'))")
    check('Dock : l’icône survolée grossit, ses voisines un peu moins', mg[1] > 1.25 and 1 < mg[0] < mg[1] and 1 < mg[2] < mg[1], mg)
    check('zoom : aucune erreur JavaScript', not zerr, zerr)
    pz.close()
    pg.close()
    # 10. synchronisation entre deux appareils (faux Supabase ; l'hôte contient « supabase » pour contourner le service worker)
    def dev():
        pg, e = page(b); pg.evaluate("SB_URL='http://supabase.localhost:8124';SB_KEY='k'"); return pg
    A, B = dev(), dev()
    A.evaluate("S.name='Phone';save();go('settings')"); A.wait_for_timeout(300)
    A.fill('#sbf [name=e]', 'a@b.fr'); A.fill('#sbf [name=p]', 'secret-1234567'); A.click('[data-m=up]'); A.wait_for_timeout(1200)
    check('sync : compte créé et données poussées', mock_supabase.DB.get('u-1', {}).get('data', {}).get('name') == 'Phone')
    B.evaluate("go('settings')"); B.wait_for_timeout(300)
    B.fill('#sbf [name=e]', 'a@b.fr'); B.fill('#sbf [name=p]', 'badpass'); B.click('[data-m=in]'); B.wait_for_timeout(800)
    check('sync : mauvais mot de passe refusé avec message', 'incorrect' in B.inner_text('#sbs'))
    B.fill('#sbf [name=p]', 'secret-1234567'); B.click('[data-m=in]'); B.wait_for_timeout(1000)
    check('sync : choix des données proposé à la première connexion', 'existent déjà' in B.inner_text('.ov h3'))
    B.click('[data-a=acc]'); B.wait_for_timeout(600)
    check('sync : données du compte reprises', B.evaluate("S.name") == 'Phone')
    B.wait_for_timeout(4000); A.evaluate("S.name='Phone2';save()"); A.wait_for_timeout(3800)
    B.evaluate("sbSync(true)"); B.wait_for_timeout(800)
    check('sync : une modification de A arrive sur B', B.evaluate("S.name") == 'Phone2')

    # 11. rester connecté : jetons rafraîchis, session conservée, base préservée
    C = dev()
    C.evaluate("S.name='Persist';save();go('settings')"); C.wait_for_timeout(300)
    C.fill('#sbf [name=e]', 'keep@b.fr'); C.fill('#sbf [name=p]', 'secret-1234567')
    check('connexion : case « Rester connecté » cochée par défaut', C.is_checked('#sbk'))
    C.click('[data-m=up]'); C.wait_for_timeout(1200)
    check('session enregistrée de façon durable (localStorage)', C.evaluate("!!localStorage.getItem('atlas.sb')&&!sessionStorage.getItem('atlas.sb')"))
    C.evaluate("SB.sess.base=12345;SB.sess.exp=0;sbStore()")
    mock_supabase.MODE['refresh_calls'] = 0
    C.evaluate("Promise.all([sbToken(),sbToken(),sbToken()])"); C.wait_for_timeout(800)
    check('jeton expiré : un seul rafraîchissement même en parallèle', mock_supabase.MODE['refresh_calls'] == 1, mock_supabase.MODE['refresh_calls'])
    check('après rafraîchissement : toujours connecté, base conservée', C.evaluate("!!SB.sess&&SB.sess.base===12345&&SB.sess.exp>Date.now()/1000"))
    C.evaluate("SB.sess.exp=0;sbStore()"); mock_supabase.MODE['refresh_status'] = 500
    C.evaluate("sbToken()"); C.wait_for_timeout(500)
    check('panne du serveur au rafraîchissement : la session est conservée', C.evaluate("!!SB.sess"))
    mock_supabase.MODE['refresh_status'] = 200
    C.evaluate("SB.sess.rt='rt-faux';SB.sess.exp=0;sbStore()"); C.evaluate("sbToken()"); C.wait_for_timeout(500)
    check('jeton refusé définitivement : déconnexion avec message', C.evaluate("SB.sess===null&&!localStorage.getItem('atlas.sb')"))
    # connexion limitée à la fenêtre
    D = dev(); D.evaluate("go('settings')"); D.wait_for_timeout(300)
    D.fill('#sbf [name=e]', 'keep@b.fr'); D.fill('#sbf [name=p]', 'secret-1234567'); D.uncheck('#sbk'); D.click('[data-m=in]'); D.wait_for_timeout(1200)
    check('« Rester connecté » décochée : session limitée à la fenêtre (sessionStorage)', D.evaluate("!!sessionStorage.getItem('atlas.sb')&&!localStorage.getItem('atlas.sb')"), D.evaluate("SB.msg"))
    b.close()
print('\n%d échec(s)' % len(fails)); sys.exit(1 if fails else 0)
