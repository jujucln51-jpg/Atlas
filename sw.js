/* ATLAS — service worker : l'app s'ouvre même sans réseau.
   Change VERSION à chaque mise en ligne pour forcer la mise à jour du cache. */
const VERSION='atlas-v15';
const SHELL=['./','index.html','manifest.webmanifest','icons/icon-192.png','icons/icon-512.png','icons/apple-touch-icon.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(VERSION).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==VERSION).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  /* données météo et géolocalisation : toujours le réseau, jamais de cache */
  if(/open-meteo|bigdatacloud|supabase|google|gstatic/.test(u.hostname))return;
  /* page principale : réseau d'abord (pour voir les mises à jour), cache si hors-ligne */
  if(r.mode==='navigate'||u.pathname.endsWith('/index.html')){
    e.respondWith(fetch(r).then(res=>{const c=res.clone();caches.open(VERSION).then(x=>x.put('index.html',c));return res}).catch(()=>caches.match('index.html')));return}
  /* le reste (icônes, polices) : cache d'abord, puis réseau */
  e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>{if(res&&(res.ok||res.type==='opaque')){const c=res.clone();caches.open(VERSION).then(x=>x.put(r,c))}return res}).catch(()=>m)));
});
