"""U-006d Viec 3 (H5): what window.open returns and what the page says, in a real Chromium-family browser.

Run with the bench venv (has playwright). Reads the engine URL from the engine log given as argv[1].
Scenarios: popups allowed; popups blocked (--block-new-web-contents); two clicks in a row (allowed).
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

log = Path(sys.argv[1]).read_text(encoding="utf-8")
url = re.search(r"listening: (http\S+)", log).group(1)
BUTTON = "Mở cửa sổ phụ đề lớn"
HOOK = """() => { window.__calls = []; const o = window.open; window.open = function (...a) {
  const r = o.apply(this, a); window.__calls.push({ ret: r === null ? 'null' : typeof r, closed: r ? r.closed : null }); return r }; }"""


def notice_texts(page):
    return page.evaluate("() => [...document.querySelectorAll('[role=alert]')].map(e => e.textContent)")


def run(name, args, clicks):
    out = {"scenario": name}
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="msedge", headless=True, args=args)
            out["browser"] = "msedge"
        except Exception:
            browser = p.chromium.launch(headless=True, args=args)
            out["browser"] = "chromium"
        ctx = browser.new_context()
        page = ctx.new_page()
        popups = []
        ctx.on("page", lambda pg: popups.append(pg))
        page.goto(url)
        page.get_by_label("Chọn micro").wait_for()
        page.evaluate(HOOK)
        for i in range(clicks):
            page.get_by_role("button", name=BUTTON).click()
            page.wait_for_timeout(500)
            out[f"after_click_{i + 1}"] = {"alerts": notice_texts(page), "pages_in_context": len(ctx.pages)}
        out["window_open_calls"] = page.evaluate("() => window.__calls")
        out["popups_opened"] = len(popups)
        browser.close()
    return out


results = [
    run("popups_allowed", [], 1),
    run("popups_blocked", ["--block-new-web-contents"], 1),
    run("two_clicks_allowed", [], 2),
]
print(json.dumps(results, ensure_ascii=False, indent=2))
