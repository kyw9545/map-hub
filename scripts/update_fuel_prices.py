#!/usr/bin/env python3
"""오피넷 유가로 fuel.html 의 주유소 가격·기준일자를 갱신하는 단독 실행 스크립트.

하는 일
  1) 오피넷 유가내려받기(opinet.co.kr/user/opdown)에서 오늘자
     '현재_판매가격(주유소).csv' 와 '현재_판매가격(충전소).csv'(LPG)를 받습니다.
     (NetFunnel 대기열은 headless Chromium 이 통과합니다 → playwright 필요)
  2) fuel.html 안의 window.__D__ 데이터에서 주유소별 gasoline/diesel/premium/lpg 만
     오늘 값으로 바꿉니다. 좌표·상호·주소·가맹(울산페이·동백전)·내장 장소·개인 설정은
     건드리지 않습니다.
  3) 화면에 보이는 기준일자 3곳(헤더 배지 · 푸터 자료 줄 · meta.date/price_src)을 오늘 날짜로
     바꿉니다.
  4) 바꾼 뒤 다시 읽어 JSON·주유소 수·가맹 수가 그대로인지 확인하고, 문제가 있으면
     원본을 건드리지 않고 실패합니다(임시 파일에 쓴 뒤 교체).

쓰는 법
  python3 scripts/update_fuel_prices.py                    # 오늘 날짜, ./fuel.html
  python3 scripts/update_fuel_prices.py --date 2026-12-09
  python3 scripts/update_fuel_prices.py --csv price.csv --charge charge.csv   # 이미 받아 둔 파일
  python3 scripts/update_fuel_prices.py --dry-run           # 파일은 그대로, 결과만 출력

종료 코드: 0 갱신됨/바뀐 값 없음 · 2 입력 문제 · 3 내려받기 실패 · 4 안전 검사 실패
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import pathlib
import re
import sys
import tempfile

OPINET_PAGE = 'https://www.opinet.co.kr/user/opdown/opDownload.do'
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/131.0.0.0 Safari/537.36')
FUELS = ('gasoline', 'diesel', 'premium', 'lpg')
CSV_COL = {'gasoline': '휘발유', 'diesel': '경유', 'premium': '고급휘발유', 'lpg': 'LPG'}
KST = dt.timezone(dt.timedelta(hours=9))


# ---------------------------------------------------------------- 입력
def today_kst() -> str:
    return dt.datetime.now(KST).strftime('%Y-%m-%d')


def download_csv(dest_dir: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    """오피넷에서 오늘자 CSV 두 개를 받아 (주유소, 충전소) 경로를 돌려줍니다."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:                                    # pragma: no cover
        sys.exit('playwright 가 없습니다.  pip install playwright && playwright install chromium')

    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []

    def grab(page, kind: str, name: str) -> pathlib.Path:
        # 내려받기 폼은 AJAX 로 들어옵니다. 폼을 직접 띄우고 NetFunnel 키를 받아 전송합니다.
        html = page.evaluate(
            """async () => {
                 const r = await fetch('/user/main/main_move_price.do', {
                   method:'POST',
                   headers:{'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8'},
                   body:'tarUrl=/user/opdown/oil_price_download',
                   credentials:'same-origin'});
                 return await r.text();
               }""")
        if 'priceInfoVO' not in html:
            raise RuntimeError('내려받기 폼을 받지 못했습니다 (%d bytes)' % len(html))
        page.evaluate(
            """(html) => {
                 const d = document.createElement('div');
                 d.style.display = 'none';
                 d.innerHTML = html;
                 document.body.appendChild(d);
                 const f = document.getElementById('priceInfoVO');
                 f.querySelector('#PAGE_DIV').value = 'PAGE_DIV_5';   /* 현재 판매가격 CSV */
                 f.querySelector('#API_GBN').value = 'A';
                 return true;
               }""", html)
        with page.expect_download(timeout=180_000) as dl:
            page.evaluate(
                """(kind) => new Promise((ok, bad) => {
                     const f = document.getElementById('priceInfoVO');
                     f.querySelector('#LPG_CD').value = kind;
                     f.setAttribute('action', '/user/main/main_download_excel.do');
                     f.setAttribute('method', 'post');
                     f.setAttribute('target', '_self');
                     const go = (ret) => { try { f.netfunnel_key.value = ret.data.key; f.submit(); ok(true); }
                                           catch (e) { bad(String(e)); } };
                     NetFunnel_Action({action_id:'B7'}, {
                       success: (ev, ret) => go(ret),
                       bypass:  (ev, ret) => go(ret),
                       error:   () => bad('netfunnel error')
                     });
                   })""", kind)
        path = dest_dir / name
        dl.value.save_as(str(path))
        return path

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = browser.new_context(user_agent=UA, accept_downloads=True, locale='ko-KR')
        page = ctx.new_page()
        page.on('dialog', lambda d: d.accept())
        try:
            page.goto(OPINET_PAGE, wait_until='domcontentloaded', timeout=60_000)
            page.wait_for_timeout(2500)
            out.append(grab(page, 'A', 'price_today.csv'))
            out.append(grab(page, 'B', 'charge_today.csv'))
        finally:
            browser.close()
    return out[0], out[1]


