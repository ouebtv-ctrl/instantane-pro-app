/* Instantané To Go 333 : fonctionnement sans réseau, version 3765c826ee7a */
const V = 'instantane-3765c826ee7a';
const LOCAL = ["./", "index.html", "manifest.webmanifest", "icone-180.png", "icone-192.png", "icone-512.png", "logo.png", "accueil/a-faitdivers.webp", "accueil/a-fleuve.webp", "accueil/a-jeux.webp", "accueil/a-memoire.webp", "accueil/a-musique.webp", "accueil/a-nature.webp", "accueil/a-portrait.webp", "accueil/a-sport.webp", "accueil/logo-brun.png", "signature/case-1.jpg", "signature/case-2.jpg", "signature/case-3.jpg", "signature/case-4.jpg", "signature/case-5.jpg", "signature/case-6.jpg", "signature/case-7.jpg", "signature/case-8.jpg", "signature/portrait.jpg", "signature/q.wav"];
const EXT = ["https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js"];
const FONTS = ["https://fonts.googleapis.com/css2?family=Poppins:ital,wght@0,500;0,600;0,700;0,800;1,500;1,600;1,800&display=swap", "https://fonts.googleapis.com/css2?family=Roboto+Condensed:ital,wght@0,400;0,500;0,700;0,800;0,900;1,700&family=Newsreader:ital,wght@0,600;1,500&family=Inter+Tight:wght@600;700&display=swap", "https://fonts.googleapis.com/css2?family=Roboto+Condensed:ital,wght@0,700;0,800;0,900;1,700;1,800;1,900&family=Kaushan+Script&display=swap", "https://fonts.googleapis.com/css2?family=Roboto:wght@700&display=swap"];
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
