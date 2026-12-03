"""Tests de sécurité d'ATLAS : XSS (données hostiles dans tous les champs), CSP, import de sauvegarde.
Lancer :  python3 tests/test_securite.py   (CHROME=/chemin/vers/chrome si besoin)"""
import os, sys, http.server, threading, functools, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
# pas de proxy du système ; le faux Supabase répond sur supabase.localhost (résolu vers 127.0.0.1)
ARGS = ['--no-sandbox', '--no-proxy-server', '--host-resolver-rules=MAP supabase.localhost 127.0.0.1', '--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessSendPreflights,BlockInsecurePrivateNetworkRequests']
fails = []
def check(name, ok, detail=''):
    print(('OK     ' if ok else 'ÉCHEC ') + name + (' — ' + str(detail)[:300] if detail and not ok else ''))
    if not ok: fails.append(name)
os.chdir(ROOT)
H = functools.partial(http.server.SimpleHTTPRequestHandler); H.func.log_message = lambda *a: None
web = http.server.ThreadingHTTPServer(('127.0.0.1', 8125), H); threading.Thread(target=web.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:8125/index.html'
def nocsp(pg):
    # les tests XSS doivent prouver que l'échappement tient SEUL : on retire la CSP pour ces pages (elle est testée plus bas)
    import re
    def strip(route):
        r = route.fetch(); route.fulfill(response=r, body=re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', r.text()))
    pg.route('**/index.html', strip); return pg
PAY = '"\'><img src=x onerror=window.__x=1></textarea><svg/onload=window.__x=1><script>window.__x=1</script>'
VIEWS = ['dashboard', 'notes', 'brain', 'goals', 'calendar', 'finance', 'sport', 'habits', 'projects', 'settings', 'subs', 'office']

# Remplit toute la sauvegarde avec des chaînes hostiles (champs texte ET identifiants), sans changer la structure.
POISON = """(PAY)=>{
  const ids=new Set();(function f(o){if(o&&typeof o==='object'){for(const k in o){if(k==='id'&&typeof o[k]==='string')ids.add(o[k]);f(o[k])}}})(S);
  const TXT=new Set(['title','name','text','city','note','goal','unit','cat','tags','label','desc','html','email','time','q','a','sub','phase','project','cond','d','date','start','end','due','color','mode','stroke','equip','pace','zone','kind']);
  (function f(o,key){if(o&&typeof o==='object'){for(const k in o){const v=o[k];
      if(typeof v==='string'){if(ids.has(v))o[k]=v+PAY;else if(TXT.has(k)&&!/^(sport|run|swim|bike|walk|cardio|gym|noir|ivoire)$/.test(v))o[k]=v+PAY}
      else f(v,k)}}})(S);
  S.name='Julien'+PAY;
}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=ARGS)
    pg = nocsp(b.new_page(viewport={'width': 1400, 'height': 900})); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: (errs.append('DIALOG ' + d.message), d.dismiss()))
    pg.goto(URL); pg.wait_for_timeout(800)
    # données de démonstration riches : une note, un projet, une fiche Cortex, un programme détaillé…
    pg.evaluate("""addNote('x',true,'<b>x</b>');S.plan='atlas';S.preview='admin';
      S.projects.push({id:'pj1',name:'P',goal:'g',due:'',color:'#c9a96e',mode:'solo',status:'run',phases:[],miles:[]});
      S.brain.cards.push({id:'c1',title:'t',text:'t',cat:'',tags:'a',ts:1,upd:1});
      S.workouts.push({id:'wk1',name:'W',sport:'gym',warm:5,exercises:[{id:'e1',name:'Squat',sets:3,reps:10,rest:''}]});
      S.layout=Object.keys(WT).map((t,i)=>({id:'w'+i,type:t,x:(i%4)*3,y:Math.floor(i/4)*4,w:3,h:4,opts:{}}));save()""")
    pg.evaluate(POISON, PAY); pg.evaluate("save()")
    pg.reload(); pg.wait_for_timeout(900)
    for v in VIEWS:
        try: pg.evaluate(f"go('{v}')"); pg.wait_for_timeout(250)
        except Exception as e: errs.append(f'{v}: {e}')
    bad = pg.evaluate("""(()=>({x:window.__x||0,img:document.querySelectorAll('img[src="x"]').length,svg:document.querySelectorAll('svg[onload]').length,sc:[...document.querySelectorAll('script')].filter(s=>s.textContent.includes('__x')).length,on:[...document.querySelectorAll('*')].filter(e=>[...e.attributes].some(a=>/^on/i.test(a.name))).length}))()""")
    check('XSS : aucune exécution après rendu de toutes les vues avec des données hostiles', bad['x'] == 0 and bad['img'] == 0 and bad['svg'] == 0 and bad['sc'] == 0 and bad['on'] == 0, bad)
    # fenêtres de modification des éléments (formulaires pré-remplis avec les données hostiles)
    pg.evaluate("go('notes')"); pg.wait_for_timeout(200)
    for sel in ['.nc [data-nedit]']:
        try: pg.click(sel); pg.wait_for_timeout(250); pg.evaluate("document.querySelector('.ov')&&document.querySelector('.ov').remove()")
        except Exception as e: errs.append(str(e))
    pg.evaluate("go('calendar');eventForm&&eventForm(S.events[0])"); pg.wait_for_timeout(250)
    pg.evaluate("go('goals');goalForm&&goalForm(S.goals[0])"); pg.wait_for_timeout(250)
    pg.evaluate("go('habits');habitForm&&habitForm(S.habits[0])"); pg.wait_for_timeout(250)
    pg.evaluate("go('sport');workoutForm&&workoutForm(S.workouts[0])"); pg.wait_for_timeout(250)
    bad2 = pg.evaluate("(()=>({x:window.__x||0,img:document.querySelectorAll('img[src=\"x\"]').length,svg:document.querySelectorAll('svg[onload]').length}))()")
    check('XSS : aucune exécution dans les formulaires de modification', bad2['x'] == 0 and bad2['img'] == 0 and bad2['svg'] == 0, bad2)
    check('XSS : aucune erreur JavaScript ni boîte de dialogue pendant le test', not errs, errs[:3])
    # recherche globale et export
    pg.evaluate("go('dashboard')"); pg.wait_for_timeout(200)
    try:
        pg.keyboard.press('Control+k'); pg.wait_for_timeout(200); pg.keyboard.type('Julien'); pg.wait_for_timeout(300)
    except Exception: pass
    bad3 = pg.evaluate("(()=>({x:window.__x||0,img:document.querySelectorAll('img[src=\"x\"]').length}))()")
    check('XSS : recherche globale sûre', bad3['x'] == 0 and bad3['img'] == 0, bad3)
    pg.close()

    # variante large : TOUTES les chaînes libres de la sauvegarde sont piégées (sauf les énumérations de structure)
    pg = nocsp(b.new_page(viewport={'width': 1400, 'height': 900})); errs2 = []
    pg.on('pageerror', lambda e: errs2.append(str(e))); pg.on('dialog', lambda d: d.dismiss())
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.evaluate("""addNote('x',true,'<b>x</b>');S.plan='atlas';S.preview='admin';
      S.projects.push({id:'pj1',name:'P',goal:'g',due:'',color:'#c9a96e',mode:'solo',status:'run',phases:[],miles:[]});
      S.brain.cards.push({id:'c1',title:'t',text:'t',cat:'',tags:'a',ts:1,upd:1});
      S.layout=Object.keys(WT).map((t,i)=>({id:'w'+i,type:t,x:(i%4)*3,y:Math.floor(i/4)*4,w:3,h:4,opts:{}}));save()""")
    pg.evaluate("""(PAY)=>{const EN=new Set(['type','theme','plan','preview','sport','link','mode','cond','c','status','sp','tg','du','tu','kind','stroke','equip','zone','rt','rs','t','v','id','activeProgram','workoutId','day','project','phase','cat','goal','habit']);
      (function f(o){if(o&&typeof o==='object'){for(const k in o){const v=o[k];if(typeof v==='string'){if(!EN.has(k))o[k]=v+PAY}else f(v)}}})(S);save()}""", PAY)
    pg.reload(); pg.wait_for_timeout(900)
    for v in VIEWS:
        try: pg.evaluate(f"go('{v}')"); pg.wait_for_timeout(200)
        except Exception as e: pass
    bad4 = pg.evaluate("(()=>({x:window.__x||0,img:document.querySelectorAll('img[src=\"x\"]').length,svg:document.querySelectorAll('svg[onload]').length,sc:[...document.querySelectorAll('script')].filter(s=>s.textContent.includes('__x')).length}))()")
    check('XSS (variante large) : aucune exécution quand toutes les chaînes libres sont piégées', bad4['x'] == 0 and bad4['img'] == 0 and bad4['svg'] == 0 and bad4['sc'] == 0, bad4)
    pg.close()

    # CSP réelle : aucune violation en usage normal, scripts injectés et requêtes vers un site tiers bloqués
    import maj_csp, re
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', html)
    check('CSP : présente et à jour (relancer tests/maj_csp.py après avoir modifié un script)', bool(m) and m.group(1) == maj_csp.build(html), 'à régénérer')
    pg = b.new_page(viewport={'width': 1400, 'height': 900}); viol = []
    pg.on('console', lambda c: viol.append(c.text) if 'Content Security Policy' in c.text else None)
    pg.goto(URL); pg.wait_for_timeout(1200)
    pg.evaluate("S.plan='atlas';S.preview='admin';save()")
    for v in VIEWS:
        pg.evaluate(f"go('{v}')"); pg.wait_for_timeout(200)
    check('CSP : aucune violation en parcourant toutes les vues', not viol, viol[:2])
    r = pg.evaluate("""(async()=>{const s=document.createElement('script');s.textContent='window.__c=1';document.head.append(s);
      let f='ok';try{await fetch('https://evil.example/x')}catch(e){f='bloque'}
      const i=document.createElement('div');i.innerHTML='<img src=x onerror=window.__c2=1>';document.body.append(i);await new Promise(r=>setTimeout(r,300));
      return {inline:window.__c||0,fetch:f,handler:window.__c2||0}})()""")
    check('CSP : script injecté, handler en ligne et requête vers un site tiers bloqués', r['inline'] == 0 and r['fetch'] == 'bloque' and r['handler'] == 0, r)
    pg.close()

    # import d'une sauvegarde piégée
    pg = nocsp(b.new_page()); pg.goto(URL); pg.wait_for_timeout(700)
    r = pg.evaluate("""(()=>{const o=JSON.parse('{"events":[],"layout":[],"__proto__":{"polluted":1},"constructor":{"prototype":{"polluted2":1}},"theme":"noir"}',typeof safeJSON==='function'?undefined:undefined);
      let t=typeof safeParse==='function'?safeParse('{"events":[],"layout":[],"__proto__":{"polluted":1}}'):null;
      return {has:typeof safeParse,p1:({}).polluted||0,t:t&&Object.keys(t)}})()""")
    check('import : pas de pollution de prototype', r['p1'] == 0, r)
    check('import : fonction safeParse présente (clés dangereuses retirées)', r['has'] == 'function' and '__proto__' not in (r['t'] or []) , r)
    pg.close()
    pg = nocsp(b.new_page()); pg.goto(URL); pg.wait_for_timeout(600)
    r = pg.evaluate("sbLogin('x@y.fr','court',true).then(()=>'accepte',e=>e.message)")
    check('inscription : mot de passe de moins de 10 caractères refusé avant tout appel réseau', '10 caract' in str(r), r)
    pg.close()
    b.close()
print('\n%d échec(s)' % len(fails)); sys.exit(1 if fails else 0)
