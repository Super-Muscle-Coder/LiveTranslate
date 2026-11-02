"""U-006d Viec 4 (H6): measure the Settings page in a real Edge: where the cards sit and whether the preview text is cut.

argv[1] = engine log (for the URL), argv[2] = label ("before" or "after"), argv[3..] unused.
For each viewport width and each slider position (100 %, max) it records the card rectangles, the preview frame's
clientHeight / scrollHeight (scrollHeight > clientHeight = the text is cut and needs scrolling) and the sample's own size.
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

log = Path(sys.argv[1]).read_text(encoding="utf-8")
url = re.search(r"listening: (http\S+)", log).group(1)
label = sys.argv[2]
out_dir = Path(__file__).parent

JS = """() => {
  const rect = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)} }
  const region = (name) => document.querySelector('section[aria-labelledby]') && [...document.querySelectorAll('section')].find(s => s.querySelector('h2,h3')?.textContent === name)
  const frame = document.querySelector('[aria-hidden=true] [aria-label="Xem thử phụ đề"]')?.closest('[aria-hidden=true]')
  const stage = document.querySelector('[aria-label="Xem thử phụ đề"]')
  const words = [...(stage ? stage.querySelectorAll('p') : [])]
  return {
    subtitles: rect(region('Phụ đề')), preview: rect(region('Xem trước')), support: rect(region('Hỗ trợ')),
    frame: frame ? {client: frame.clientHeight, scroll: frame.scrollHeight, clientW: frame.clientWidth, scrollW: frame.scrollWidth} : null,
    stage: rect(stage), lines: words.map(p => { const cs = getComputedStyle(p); const c = document.createElement('canvas').getContext('2d'); c.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`; const widest = Math.max(...p.textContent.split(/s+/).map(w => c.measureText(w).width)); return {t: p.textContent, h: Math.round(p.getBoundingClientRect().height), fs: cs.fontSize, widestWord: Math.round(widest), boxW: Math.round(p.clientWidth), wordBroken: widest > p.clientWidth} }),
    pageScrollW: document.documentElement.scrollWidth, innerW: innerWidth,
  }
}"""

results = []
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    for width, height in [(1920, 1080), (1280, 720), (900, 800), (480, 800)]:
        ctx = browser.new_context(viewport={"width": width, "height": height})
        page = ctx.new_page()
        page.goto(url)
        page.get_by_label("Chọn micro").wait_for()
        page.get_by_role("button", name="Cài đặt").first.click()
        page.get_by_label("Cỡ chữ").wait_for()
        slider = page.get_by_label("Cỡ chữ")
        for pos in ["start", "max"]:
            if pos == "max":
                slider.focus()
                page.keyboard.press("End")
            page.wait_for_timeout(300)
            m = page.evaluate(JS)
            m.update({"width": width, "slider": pos, "value": slider.evaluate("e => e.value")})
            results.append(m)
            if pos == "max":
                page.screenshot(path=str(out_dir / f"u006d_settings_{label}_{width}.png"), full_page=True)
        ctx.close()
    browser.close()
(out_dir / f"u006d_layout_{label}.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
for r in results:
    print(r["width"], r["slider"], r["value"], "sub", r["subtitles"], "prev", r["preview"], "sup", r["support"], "frame", r["frame"], "lines", [(l["h"], l["fs"], l["wordBroken"]) for l in r["lines"]])