def read_csv(path: pathlib.Path) -> list[dict]:
    raw = path.read_bytes()
    for enc in ('euc-kr', 'cp949', 'utf-8-sig'):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        sys.exit('CSV 인코딩을 알 수 없습니다: %s' % path)
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or '고유번호' not in rows[0]:
        sys.exit('오피넷 CSV 형식이 아닙니다: %s' % path)
    return rows


def num(v) -> int | None:
    v = (v or '').strip()
    if not v:
        return None
    try:
        n = int(float(v))
    except ValueError:
        return None
    return n if n > 0 else None


# ---------------------------------------------------------------- 갱신
def apply_prices(stations: list[dict], price_rows: list[dict], charge_rows: list[dict]):
    """stations 를 제자리에서 고치고 (변동목록, 미매칭, 매칭방식) 을 돌려줍니다."""
    by_id_p = {r['고유번호']: r for r in price_rows if r.get('고유번호')}
    by_id_c = {r['고유번호']: r for r in charge_rows if r.get('고유번호')}
    by_key_p, by_key_c = {}, {}
    for r in price_rows:
        by_key_p.setdefault((r.get('상호', ''), r.get('주소', '')), r)
    for r in charge_rows:
        by_key_c.setdefault((r.get('상호', ''), r.get('주소', '')), r)

    changed, unmatched, how = [], [], {'id': 0, 'name+addr': 0}
    for s in stations:
        sid = s.get('id') or ''
        pr = by_id_p.get(sid)
        ch = by_id_c.get(sid)
        method = 'id' if (pr or ch) else None
        if not pr and not ch:
            pr = by_key_p.get((s.get('name', ''), s.get('addr', '')))
            ch = by_key_c.get((s.get('name', ''), s.get('addr', '')))
            method = 'name+addr' if (pr or ch) else None
        if not pr and not ch:
            unmatched.append({'id': sid, 'name': s.get('name'), 'addr': s.get('addr')})
            continue
        how[method] += 1

        new = {}
        if pr:
            for f in ('gasoline', 'diesel', 'premium'):
                new[f] = num(pr.get(CSV_COL[f]))
            if ch:
                new['lpg'] = num(ch.get(CSV_COL['lpg']))
        else:                                   # 충전소(LPG)만 있는 곳
            new['lpg'] = num(ch.get(CSV_COL['lpg']))

        before = {f: s.get(f) for f in FUELS}
        for f, v in new.items():
            cur = s.get(f)
            if cur is None and v is None:
                continue
            # 값이 없던 유종을 새로 붙이지 않습니다(목록 구성 유지). LPG·충전소만 예외.
            if cur is None and f != 'lpg' and s.get('kind') != '충전소':
                continue
            s[f] = v
        after = {f: s.get(f) for f in FUELS}
        if before != after:
            diff = {f: (before[f], after[f]) for f in FUELS if before[f] != after[f]}
            changed.append({'id': sid, 'name': s.get('name'), 'region': s.get('region'),
                            'diff': diff})
    return changed, unmatched, how


def update_html(html: str, date: str, data: dict) -> str:
    m = re.search(r'<script>window\.__D__=(.*?);</script>', html, re.S)
    if not m:
        sys.exit('fuel.html 안에서 window.__D__ 데이터를 찾지 못했습니다')
    data['meta']['date'] = date
    data['meta']['price_src'] = '오피넷(opinet.co.kr) 주유소·충전소 현재 판매가격 CSV %s' % date
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    new_html = html[:m.start(1)] + payload + html[m.end(1):]

    subs = [
        (r'(<span class="datebadge"><i></i>오피넷 )\d{4}-\d{2}-\d{2}( 유가</span>)',
         r'\g<1>%s\g<2>' % date),
        (r'(유가: 오피넷 주유소 판매가격 CSV\()\d{4}-\d{2}-\d{2}( 기준\))',
         r'\g<1>%s\g<2>' % date),
    ]
    for pat, rep in subs:
        new_html, n = re.subn(pat, rep, new_html)
        if n != 1:
            sys.exit('기준일자 표시를 찾지 못했습니다(패턴 %d건): %s' % (n, pat))
    return new_html


