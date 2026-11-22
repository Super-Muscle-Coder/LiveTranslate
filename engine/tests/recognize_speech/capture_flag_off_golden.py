"""Sinh golden_flag_off.json. CHẠY TRÊN CÂY 4.0.x (git archive của commit trước E-027), không chạy trên mã E-027:
    python engine\tests\recognize_speech\capture_flag_off_golden.py <đường dẫn ra .json>   (cwd = thư mục engine của cây 4.0.x)
"""
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

from flag_off_scenarios import SCENARIOS  # noqa: E402

out = {}
for name, scenario in SCENARIOS.items():
    with tempfile.TemporaryDirectory() as tmp:
        out[name] = scenario(pathlib.Path(tmp))
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
print({k: (len(v["finals"]), len(v["partials"]), len(v["events"])) for k, v in out.items()})
