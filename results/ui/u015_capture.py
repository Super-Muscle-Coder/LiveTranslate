"""U-015 visual evidence: pictures, recordings and frame timing of the session block in a real Edge against the real engine page.

Run (engine already listening, real microphone plugged in; silence is fine):
  bench\\.venv\\Scripts\\python results\\ui\\u015_capture.py <engine_stdout_log> [--out results\\ui]
The interface language is the one of the data root (here English). The first argument is a file holding the line "listening: http://127.0.0.1:<port>/#api=...&token=..." that `engine --mode web --no-browser` prints.
Writes results/ui/u015_shot_<mode>_<state>[_narrow].png, results/ui/u015_film_<mode>_<size>.html (the recording: frames of the Chrome
screencast with their times, played back by the page itself) and results/ui/u015_frames.json.
No `playwright install` (so no ffmpeg and no .webm: record_video needs ffmpeg); Edge is the installed one (channel msedge).
Nothing is typed into the page but clicks; no storage is used.
"""
import base64
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

LOG = Path(sys.argv[1])
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(__file__).parent
URL = re.search(r"listening: (http\S+)", LOG.read_text(encoding="utf-8")).group(1)
SIZES = {"wide": (1280, 800), "narrow": (800, 700), "short": (1280, 600), "medium": (1100, 700),
         # the page area of a browser window of the same size (about 150 px of the window are the browser itself), and at 110 % zoom (the CSS pixels shrink by 1.1)
         "chrome": (1280, 650), "medium_chrome": (1100, 560), "chrome_z110": (1164, 590)}
SETTLE_MS = 900  # the longest choreography (Start, ~380 ms) plus margin
RUN_TIMEOUT_MS = 90000