def verify(old_st: list[dict], old_pay: int, old_places: int, new_html: str):
    m = re.search(r'<script>window\.__D__=(.*?);</script>', new_html, re.S)
    data = json.loads(m.group(1))
    st = data['stations']
    problems = []
    if len(st) != len(old_st):
        problems.append('주유소 수 %d → %d' % (len(old_st), len(st)))
    for a, b in zip(old_st, st):
        for k in ('id', 'name', 'addr', 'lat', 'lng', 'pay', 'pay_grade', 'region'):
            if a.get(k) != b.get(k):
                problems.append('%s 의 %s 가 바뀜' % (a.get('name'), k))
                break
        else:
            continue
        break
    new_pay = sum(1 for s in st if s.get('pay'))
    if old_pay != new_pay:
        problems.append('가맹 수 %d → %d' % (old_pay, new_pay))
    # 2026-12-09: 영업시간·24시·세차·경정비 필드가 갱신 과정에서 지워지지 않는지 확인합니다.
    fac_lost = []
    for a, b in zip(old_st, st):
        ka = (a.get('hours'), a.get('is24h'), a.get('wash'), a.get('repair'))
        kb = (b.get('hours'), b.get('is24h'), b.get('wash'), b.get('repair'))
        if ka != kb and any(v not in (None, '', False) for v in ka):
            fac_lost.append(a.get('name'))
    if fac_lost:
        problems.append('영업시간·시설 필드가 바뀜 %d곳 (예: %s)' % (len(fac_lost), fac_lost[0]))
    if len(data.get('places') or []) != old_places:
        problems.append('내장 장소 수가 바뀜')
    if problems:
        sys.exit('안전 검사 실패 — 파일을 저장하지 않았습니다: ' + '; '.join(problems))
    return data


def write_atomic(path: pathlib.Path, text: str):
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix='.fuel-', suffix='.html')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description='오피넷 유가로 fuel.html 갱신')
    ap.add_argument('--html', default=str(pathlib.Path(__file__).resolve().parent.parent / 'fuel.html'))
    ap.add_argument('--date', default=today_kst())
    ap.add_argument('--csv', help='이미 받아 둔 현재 판매가격(주유소) CSV')
    ap.add_argument('--charge', help='이미 받아 둔 현재 판매가격(충전소) CSV')
    ap.add_argument('--outdir', default=None, help='내려받은 CSV 를 둘 폴더 (기본: html 옆 .cache)')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--report')
    args = ap.parse_args()

    if bool(args.csv) != bool(args.charge):
        sys.exit('--csv 와 --charge 는 함께 주세요 (LPG 값도 같이 갱신해야 합니다)')

    html_path = pathlib.Path(args.html)
    if not html_path.exists():
        return 2
    html = html_path.read_text(encoding='utf-8')
    m = re.search(r'<script>window\.__D__=(.*?);</script>', html, re.S)
    if not m:
        sys.exit('fuel.html 안에서 window.__D__ 데이터를 찾지 못했습니다')
    old_data = json.loads(m.group(1))
    stations = old_data['stations']
    old_st = [dict(s) for s in stations]
    old_pay = sum(1 for s in stations if s.get('pay'))
    old_places = len(old_data.get('places') or [])

    if args.csv:
        price_path, charge_path = pathlib.Path(args.csv), pathlib.Path(args.charge)
        src = 'local'
    else:
        outdir = pathlib.Path(args.outdir) if args.outdir else html_path.parent / '.cache'
        try:
            price_path, charge_path = download_csv(outdir)
            src = 'opinet'
        except SystemExit:
            raise
        except Exception as e:                              # pragma: no cover
            print('내려받기 실패: %s' % e, file=sys.stderr)
            return 3

    price_rows = read_csv(price_path)
    charge_rows = read_csv(charge_path)

    changed, unmatched, how = apply_prices(stations, price_rows, charge_rows)
    matched = len(stations) - len(unmatched)
    if matched < len(stations) * 0.95:
        print('매칭이 너무 적습니다: %d/%d' % (matched, len(stations)), file=sys.stderr)
        return 2

    new_html = update_html(html, args.date, old_data)
    new_data = verify(old_st, old_pay, old_places, new_html)
    if not args.dry_run:
        write_atomic(html_path, new_html)

    by_region = {}
    for c in changed:
        by_region[c['region']] = by_region.get(c['region'], 0) + 1
    report = {
        'date': args.date,
        'source': src,
        'html': str(html_path),
        'dry_run': args.dry_run,
        'stations': len(stations),
        'matched': matched,
        'matched_by': how,
        'unmatched': unmatched,
        'changed_stations': len(changed),
        'changed_by_region': by_region,
        'sample': changed[:12],
        'price_rows': len(price_rows),
        'charge_rows': len(charge_rows),
        'new_meta_date': new_data['meta']['date'],
    }
    text = json.dumps(report, ensure_ascii=False, indent=1)
    print(text)
    if args.report:
        pathlib.Path(args.report).write_text(text + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
