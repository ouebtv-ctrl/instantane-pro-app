#!/usr/bin/env python3
"""Fonctionnement sans réseau des versions Netlify (Pro et To Go), ajouté le 29 novembre 2026.

ajouter(SORTIE_DIR, nom) écrit SORTIE_DIR/sw.js et inscrit son enregistrement dans index.html.

Ce que fait le téléphone :
 - à la première ouverture, il garde une copie de l'outil, des images de l'accueil, des icônes,
   des polices et de la bibliothèque ZIP ;
 - ensuite, à chaque lancement, il demande la dernière version au réseau ; si la réponse tarde plus
   de 1,5 seconde ou s'il n'y a pas de réseau, il ouvre aussitôt la copie gardée (la nouvelle version
   est alors rangée pour le lancement suivant) ;
 - une nouvelle version publiée sur Netlify remplace la copie toute seule.
Rien d'autre n'est gardé : les photos et vidéos de l'utilisateur ne passent jamais par ici.
"""
import hashlib, json, os, re, sys

JSZIP = 'https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js'

SW = r"""/* %(nom)s : fonctionnement sans réseau, version %(v)s */
const V = 'instantane-%(v)s';
const LOCAL = %(local)s;
const EXT = %(ext)s;
const FONTS = %(fonts)s;
self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil((async () => {
    const c = await caches.open(V);
    await c.addAll(LOCAL.map(u => new Request(u, { cache:'reload' })));
    for (const u of EXT){ try { const r = await fetch(u, { mode:'cors' }); if (r.ok) await c.put(u, r); } catch(e){} }
    for (const u of FONTS){
      try {
        const r = await fetch(u, { mode:'cors' }); if (!r.ok) continue;
        const t = await r.clone().text(); await c.put(u, r);
        const files = []; const re = /\/\*\s*([\w-]+)\s*\*\/\s*@font-face\s*\{[^}]*?url\((https:[^)]+)\)/g; let m;
        while ((m = re.exec(t))) if (m[1] === 'latin' || m[1] === 'latin-ext') files.push(m[2]);
        await Promise.all(files.map(async f => { try { const fr = await fetch(f, { mode:'cors' }); if (fr.ok) await c.put(f, fr); } catch(e){} }));
      } catch(e){}
    }
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith('instantane-') && k !== V) await caches.delete(k);
    await self.clients.claim();
  })());
});
async function page(e){
  const c = await caches.open(V);
  const net = fetch(e.request).then(async r => { if (r && r.ok){ await c.put('./', r.clone()); } return r && r.ok ? r : null; }).catch(() => null);
  e.waitUntil(net);
  const kept = (await c.match('./')) || (await c.match('index.html'));
  if (!kept) return (await net) || Response.error();
  const late = new Promise(res => setTimeout(() => res(null), 1500));
  return (await Promise.race([net, late])) || kept;
}
async function asset(req){
  const c = await caches.open(V);
  const kept = await c.match(req, { ignoreSearch:new URL(req.url).origin === location.origin }); /* les polices ne diffèrent que par la fin de leur adresse : ne jamais l’ignorer */
  if (kept) return kept;
  const r = await fetch(req);
  if (r && (r.ok || r.type === 'opaque')) { try { await c.put(req, r.clone()); } catch(e){} }
  return r;
}
self.addEventListener('fetch', e => {
  const r = e.request; if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (r.mode === 'navigate' && u.origin === location.origin){ e.respondWith(page(e)); return; }
  if (r.headers.has('range')) return;
  if (u.origin === location.origin || /^(fonts\.googleapis\.com|fonts\.gstatic\.com|cdnjs\.cloudflare\.com)$/.test(u.hostname)) e.respondWith(asset(r));
});
"""

REG = ("<script>/* fonctionnement sans réseau */if('serviceWorker' in navigator&&(location.protocol==='https:'||location.hostname==='127.0.0.1'))"
       "{addEventListener('load',function(){try{navigator.serviceWorker.register('sw.js').catch(function(){})}catch(e){}})}</script>")


def ajouter(out_dir, nom):
    idx = os.path.join(out_dir, 'index.html')
    s = open(idx, encoding='utf-8').read()
    if 'navigator.serviceWorker.register' not in s:
        if s.count('</body>') != 1:
            sys.exit('ÉCHEC : </body> introuvable ou en double dans index.html.')
        s = s.replace('</body>', REG + '</body>')
        open(idx, 'w', encoding='utf-8').write(s)
    local = ['./', 'index.html', 'manifest.webmanifest']
    for f in sorted(os.listdir(out_dir)):
        if re.match(r'icone-\d+\.png$', f) or f == 'logo.png':
            local.append(f)
    acc = os.path.join(out_dir, 'accueil')
    if os.path.isdir(acc):
        local += ['accueil/' + f for f in sorted(os.listdir(acc)) if not f.startswith('.')]
    sig = os.path.join(out_dir, 'signature')  # signature de fin V31 du perso (14 décembre 2026)
    if os.path.isdir(sig):
        local += ['signature/' + f for f in sorted(os.listdir(sig)) if not f.startswith('.')]
    fonts = sorted(set(re.findall(r'https://fonts\.googleapis\.com/css2\?[^"\'\s)]+', s)))
    ext = [JSZIP] if JSZIP in s else []
    h = hashlib.sha256()
    for f in local[1:]:
        h.update(f.encode()); h.update(open(os.path.join(out_dir, f), 'rb').read())
    v = h.hexdigest()[:12]
    open(os.path.join(out_dir, 'sw.js'), 'w', encoding='utf-8').write(SW % {
        'nom': nom, 'v': v, 'local': json.dumps(local), 'ext': json.dumps(ext), 'fonts': json.dumps([f.replace('&amp;', '&') for f in fonts])})
    print('Sans réseau : sw.js, version', v, '(' + str(len(local)) + ' fichiers gardés)')
