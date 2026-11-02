"""U-006d Viec 4: sweep the font-size slider at 1920 and 1280 px and report where a word of the sample no longer fits its box."""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = re.search(r"listening: (http\S+)", Path(sys.argv[1]).read_text(encoding="utf-8")).group(1)
JS = """() => { const stage = document.querySelector('[aria-label="Xem thử phụ đề"]'); const frame = stage.closest('[aria-hidden=true]');
  const broken = [...stage.querySelectorAll('p')].some(p => { const cs = getComputedStyle(p); const c = document.createElement('canvas').getContext('2d'); c.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    return Math.max(...p.textContent.split(/\s+/).map(w => c.measureText(w).width)) > p.clientWidth })
  return {cut: frame.scrollHeight > frame.clientHeight, broken, h: frame.clientHeight, pageW: document.documentElement.scrollWidth > innerWidth} }"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    for w in (1920, 1280, 1024):
        pg = b.new_context(viewport={"width": w, "height": 800}).new_page()
        pg.goto(url); pg.get_by_label("Chọn micro").wait_for()
        pg.get_by_role("button", name="Cài đặt").first.click()
        s = pg.get_by_label("Cỡ chữ"); s.wait_for(); s.focus(); pg.keyboard.press("Home")
        first = None
        rows = []
        for _ in range(40):
            pg.wait_for_timeout(60)
            r = pg.evaluate(JS); v = s.evaluate("e => e.value"); rows.append((v, r))
            if r["broken"] and first is None: first = v
            pg.keyboard.press("ArrowRight")
        print(w, "first value with a broken word:", first, "| any cut:", any(r["cut"] for _, r in rows), "| horizontal page scroll:", any(r["pageW"] for _, r in rows), "| heights", rows[0][1]["h"], "->", rows[-1][1]["h"])
    b.close()
