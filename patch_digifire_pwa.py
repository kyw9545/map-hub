#!/usr/bin/env python3
"""digifire.html 에 PWA(오프라인 앱) 요소를 넣는다 — 2026-12-17
원본 downloads/디지파이어_파이어ver_3D_2026-12-17.html 을 건드리지 않고
저장소용 digifire.html 을 새로 만든 뒤 필요한 부분만 치환한다."""
import pathlib, shutil, sys

SRC = pathlib.Path('/workspace/downloads/디지파이어_파이어ver_3D_2026-12-17.html')
DST = pathlib.Path(__file__).parent / 'digifire.html'

s = SRC.read_text(encoding='utf-8')
before = len(s)

HEAD_OLD = '<meta name="theme-color" content="#12060a">'
HEAD_NEW = ('<meta name="theme-color" content="#ff5a00">\n'
            '<meta name="apple-mobile-web-app-title" content="디지파이어">\n'
            '<link rel="manifest" href="manifest-digifire.json">\n'
            '<link rel="apple-touch-icon" href="digifire-icon-192.png">\n'
            '<link rel="icon" type="image/png" sizes="192x192" href="digifire-icon-192.png">')
assert s.count(HEAD_OLD) == 1, ('theme-color', s.count(HEAD_OLD))
s = s.replace(HEAD_OLD, HEAD_NEW)

BTN_OLD = '<button class="btn ghost" id="btnContinue">이어하기</button>'
BTN_NEW = (BTN_OLD + '\n'
           '        <button class="btn ghost small" id="btnInstallApp">📲 오프라인 앱 설치</button>')
assert s.count(BTN_OLD) == 1, ('btnContinue', s.count(BTN_OLD))
s = s.replace(BTN_OLD, BTN_NEW)

PWA_JS = r"""
<script>
/* ===== 오프라인 앱(PWA) 설치 — 2026-12-17 ===== */
(function(){
  var btn = document.getElementById('btnInstallApp');
  var deferred = null;
  var standalone = false;
  try {
    standalone = (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) ||
                 window.navigator.standalone === true;
  } catch (e) {}

  function hideBtn(){ if (btn) btn.classList.add('hidden'); }

  /* 이미 앱으로 열려 있으면 설치 버튼은 숨긴다 */
  if (standalone) hideBtn();
  try {
    var mq = window.matchMedia && window.matchMedia('(display-mode: standalone)');
    if (mq) {
      var onMode = function (ev) { if (ev.matches) hideBtn(); };
      if (mq.addEventListener) mq.addEventListener('change', onMode);
      else if (mq.addListener) mq.addListener(onMode);
    }
  } catch (e) {}

  /* 서비스 워커 등록 — 한 번 열어 두면 오프라인에서도 그대로 실행 */
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function(){
      navigator.serviceWorker.register('./sw-digifire.js', { scope: './digifire.html' })
        .catch(function(){ /* file:// 로 열었거나 http 환경이면 등록 불가 — 게임은 그대로 동작 */ });
    });
  }

  window.addEventListener('beforeinstallprompt', function(e){
    e.preventDefault();
    deferred = e;
    if (btn) btn.classList.remove('hidden');
  });

  window.addEventListener('appinstalled', function(){
    deferred = null;
    hideBtn();
    toast('앱이 설치됐어요!\n홈 화면의 디지파이어 아이콘으로 바로 열 수 있습니다.');
  });

  function toast(msg){
    var old = document.getElementById('pwaToast');
    if (old && old.parentNode) old.parentNode.removeChild(old);
    var t = document.createElement('div');
    t.id = 'pwaToast';
    t.textContent = msg;
    t.style.cssText = [
      'position:fixed','left:16px','right:16px','bottom:calc(18px + env(safe-area-inset-bottom))',
      'z-index:99999','margin:0 auto','max-width:430px','padding:14px 16px','border-radius:16px',
      'background:rgba(28,9,7,.96)','border:1px solid rgba(255,140,60,.45)',
      'color:#ffd9b8','font-size:13px','line-height:1.6','font-weight:700','white-space:pre-line',
      'letter-spacing:.2px','box-shadow:0 14px 34px rgba(0,0,0,.6)',
      'opacity:0','transform:translateY(10px)','transition:opacity .22s ease,transform .22s ease',
      'pointer-events:none'
    ].join(';');
    document.body.appendChild(t);
    requestAnimationFrame(function(){ t.style.opacity = '1'; t.style.transform = 'translateY(0)'; });
    var life = msg.length > 60 ? 6200 : 3600;
    setTimeout(function(){
      t.style.opacity = '0'; t.style.transform = 'translateY(10px)';
      setTimeout(function(){ if (t.parentNode) t.parentNode.removeChild(t); }, 260);
    }, life);
  }

  if (btn) {
    btn.addEventListener('click', function(){
      if (deferred) {
        var ev = deferred;
        deferred = null;
        try { ev.prompt(); } catch (e) {}
        if (ev.userChoice && ev.userChoice.then) {
          ev.userChoice.then(function(r){
            if (r && r.outcome === 'accepted') { hideBtn(); }
            else { toast('설치를 취소했어요. 나중에 이 버튼을 다시 누르면 됩니다.'); }
          }).catch(function(){});
        }
        return;
      }
      var ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
      toast(ios
        ? '아이폰·아이패드에서는 사파리 아래쪽 공유(⬆) 버튼 →\n"홈 화면에 추가"를 눌러주세요!'
        : '브라우저 메뉴에서 설치할 수 있어요.\n메뉴(≡ 또는 ⋮) → "현재 페이지 추가" → "홈 화면" 또는 "앱 설치"를 눌러주세요!');
    });
  }
})();
</script>
"""

TAIL_OLD = '</body>\n</html>'
assert s.rstrip().endswith('</body>\n</html>'), 'tail'
assert s.count(TAIL_OLD) == 1, ('tailcount', s.count(TAIL_OLD))
s = s.replace(TAIL_OLD, PWA_JS + '</body>\n</html>')

DST.write_text(s, encoding='utf-8')
print('written', DST, DST.stat().st_size, 'bytes (+%d)' % (len(s) - before))
