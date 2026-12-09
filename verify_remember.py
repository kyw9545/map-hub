#!/usr/bin/env python3
"""Verify the 'remember this device' path: store, auto-unlock on reload, forget."""
import json, pathlib
from playwright.sync_api import sync_playwright

BASE = pathlib.Path("/workspace/work/gh-pages-deploy")
SHOTS = BASE / "verify"
out = {}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    url = (BASE / "honeymoon.html").as_uri()

    page.goto(url)
    page.click(".remember")
    page.fill("#pw", "27227")
    page.click("#go")
    page.wait_for_function("document.title.indexOf('킴부부') >= 0", timeout=20000)
    page.wait_for_timeout(800)
    out["first_unlock_title"] = page.title()
    out["stored_key"] = page.evaluate("(() => { const v = localStorage.getItem('mbk.v1'); return v ? Object.keys(JSON.parse(v)) : null; })()")
    out["stored_len"] = page.evaluate("localStorage.getItem('mbk.v1') ? localStorage.getItem('mbk.v1').length : 0")

    # reload -> should auto unlock without typing
    page.goto(url)
    try:
        page.wait_for_function("document.title.indexOf('킴부부') >= 0", timeout=20000)
        out["auto_unlock"] = True
    except Exception:
        out["auto_unlock"] = False
        out["auto_msg"] = page.inner_text("#msg")
    page.wait_for_timeout(600)
    out["auto_title"] = page.title()
    page.screenshot(path=str(SHOTS / "7_remember_auto.png"))

    # forget -> reload shows lock form again
    page.goto(url)
    page.wait_for_function("document.title.indexOf('킴부부') >= 0", timeout=20000)
    page.wait_for_timeout(500)
    page.evaluate("localStorage.setItem('mbk.v1', JSON.stringify({k:'AAAA',t:1}))")
    page.goto(url)
    page.wait_for_timeout(2000)
    out["bad_key_msg"] = page.inner_text("#msg") if page.is_visible("#msg") else None
    out["bad_key_stored_cleared"] = page.evaluate("localStorage.getItem('mbk.v1') === null")
    page.screenshot(path=str(SHOTS / "8_bad_key.png"))

    # correct again without checkbox -> key removed after unlock
    page.fill("#pw", "27227")
    page.click("#go")
    page.wait_for_function("document.title.indexOf('킴부부') >= 0", timeout=20000)
    out["final_stored"] = page.evaluate("localStorage.getItem('mbk.v1')")
    out["pageerrors"] = errs
    b.close()

print(json.dumps(out, ensure_ascii=False, indent=2))
