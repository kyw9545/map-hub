#!/usr/bin/env python3
"""Local end-to-end verification of the lock screen with a real Chromium (file:// is a secure context)."""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

BASE = pathlib.Path("/workspace/work/gh-pages-deploy")
SHOTS = pathlib.Path("/workspace/work/gh-pages-deploy/verify")
SHOTS.mkdir(exist_ok=True)
VP = {"width": 390, "height": 844}

report = {}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport=VP, device_scale_factor=2,
                        user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36",
                        locale="ko-KR")
    page = ctx.new_page()
    console, errors = [], []
    page.on("console", lambda m: console.append((m.type, m.text[:200])))
    page.on("pageerror", lambda e: errors.append(str(e)[:300]))

    # ---------- index ----------
    page.goto((BASE / "index.html").as_uri(), wait_until="load")
    report["index_title"] = page.title()
    report["index_links"] = page.eval_on_selector_all("a.card", "els => els.map(e => [e.querySelector('h2').textContent, e.getAttribute('href')])")
    page.screenshot(path=str(SHOTS / "1_index.png"), full_page=True)
    report["index_secure"] = page.evaluate("window.isSecureContext")

    # ---------- honeymoon: before unlock ----------
    page.goto((BASE / "honeymoon.html").as_uri(), wait_until="load")
    report["lock_title"] = page.title()
    body = page.inner_text("body")
    report["lock_body_text"] = body.strip()
    leaks = [w for w in ["피렌체", "로마", "프라하", "소렌토", "베네치아", "항공", "호텔", "예약", "원"] if w in page.content().replace("\n", "") and w in body]
    report["lock_visible_leaks"] = leaks
    # source-level leak check: does the raw HTML contain masterbook text?
    src = (BASE / "honeymoon.html").read_text(encoding="utf-8")
    report["source_leak_hits"] = {w: src.count(w) for w in ["피렌체", "로마", "프라하", "소렌토", "베네치아", "허니문", "킴부부", "masterbook"]}
    report["lock_crypto"] = page.evaluate("({secure: window.isSecureContext, subtle: !!(window.crypto && window.crypto.subtle), ds: typeof DecompressionStream})")
    page.screenshot(path=str(SHOTS / "2_lock.png"), full_page=True)

    # ---------- wrong password ----------
    page.fill("#pw", "99999")
    page.click("#go")
    page.wait_for_timeout(2500)
    report["wrong_pw_msg"] = page.inner_text("#msg")
    report["wrong_pw_still_lock"] = page.is_visible("#pw")
    page.screenshot(path=str(SHOTS / "3_wrong.png"), full_page=True)

    # ---------- correct password ----------
    console.clear(); errors.clear()
    page.fill("#pw", "27227")
    page.click("#go")
    try:
        page.wait_for_function("document.querySelector('h1') === null || document.title.indexOf('킴부부') >= 0",
                               timeout=25000)
    except Exception as e:
        pass
    page.wait_for_timeout(2500)
    report["after_title"] = page.title()
    report["after_h1"] = page.evaluate("document.querySelector('h1') ? document.querySelector('h1').innerText.slice(0,60) : null")
    report["after_url"] = page.url
    report["after_body_len"] = page.evaluate("document.body.innerText.length")
    report["after_body_head"] = page.evaluate("document.body.innerText.slice(0,300)")
    report["console_after"] = console[-25:]
    report["errors_after"] = errors
    report["body_elements"] = page.evaluate("document.querySelectorAll('*').length")
    page.screenshot(path=str(SHOTS / "4_unlocked.png"))
    page.wait_for_timeout(1200)
    page.screenshot(path=str(SHOTS / "5_unlocked_b.png"))

    # ---------- fuel map ----------
    page.goto((BASE / "fuel.html").as_uri(), wait_until="load")
    page.wait_for_timeout(2500)
    report["fuel_title"] = page.title()
    report["fuel_body_len"] = page.evaluate("document.body.innerText.length")
    report["fuel_head"] = page.evaluate("document.body.innerText.slice(0,240)")
    page.screenshot(path=str(SHOTS / "6_fuel.png"))

    b.close()

print(json.dumps(report, ensure_ascii=False, indent=2))
