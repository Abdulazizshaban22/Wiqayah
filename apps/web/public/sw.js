const WIQAYAH_OFFLINE_STYLE = 'wiqayah-offline-style-v1';
const TILE_CACHE = 'wiqayah-tiles-v1';
const CORE_CACHE = 'wiqayah-core-v1';

self.addEventListener('install', (event) => {
  event.waitUntil((async()=>{
    const c = await caches.open(WIQAYAH_OFFLINE_STYLE);
    await Promise.all([
      '/offline/styles/wiqayah_offline_style.json',
      '/offline/sprites/sprite.json',
      '/offline/sprites/sprite.png'
    ].map(u=>c.add(u).catch(()=>null)));
  })());
  event.waitUntil((async () => {
    const cache = await caches.open(CORE_CACHE);
    await cache.addAll(['/','/field','/map']);
    self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.map(k => {
      if (![TILE_CACHE, CORE_CACHE].includes(k)) return caches.delete(k);
    }));
    self.clients.claim();
  })());
});

// Cache-first for tiles (MBTiles served by API)
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (url.pathname.includes('/api/tiles/')) {
    event.respondWith((async () => {
      const cache = await caches.open(TILE_CACHE);
      const cached = await cache.match(event.request);
      if (cached) return cached;
      try{
        const res = await fetch(event.request);
        if (res && res.status === 200) cache.put(event.request, res.clone());
        return res;
      }catch(e){
        return cached || new Response('', { status: 504 });
      }
    })());
  }
});


// --- Vector Packs (PMTiles) offline slicing for Range requests ---
const VP_CACHE = 'wiqayah-vectorpacks-v2';

async function sliceRangeFromCached(url, rangeHeader){
  const cache = await caches.open(VP_CACHE);
  const full = await cache.match(url);
  if(!full) return null;
  const buf = await full.arrayBuffer();
  const size = buf.byteLength;
  const m = /bytes=(\d+)-(\d+)?/.exec(rangeHeader || '');
  if(!m) return null;
  const start = Math.max(0, Math.min(parseInt(m[1],10), size-1));
  const end = Math.max(start, Math.min(parseInt(m[2]||String(size-1),10), size-1));
  const slice = buf.slice(start, end+1);
  return new Response(slice, {
    status: 206,
    headers: {
      'Content-Type':'application/octet-stream',
      'Accept-Ranges':'bytes',
      'Content-Range': `bytes ${start}-${end}/${size}`,
      'Content-Length': String(end-start+1)
    }
  });
}

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);

  if (url.pathname.includes('/api/vectorpacks/') && !url.pathname.includes('/api/vectorpacks/full/')) {
    event.respondWith((async () => {
      const range = event.request.headers.get('range');
      if(range){
        const fullUrl = url.origin + url.pathname.replace('/api/vectorpacks/','/api/vectorpacks/full/');
        const sliced = await sliceRangeFromCached(fullUrl, range);
        if(sliced) return sliced;
      }
      try{
        return await fetch(event.request);
      }catch(e){
        return new Response('', { status: 504 });
      }
    })());
    return;
  }
});
