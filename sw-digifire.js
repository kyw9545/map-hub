/* 디지파이어 3D(digifire.html) 오프라인 앱 서비스 워커 — 2026-12-27 (v14: z1 보유 후 미등록 야생만·트레이너전 z1 자동영입 차단·교체 후 이전 기술 실행 수정·트레이너 다음 몬스터 교체 확인 창·스피드 선공·충돌/터널링 수정 · v13: 미등록 야생 전역 fallback·절벽 경계/길 시각화·시선 추종·20초 오프닝 단독 · v14: 몸이향하는 방향=화면앞 빠른 카메라 추종·STAGE 2 회복의 샘 반경 수정·체육관 뒤에서 A→정문 자동 이동 후 입장·카메라 세로 저역통과+벽 오클루전·산/화산 차단)
   digifire.html 은 이미지·사운드가 모두 안에 박혀 있는 단일 파일이라,
   이 파일 하나만 캐시에 들어 있으면 비행기 모드에서도 100% 열립니다.
   스코프는 digifire.html 로 좁혀서 fuel.html / honeymoon.html / hub.html
   요청은 절대 건드리지 않습니다. */
var CACHE = 'digifire-v15';
var CORE = [
  './digifire.html',
  './manifest-digifire.json',
  './digifire-icon-192.png',
  './digifire-icon-512.png',
  './digifire-icon-maskable-512.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      // 하나가 실패해도 나머지는 그대로 캐싱 (addAll 은 하나만 실패해도 전부 취소됨)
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
        if (key.indexOf('digifire-') === 0 && key !== CACHE) return caches.delete(key);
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
    '<!doctype html><meta charset="utf-8"><title>디지파이어</title>' +
    '<body style="margin:0;background:#140603;color:#ffb27a;font-family:system-ui,sans-serif;' +
    'display:flex;align-items:center;justify-content:center;height:100vh;text-align:center;padding:24px">' +
    '<div><div style="font-size:34px">🔥</div>' +
    '<p style="font-size:15px;line-height:1.6">게임 파일이 아직 저장되지 않았어요.<br>' +
    '인터넷에 연결된 상태에서 한 번만 열어 주세요.</p></div></body>',
    { status: 200, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
  );
}

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;

  var url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    event.respondWith(networkFirst(req));
    return;
  }
  event.respondWith(cacheFirst(req));
});

/* 화면(내비게이션): 새 버전이 있으면 받아오고, 없거나 느리거나 오프라인이면 캐시 */
function networkFirst(req) {
  return caches.open(CACHE).then(function (cache) {
    var fresh = fetch(req).then(function (res) {
      if (res && res.ok) cache.put(req, res.clone()).catch(function () {});
      return res;
    }).catch(function () { return null; });

    return Promise.race([fresh, timeout(6000)]).then(function (res) {
      if (res) return res;
      return cache.match(req, { ignoreSearch: true }).then(function (hit) {
        if (hit) return hit;
        return cache.match('./digifire.html').then(function (hit2) {
          if (hit2) return hit2;
          return fresh.then(function (late) { return late || offlinePage(); });
        });
      });
    });
  });
}

/* 아이콘·manifest 등: 캐시 우선 + 뒤에서 조용히 갱신 */
function cacheFirst(req) {
  return caches.open(CACHE).then(function (cache) {
    return cache.match(req, { ignoreSearch: true }).then(function (hit) {
      var net = fetch(req).then(function (res) {
        if (res && res.ok) cache.put(req, res.clone()).catch(function () {});
        return res;
      }).catch(function () { return null; });
      return hit || net.then(function (res) { return res || offlinePage(); });
    });
  });
}