# a page-side recorder: every animation frame time, and the moments the block changes layout
RECORDER = r"""
() => {
  window.__frames = []; window.__marks = [];
  const loop = (t) => { window.__frames.push(t); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
  // per frame: does the page scroll (document and the scrolling region around the block), the widths, how many lines the strip has
  window.__layout = [];
  const block0 = document.querySelector('[data-compact-bar]');
  let region = block0.parentElement;
  while (region && region !== document.body) { const o = getComputedStyle(region).overflowY; if (o === 'auto' || o === 'scroll') break; region = region.parentElement; }
  const sample = (t) => {
    const d = document.scrollingElement;
    const r = region && region !== document.body ? region : d;
    // lines of the strip: 2 when a part sits a whole line below the microphone (compared by the middle of each part)
    const mid = (e) => { const b = e.getBoundingClientRect(); return b.top + b.height / 2; };
    const dev = mid(block0.querySelector('[data-slot="device"]'));
    const others = [...block0.querySelectorAll('[data-slot="meter"], [data-slot="enter"], [data-slot="end"]')].filter((e) => e.getBoundingClientRect().width > 0);
    const tops = { size: others.some((e) => mid(e) - dev > 30) ? 2 : 1 };
    // horizontal overflow: scrollWidth against clientWidth (document and the scrolling region), and the right edge of each part against the
    // right edge of the content area (the region minus its padding and its scroll bar gutter)
    const rb = r.getBoundingClientRect(); const cs = getComputedStyle(r);
    const limit = rb.left + r.clientLeft + r.clientWidth - parseFloat(cs.paddingRight);
    const right = (sel) => { const e = block0.querySelector(sel); return e ? Math.round((e.getBoundingClientRect().right - limit) * 10) / 10 : null; };
    const visible = [...block0.querySelectorAll('*')].filter((e) => { const b = e.getBoundingClientRect(); return b.width > 0 && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[data-slot="extra"]'); });
    const worst = visible.reduce((m, e) => { const v = e.getBoundingClientRect().right - limit; return v > m.v ? { v, el: e.tagName + (e.dataset.slot ? '[' + e.dataset.slot + ']' : '') + (e.getAttribute('aria-label') ? '(' + e.getAttribute('aria-label') + ')' : '') } : m; }, { v: -1e9, el: '' });
    window.__layout.push({ doc_sw: d.scrollWidth, doc_cw2: d.clientWidth, reg_sw: r.scrollWidth, reg_cw2: r.clientWidth, r_block: right('[data-compact-bar] > div'), r_device: right('[data-slot="device"]'), r_meter: right('[data-slot="meter"]'), r_end: right('[data-slot="end"]'), r_worst: Math.round(worst.v * 10) / 10, worst_el: worst.el, t, doc_scroll: d.scrollHeight > d.clientHeight && getComputedStyle(d).overflowY !== 'hidden', doc_cw: d.clientWidth, region_scroll: r.scrollHeight > r.clientHeight && getComputedStyle(r).overflowY !== 'hidden', region_cw: r.clientWidth, region_sh: r.scrollHeight, region_ch: r.clientHeight, lines: tops.size, layout: block0.dataset.layout });
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  const block = document.querySelector('[data-compact-bar]');
  new MutationObserver(() => window.__marks.push({ t: performance.now(), layout: block.dataset.layout }))
    .observe(block, { attributes: true, attributeFilter: ['data-layout'] });
}
"""
# frames inside [mark, mark + window]: count, longest gap, how many gaps are over 32 ms
STATS = r"""
(windowMs) => {
  const out = [];
  for (const m of window.__marks) {
    const f = window.__frames.filter((t) => t >= m.t - 50 && t <= m.t + windowMs);
    const gaps = f.slice(1).map((t, i) => t - f[i]);
    const L = window.__layout.filter((x) => x.t >= m.t - 50 && x.t <= m.t + windowMs);
    out.push({ layout: m.layout, frames: f.length, longest_ms: Math.max(0, ...gaps), over_32ms: gaps.filter((g) => g > 32).length, gaps: gaps.length,
      scroll_frames_doc: L.filter((x) => x.doc_scroll).length, scroll_frames_region: L.filter((x) => x.region_scroll).length,
      client_widths_doc: [...new Set(L.map((x) => x.doc_cw))], client_widths_region: [...new Set(L.map((x) => x.region_cw))],
      max_lines: Math.max(0, ...L.map((x) => x.lines)), lines_by_frame: L.map((x) => x.lines).join(''),
      doc_overflow_x_max: Math.max(...L.map((x) => x.doc_sw - x.doc_cw2)), region_overflow_x_max: Math.max(...L.map((x) => x.reg_sw - x.reg_cw2)),
      worst_right_px: Math.max(...L.map((x) => x.r_worst)), worst_el: (L.find((x) => x.r_worst === Math.max(...L.map((y) => y.r_worst))) || {}).worst_el,
      right_by_part: { device: Math.max(...L.map((x) => x.r_device ?? -1e9)), meter: Math.max(...L.map((x) => x.r_meter ?? -1e9)), end: Math.max(...L.map((x) => x.r_end ?? -1e9)), block: Math.max(...L.map((x) => x.r_block ?? -1e9)) },
      over_frames: L.filter((x) => x.r_worst > 0.5 || x.doc_sw > x.doc_cw2 || x.reg_sw > x.reg_cw2).length,
      scroll_by_frame: L.map((x) => (x.region_scroll ? 'S' : '.')).join(''), overflow_px_by_frame: L.map((x) => x.region_sh - x.region_ch) });
  }
  return out;
}
"""


class Film:
    """Frames of the screencast of one page, with the time each was shown (ms from the first), for the phases of Start and Stop."""

    def __init__(self, page, context):
        self.cdp = context.new_cdp_session(page)
        self.frames = []
        self.on = False
        self.cdp.on("Page.screencastFrame", self._frame)

    def _frame(self, ev):
        if self.on:
            self.frames.append((ev["metadata"]["timestamp"], ev["data"]))
        self.cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})

    def begin(self):
        self.frames = []
        self.on = True
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 80, "everyNthFrame": 1})

    def end(self):
        self.cdp.send("Page.stopScreencast")
        self.on = False
        return self.frames


def film_html(title, phases):
    data = []
    for name, frames in phases:
        t0 = frames[0][0] if frames else 0
        data.append({"name": name, "frames": [{"ms": round((t - t0) * 1000), "src": "data:image/jpeg;base64," + d} for t, d in frames]})
    return (
        "<!doctype html><meta charset=utf-8><title>" + title + "</title><body style='font-family:sans-serif;background:#222;color:#eee'>"
        "<h3>" + title + "</h3><div id=bar></div><img id=img style='max-width:100%;border:1px solid #555'><div id=info></div>"
        "<script>const phases=" + json.dumps(data) + ";let cur=null,timer=null;const bar=document.getElementById('bar');"
        "phases.forEach((p,i)=>{const b=document.createElement('button');b.textContent='Play '+p.name+' ('+p.frames.length+' frames)';b.onclick=()=>play(i);bar.appendChild(b)});"
        "function play(i){clearTimeout(timer);const f=phases[i].frames;let k=0;(function step(){if(k>=f.length)return;img.src=f[k].src;info.textContent=phases[i].name+' frame '+(k+1)+'/'+f.length+' at '+f[k].ms+' ms';const next=f[k+1];k++;if(next)timer=setTimeout(step,next.ms-f[k-1].ms)})()}"
        "</script></body>"
    )


