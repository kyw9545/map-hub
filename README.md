# map-hub

정적 페이지 두 개와, 그것을 여는 시작 화면.

- `index.html` — 시작 화면(두 카드)
- `fuel.html` — 울산·부산 주유 지도
- `honeymoon.html` — 암호로 잠근 여행 마스터북. 내용은 AES-256-GCM으로 암호화되어 있고 복호화는 브라우저에서만 일어납니다. 저장소에는 평문이 없습니다.

## 게시

GitHub Pages, `gh-pages` 브랜치 루트 → https://kyw9545.github.io/map-hub/

내용을 바꿀 때는 `main`을 고친 뒤 두 브랜치에 함께 올립니다.

    ./deploy.sh
