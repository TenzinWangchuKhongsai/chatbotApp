/* Keeps the page on the device, so that saved answers, topics and the daily verse open without internet.
   Questions and answers never pass through here: they need the server anyway. */

const CACHE = 'padho-1';
const MOST = 300;  // Files of older versions go when there are more

const PAGE = '/';
const isServer = path => path.startsWith('/api/') || path.startsWith('/auth/');
/** These files never change under the same name: the build puts a hash into it. */
const isFixed = path => path.startsWith('/assets/fonts/') || /-[A-Z0-9]{8}\.(js|css)$/.test(path);

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.add(PAGE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) if (name.startsWith('padho-') && name !== CACHE) await caches.delete(name);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const { request } = event;
  const { origin, pathname } = new URL(request.url);
  if (request.method !== 'GET' || origin !== location.origin || isServer(pathname)) return;

  // All pages are the same file. Without internet, or after four seconds, the one from last time will do.
  if (request.mode === 'navigate') event.respondWith(fromNetwork(event, PAGE));
  else if (isFixed(pathname)) event.respondWith(fromCache(event));
  else event.respondWith(fromNetwork(event, request));
});

/** The page tells which files it had loaded before this worker was there. */
self.addEventListener('message', event => {
  if (!Array.isArray(event.data)) return;
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    for (const url of new Set(event.data)) {
      const { origin, pathname } = new URL(url);
      if (origin !== location.origin || isServer(pathname) || pathname === '/sw.js' || await cache.match(url)) continue;
      await cache.add(url).catch(() => {});
    }
    const keys = await cache.keys();
    for (const old of keys.slice(0, Math.max(0, keys.length - MOST))) {
      if (new URL(old.url).pathname !== PAGE) await cache.delete(old);
    }
  })());
});

async function keep(key, response) {
  // A file that is gone can come back as the page itself
  const isPage = response.headers.get('content-type')?.includes('text/html');
  if (response.ok && (key === PAGE || !isPage)) await (await caches.open(CACHE)).put(key, response);
}

async function fromCache(event) {
  const kept = await caches.match(event.request);
  if (kept) return kept;
  const response = await fetch(event.request);
  event.waitUntil(keep(event.request, response.clone()));
  return response;
}

async function fromNetwork(event, key) {
  const network = fetch(event.request);
  event.waitUntil(network.then(response => keep(key, response.clone())).catch(() => {}));
  const kept = await caches.match(key);
  if (!kept) return network.then(response => response.clone());
  const late = new Promise(done => setTimeout(() => done(kept), 4000));
  return Promise.race([network.then(response => response.clone()).catch(() => kept), late]);
}