def choose_conversation(page):
    page.get_by_role("radio", name="Conversation").click()
    page.get_by_role("button", name=re.compile("Languages")).click()
    for name in ("Vietnamese", "English", "Russian"):
        box = page.get_by_role("checkbox", name=name)
        if not box.is_checked():
            box.click()
    page.keyboard.press("Escape")


def run_one(p, mode, size_name, record_video):
    w, h = SIZES[size_name]
    kwargs = {"viewport": {"width": w, "height": h}, "locale": "en-US"}
    browser = p.chromium.launch(channel="msedge", headless=True)
    ctx = browser.new_context(**kwargs)
    page = ctx.new_page()
    page.goto(URL)
    page.get_by_label("Choose microphone").wait_for()
    if mode == "conversation":
        choose_conversation(page)
    else:
        page.get_by_role("radio", name="One way").click()
    page.wait_for_timeout(400)
    suffix = "" if size_name == "wide" else "_" + size_name
    if size_name == "wide" or mode == "conversation" or True:
        page.screenshot(path=str(OUT / f"u015_shot_{mode}_expanded{suffix}.png"))
    page.evaluate(RECORDER)
    film = Film(page, ctx)
    film.begin()
    page.get_by_role("button", name="Start").click()
    page.get_by_role("button", name="Stop").wait_for(timeout=RUN_TIMEOUT_MS)
    page.wait_for_function("document.querySelector('[data-compact-bar]').dataset.layout === 'compact'", timeout=RUN_TIMEOUT_MS)
    page.wait_for_timeout(SETTLE_MS)
    start_frames = film.end()
    page.screenshot(path=str(OUT / f"u015_shot_{mode}_compact{suffix}.png"))
    film.begin()
    page.get_by_role("button", name="Stop").click()
    page.get_by_role("button", name="Start").wait_for(timeout=RUN_TIMEOUT_MS)
    page.wait_for_timeout(SETTLE_MS)
    stop_frames = film.end()
    stats = page.evaluate(STATS, SETTLE_MS - 300)
    # the two margins of the page at rest (the block against the left and the right edge of the content column): they must be the same
    margins = page.evaluate("""() => { const b = document.querySelector('[data-compact-bar]').getBoundingClientRect(); const p = document.querySelector('[data-compact-bar]').parentElement.getBoundingClientRect();
      return { left_px: Math.round(b.left - p.left), right_px: Math.round(p.right - b.right), page_left_px: Math.round(b.left), page_right_px: Math.round(innerWidth - b.right) } }""")
    (OUT / f"u015_film_{mode}_{size_name}.html").write_text(film_html(f"U-015 {mode} {w}x{h}", [("Start", start_frames), ("Stop", stop_frames)]), encoding="utf-8")
    ctx.close()
    browser.close()
    return {"mode": mode, "size": f"{w}x{h}", "transitions": stats, "margins_at_rest": margins}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        # the mode is kept by the engine in settings.json of the data root: conversation goes last, as the data root was found
        if "--diag" in sys.argv:  # the sizes where the page is short: measures only (hypothesis of the 18/11 note)
            for size in ("wide", "medium", "chrome", "medium_chrome", "chrome_z110"):
                for mode in ("one_way", "conversation"):
                    results.append(run_one(p, mode, size, True))
            results.append(run_one(p, "conversation", "wide", True))  # leaves the data root in conversation mode as it was found
            (OUT / "u015_frames_diag.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
            print(json.dumps(results, indent=1))
            return
        results.append(run_one(p, "one_way", "wide", True))
        results.append(run_one(p, "conversation", "wide", True))
        results.append(run_one(p, "conversation", "narrow", True))
    (OUT / "u015_frames.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(json.dumps(results, indent=1))


main()
