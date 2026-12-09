/* 주유 지도(fuel.html)를 홈 화면 앱처럼 열기 위한 최소 서비스 워커 — 2026-12-09
   캐시는 하지 않습니다. 안드로이드 크롬이 '설치'로 인정하려면 fetch 핸들러가 있는
   서비스 워커가 필요해서 두는 것이고, 다른 페이지(honeymoon.html 등)의 요청은
   그대로 네트워크로 보냅니다. */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => { /* 통과 — 브라우저 기본 동작(네트워크) */ });
