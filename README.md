# map-hub

정적 페이지 두 개와, 그것을 여는 시작 화면.

- `index.html` — 시작 화면(두 카드)
- `fuel.html` — 울산·부산 주유 지도 (Leaflet + OpenStreetMap 실제 지도, 타일을 못 받으면 손그림 약도로 자동 전환). 세차장·경정비·편의점·24시간·일부 영업시간은 2026-12-09 오피넷 주유소·충전소 지역검색 부가정보에서 받아 넣었습니다.
- `honeymoon.html` — 암호로 잠근 여행 마스터북. 내용은 AES-256-GCM으로 암호화되어 있고 복호화는 브라우저에서만 일어납니다. 저장소에는 평문이 없습니다.
- `manifest-fuel.json` · `icons/fuel-*.png` · `sw-fuel.js` — '파인앤유'를 홈 화면에 설치했을 때 주소창 없는 앱 화면으로 열리게 하는 설정(PWA).
- `scripts/update_fuel_prices.py` — 오피넷 오늘자 유가를 받아 `fuel.html` 의 가격과 기준일자만 바꾸는 스크립트.
- `workflows-draft/update-fuel.yml` — 하루 2회(06:30·17:30 KST) 자동 갱신 워크플로 초안. GitHub 웹에서 `.github/workflows/update-fuel.yml` 로 넣습니다.

## 게시

GitHub Pages, `gh-pages` 브랜치 루트 → https://kyw9545.github.io/map-hub/

내용을 바꿀 때는 `main`을 고친 뒤 두 브랜치에 함께 올립니다.

    ./deploy.sh

## 유가 자동 갱신

    python3 scripts/update_fuel_prices.py --html fuel.html

`playwright`(Chromium)가 필요합니다 — 오피넷 유가내려받기의 대기열(NetFunnel)을 통과해야 하기 때문입니다.
이미 받아 둔 CSV 가 있으면 `--csv price.csv --charge charge.csv` 로 브라우저 없이도 돌릴 수 있습니다.
좌표·가맹(울산페이·동백전)·내장 장소·개인 설정은 건드리지 않고, 저장 전에 주유소 수·가맹 수가 그대로인지 확인합니다.
