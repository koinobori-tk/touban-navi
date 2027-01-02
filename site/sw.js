// 通信できるときは常に最新、圏外なら最後に見た内容を出す
const C = 'touban-v6', F = ['./', 'index.html', 'data.json', 'qrcode.js', 'manifest.webmanifest', 'icon-192.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(C).then(c => c.addAll(F)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== C).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith((async () => {
    const c = await caches.open(C), a = new AbortController(), t = setTimeout(() => a.abort(), 5000);
    try {
      const r = await fetch(e.request.url, { cache: 'no-cache', signal: a.signal });
      if (r.ok) await c.put(e.request.url, r.clone());
      return r;
    } catch (_) { 
      const m = await c.match(e.request.url);
      if (m && e.request.url.endsWith('data.json')) return new Response(await m.text(), { headers: { 'content-type': 'application/json', 'x-touban-saved': '1' } });
      return m || (await c.match('./')) || Response.error();
    }
    finally { clearTimeout(t); }
  })());
});
