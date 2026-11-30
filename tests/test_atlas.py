"""Tests de non-régression d'ATLAS (Playwright + Chrome). Lancer :  python3 tests/test_atlas.py
Prérequis : python3 -m pip install playwright ; Chrome installé (chemin CHROME ci-dessous).
Chaque ligne affichée finit par OK ou ÉCHEC ; le script se termine par le nombre d'échecs."""
import os, sys, http.server, threading, functools
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mock_supabase
from playwright.sync_api import sync_playwright
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
fails = []
def check(name, ok, detail=''):
    print(('OK     ' if ok else 'ÉCHEC ') + name + (' — ' + str(detail) if detail and not ok else '')); 
    if not ok: fails.append(name)

os.chdir(ROOT)
H = functools.partial(http.server.SimpleHTTPRequestHandler); H.func.log_message = lambda *a: None
web = http.server.ThreadingHTTPServer(('127.0.0.1', 8123), H); threading.Thread(target=web.serve_forever, daemon=True).start()
mock_supabase.start()
URL = 'http://127.0.0.1:8123/index.html'
def page(b, w=1400, h=900):
    pg = b.new_page(viewport={'width': w, 'height': h}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(800); return pg, errs

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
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
    pg.close()
    # 10. synchronisation entre deux appareils (faux Supabase ; l'hôte contient « supabase » pour contourner le service worker)
    def dev():
        pg, e = page(b); pg.evaluate("SB_URL='http://supabase.localhost:8124';SB_KEY='k'"); return pg
    A, B = dev(), dev()
    A.evaluate("S.name='Phone';save();go('settings')"); A.wait_for_timeout(300)
    A.fill('#sbf [name=e]', 'a@b.fr'); A.fill('#sbf [name=p]', 'secret1'); A.click('[data-m=up]'); A.wait_for_timeout(1200)
    check('sync : compte créé et données poussées', mock_supabase.DB.get('u-1', {}).get('data', {}).get('name') == 'Phone')
    B.evaluate("go('settings')"); B.wait_for_timeout(300)
    B.fill('#sbf [name=e]', 'a@b.fr'); B.fill('#sbf [name=p]', 'badpass'); B.click('[data-m=in]'); B.wait_for_timeout(800)
    check('sync : mauvais mot de passe refusé avec message', 'incorrect' in B.inner_text('#sbs'))
    B.fill('#sbf [name=p]', 'secret1'); B.click('[data-m=in]'); B.wait_for_timeout(1000)
    check('sync : choix des données proposé à la première connexion', 'existent déjà' in B.inner_text('.ov h3'))
    B.click('[data-a=acc]'); B.wait_for_timeout(600)
    check('sync : données du compte reprises', B.evaluate("S.name") == 'Phone')
    B.wait_for_timeout(4000); A.evaluate("S.name='Phone2';save()"); A.wait_for_timeout(3800)
    B.evaluate("sbSync(true)"); B.wait_for_timeout(800)
    check('sync : une modification de A arrive sur B', B.evaluate("S.name") == 'Phone2')

    # 11. rester connecté : jetons rafraîchis, session conservée, base préservée
    C = dev()
    C.evaluate("S.name='Persist';save();go('settings')"); C.wait_for_timeout(300)
    C.fill('#sbf [name=e]', 'keep@b.fr'); C.fill('#sbf [name=p]', 'secret1')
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
    D.fill('#sbf [name=e]', 'keep@b.fr'); D.fill('#sbf [name=p]', 'secret1'); D.uncheck('#sbk'); D.click('[data-m=in]'); D.wait_for_timeout(1200)
    check('« Rester connecté » décochée : session limitée à la fenêtre (sessionStorage)', D.evaluate("!!sessionStorage.getItem('atlas.sb')&&!localStorage.getItem('atlas.sb')"), D.evaluate("SB.msg"))
    b.close()
print('\n%d échec(s)' % len(fails)); sys.exit(1 if fails else 0)
