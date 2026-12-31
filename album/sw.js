/* 다음 장 앨범(album/)을 홈 화면 앱처럼 설치·열기 위한 최소 서비스 워커 — 2026-12-31
   · install: index.html·manifest·아이콘만 캐시 (mp3·트랙 아트는 캐시하지 않음)
   · fetch: MP3와 Range 요청은 가로채지 않고 그대로 네트워크로 통과 → 오디오 시크 유지
            화면(navigate)은 네트워크 우선(오프라인이면 캐시), 아이콘·manifest는 캐시 우선
   · 다른 페이지(/)와 외부(폰트) 요청은 절대 건드리지 않음 */
var CACHE = 'album-next-song-v1';
var CORE = [
  './',
  './index.html',
  './manifest.webmanifest',
  './art/icon-192.png',
  './art/icon-512.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return Promise.all(CORE.map(function (url) {
        return cache.add(new Request(url, { cache: 'reload' })).catch(function () { return null; });
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (key) {
        if (key.indexOf('album-') === 0 && key !== CACHE) return caches.delete(key);
        return null;
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

function timeout(ms) {
  return new Promise(function (resolve) { setTimeout(function () { resolve(null); }, ms); });
}

function offlinePage() {
  return new Response(
    '<!doctype html><meta charset="utf-8"><title>다음 장</title>' +
    '<body style="margin:0;background:#FAF6F0;color:#33291f;font-family:system-ui,sans-serif;' +
    'display:flex;align-items:center;justify-content:center;height:100vh;text-align:center;padding:24px">' +
    '<div><p style="font-size:15px;line-height:1.6">앨범을 아직 저장하지 못했어요.<br>인터넷에 연결된 상태에서 한 번만 열어 주세요.</p></div></body>',
    { status: 200, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
  );
}

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;

  var url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  /* 오디오(MP3)·Range 요청은 손대지 않는다 — 브라우저 기본 네트워크 처리(206 Partial Content) */
  if (req.headers.has('range') || /\.mp3$/i.test(url.pathname)) return;

  if (req.mode === 'navigate') {
    event.respondWith(networkFirst(req));
    return;
  }
  if (/(icon-192\.png|icon-512\.png|manifest\.webmanifest)$/i.test(url.pathname)) {
    event.respondWith(cacheFirst(req));
  }
  /* 그 밖의 요청(트랙 아트 등)은 가로채지 않고 그대로 통과 */
});

/* 화면: 새 버전이 있으면 받아오고, 없거나 느리거나 오프라인이면 캐시 */
function networkFirst(req) {
  return caches.open(CACHE).then(function (cache) {
    var fresh = fetch(req).then(function (res) {
      if (res && res.ok) cache.put(req, res.clone()).catch(function () {});
      return res;
    }).catch(function () { return null; });

    return Promise.race([fresh, timeout(5000)]).then(function (res) {
      if (res) return res;
      return cache.match(req, { ignoreSearch: true }).then(function (hit) {
        if (hit) return hit;
        return cache.match('./index.html');
      }).then(function (hit) {
        if (hit) return hit;
        return fresh.then(function (late) { return late || offlinePage(); });
      });
    });
  });
}

/* 아이콘·manifest: 캐시 우선 + 없으면 네트워크 */
function cacheFirst(req) {
  return caches.open(CACHE).then(function (cache) {
    return cache.match(req, { ignoreSearch: true }).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        if (res && res.ok) cache.put(req, res.clone()).catch(function () {});
        return res;
      });
    });
  });
}
