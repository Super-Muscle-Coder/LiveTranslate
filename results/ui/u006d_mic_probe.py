"""U-006d: the microphone card in a real Edge against the real engine page, with /audio/probe answered by a stub (the machine has
no microphone to switch off). Three answers in a row: open_failed (200), ERR_DEVICE_UNAVAILABLE (424), then a good one."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = re.search(r"listening: (http\S+)", Path(sys.argv[1]).read_text(encoding="utf-8")).group(1)
answers = [
    (200, {"status": "open_failed", "rms_dbfs": None, "native_sample_rate": None, "low_quality_bluetooth_suspected": False}),
    (424, {"code": "ERR_DEVICE_UNAVAILABLE", "message": "cannot open input stream", "details": "PortAudioError: Invalid device"}),
    (200, {"status": "ok", "rms_dbfs": -24.0, "native_sample_rate": 48000, "low_quality_bluetooth_suspected": False}),
]
state = {"i": 0}
def handler(route):
    status, body = answers[min(state["i"], len(answers) - 1)]
    state["i"] += 1
    route.fulfill(status=status, content_type="application/json", body=json.dumps(body))
rows = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_context(viewport={"width": 1280, "height": 720}).new_page()
    pg.route("**/audio/probe", handler)
    pg.goto(url); pg.get_by_label("Chọn micro").wait_for()
    for n in range(3):
        pg.get_by_role("button", name="Thử micro").click(); pg.wait_for_timeout(500)
        alerts = pg.evaluate(r"() => [...document.querySelectorAll('[role=alert]')].map(e => e.innerText.split(String.fromCharCode(10)).join(' | '))")
        rows.append({"probe_answer": answers[n][1].get("status") or answers[n][1]["code"], "alerts": alerts,
                     "technical_details": pg.get_by_text("Chi tiết kỹ thuật").count(), "code_on_page": "ERR_DEVICE_UNAVAILABLE" in pg.inner_text("body")})
        if n == 0:
            pg.screenshot(path=str(Path(__file__).parent / "u006d_mic_card_after.png"))
    b.close()
print(json.dumps(rows, ensure_ascii=False, indent=1))
