"""Main của bench cho B-003: lệnh con summarize (Main ráp score_run + summarize_runs), mã thoát, environment_config của COMET.

Dữ liệu là thư mục `synthetic_run_*` do mã dựng (dụng cụ test, không phải số đo). Đoạn không có bản dịch tham chiếu nên không cần mô hình COMET.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = BENCH_DIR / "main.py"
for sub in ("score_run", "run_replay", "summarize_runs"):
    sys.path.insert(0, str(BENCH_DIR / "tests" / sub))

from sr_support import Seg, clip_entry, write_dataset, write_run  # noqa: E402
from su_support import detail  # noqa: E402

OFFSETS = [("k0", 1000, 3000), ("k1", 5000, 7000)]


def run_main(*args: str):
    return subprocess.run([sys.executable, str(MAIN_PY), *args], capture_output=True, text=True, encoding="utf-8", timeout=120)


def one_line(result) -> object:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, (result.stdout, result.stderr)
    assert result.stdout.isascii()
    return json.loads(lines[0])


def world(tmp_path: Path):
    dataset = write_dataset(tmp_path, [clip_entry("k0", "speaker-a", reference_text="một hai ba"),
                                      clip_entry("k1", "speaker-a", reference_text="bốn năm sáu")])
    base = write_run(tmp_path, "base", dataset, OFFSETS, [Seg(1, 1100, 3050, final="một hai ba"), Seg(2, 5100, 7050, final="bốn năm sáu")],
                     label="base-cfg", session_detail=detail(asr="asr-a@1"))
    cand = write_run(tmp_path, "cand", dataset, OFFSETS, [Seg(1, 1100, 3050, final="một hai ba"), Seg(2, 5100, 7050, final="bốn năm bảy")],
                     label="cand-cfg", session_detail=detail(asr="asr-b@1"))
    return dataset, base, cand


def order(tmp_path: Path, dataset: Path, runs: list[Path], baseline: list[Path], rounds: int = 1000) -> Path:
    path = tmp_path / "order.json"
    path.write_text(json.dumps({"run_dirs": [str(r) for r in runs], "dataset_dir": str(dataset),
                                "baseline_run_dirs": [str(r) for r in baseline], "bootstrap_rounds": rounds,
                                "output_dir": str(tmp_path / "report_out")}), encoding="utf-8")
    return path


def test_command_table_is_the_eight_bench_commands():
    # B-004 thêm run-ui (trước đó bốn lệnh); B-008 thêm text-eval (hợp đồng 2.1.0); B-009 thêm text-score (hợp đồng 2.2.0); B-015 thêm longform-score (hợp đồng 2.4.0).
    import main

    assert set(main.CLI_COMMANDS) == {"build-pack", "validate-dataset", "run", "run-ui", "summarize", "text-eval", "text-score", "longform-score"}


def test_environment_config_names_the_comet_python_and_model_directory():
    import main

    env = main.read_toml(main.BENCH_TOML)["environment_config"]
    assert env["comet_python"].endswith("comet/.venv/Scripts/python.exe") and env["comet_model_dir"].endswith("comet")


def test_summarize_prints_one_findings_report_line_and_writes_the_report(tmp_path):
    dataset, base, cand = world(tmp_path)
    result = run_main("summarize", "--input", str(order(tmp_path, dataset, [cand], [base])))
    assert result.returncode == 0, result.stderr
    body = one_line(result)
    assert list(body) == ["report_path", "comparison_count", "suggestions"] and body["comparison_count"] == 1
    assert Path(body["report_path"]).read_text(encoding="utf-8").startswith("# Báo cáo so sánh cấu hình")
    assert body["suggestions"][0]["stage"] == "asr"


def test_summarize_error_exit_codes(tmp_path):
    dataset, base, cand = world(tmp_path)
    result = run_main("summarize", "--input", str(order(tmp_path, dataset, [cand], [base], rounds=999)))
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"
    missing = tmp_path / "runs" / "synthetic_run_missing"
    result = run_main("summarize", "--input", str(order(tmp_path, dataset, [missing], [base])))
    assert result.returncode == 3 and one_line(result)["code"] == "ERR_NOT_FOUND"
    alien = write_run(tmp_path, "alien", dataset, OFFSETS, [], label="alien", dataset_id="another-set")
    result = run_main("summarize", "--input", str(order(tmp_path, dataset, [alien], [base])))
    assert result.returncode == 5 and one_line(result)["code"] == "ERR_DATASET_INVALID"


def test_summarize_without_input_is_a_usage_error():
    result = run_main("summarize")
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_importing_main_loads_neither_torch_nor_comet_nor_jiwer():
    code = ("import sys; sys.path.insert(0, %r); import main; "
            "print(any(m in sys.modules for m in ('torch', 'comet', 'jiwer', 'sacrebleu')))" % str(BENCH_DIR))
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    assert result.stdout.strip() == "False", result.stderr
