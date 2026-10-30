"""B-004: nguồn mốc độ trễ theo từng cấu hình, bảng giải mã và chờ VAD, cảnh báo câu không quy được về đoạn nào.

Thư mục lần chạy là DỤNG CỤ TEST (`synthetic_run_*`), số do test đặt; không phải số đo.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from sr_support import STANDARD_OFFSETS, Seg, standard_clips, write_dataset, write_run
from su_support import bulk_dataset, bulk_run, make_summarize_stack
from ui_support import UI, ack, sentence, ui_run

N = 24
BROWSER = "msedge 0.0.0 headless"


@pytest.fixture
def world(tmp_path):
    stack = make_summarize_stack(tmp_path)
    return stack, write_dataset(tmp_path, standard_clips()), tmp_path


def ok(stack, order) -> dict:
    label, body = stack.run(order)
    assert label == 200, body
    return body


def ui_label_run(tmp, dataset, name, label, **kwargs):
    rows = sentence() + [ack(10_400, 1), ack(12_300, 3)]
    return ui_run(tmp, dataset, name, rows, label=label, **kwargs)


def engine_label_run(tmp, dataset, name, label, **kwargs):
    return write_run(tmp, name, dataset, STANDARD_OFFSETS, [Seg(1, 1100, 3050, final="a")], label=label, **kwargs)


# ---------------------------------------------------------------- nguồn mốc
def test_a_ui_sourced_report_names_the_ui_and_drops_the_stage_one_caveat(world):
    stack, dataset, tmp = world
    text = stack.report_text(ok(stack, stack.order(dataset, [ui_label_run(tmp, dataset, "u1", "cfg")])))
    assert "## Độ trễ (mốc giao diện)" in text
    assert "chặng 1, chưa có mốc giao diện" not in text and "chưa tính tới lúc chữ được vẽ" not in text
    assert "ui_rendered" in text and "msedge 0.0.0 headless" in text
    row = [line for line in text.splitlines() if line.startswith("| cfg | 400 / 400 (n=1)")][0]
    assert row.rstrip().endswith("| giao diện |")


def test_an_engine_sourced_report_keeps_the_stage_one_caveat(world):
    stack, dataset, tmp = world
    text = stack.report_text(ok(stack, stack.order(dataset, [engine_label_run(tmp, dataset, "e1", "cfg")])))
    assert "## Độ trễ (mốc engine)" in text
    assert "Mốc độ trễ lấy từ **engine** (chặng 1, chưa có mốc giao diện)" in text
    assert "ui_rendered" not in text


def test_runs_of_one_configuration_that_mix_ui_and_engine_sources_are_400(world):
    stack, dataset, tmp = world
    runs = [ui_label_run(tmp, dataset, "m1", "cfg", repeat_index=0), engine_label_run(tmp, dataset, "m2", "cfg", repeat_index=1)]
    label, body = stack.run(stack.order(dataset, runs))
    assert label == 400 and body["code"] == "ERR_VALIDATION"
    assert body["message"] == "runs mix latency sources" and body["details"] == "cfg"


def test_two_configurations_may_use_different_sources_but_the_report_says_so(world):
    stack, dataset, tmp = world
    base = engine_label_run(tmp, dataset, "base", "old")
    cand = ui_label_run(tmp, dataset, "cand", "new")
    text = stack.report_text(ok(stack, stack.order(dataset, [cand], [base])))
    assert "## Độ trễ (nguồn mốc theo từng cấu hình)" in text
    assert "không so sánh độ trễ giữa chúng" in text
    assert "Áp dụng cho: `old`" in text
    section = text.split("## Độ trễ")[1].split("\n## ")[0]
    rows = {line.split("|")[1].strip(): line.rstrip().split("|")[-2].strip() for line in section.splitlines()
            if line.startswith("| old (nền) |") or line.startswith("| new |")}
    assert rows == {"old (nền)": "engine", "new": "giao diện"}


def test_every_run_of_a_ui_configuration_must_name_its_client(world):
    stack, dataset, tmp = world
    runs = [ui_label_run(tmp, dataset, "r0", "cfg", repeat_index=0), ui_label_run(tmp, dataset, "r1", "cfg", repeat_index=1)]
    assert "## Độ trễ (mốc giao diện)" in stack.report_text(ok(stack, stack.order(dataset, runs)))


# ---------------------------------------------------------------- giải mã và chờ VAD
def test_decode_and_vad_wait_table(tmp_path):
    stack = make_summarize_stack(tmp_path)
    dataset = bulk_dataset(tmp_path, N)
    run = bulk_run(tmp_path, "w", dataset, N, label="cfg", finalize_ms=100.0)          # decode_ms của bulk_run là 50,0
    text = stack.report_text(ok(stack, stack.order(dataset, [run])))
    section = text.split("## Chốt câu: giải mã và chờ VAD")[1].split("##")[0]
    assert "| cfg | 50 / 50 (n=24) | 50 |" in section
    assert "xấp xỉ" in section


def test_the_vad_wait_is_median_finalize_minus_median_decode(tmp_path):
    stack = make_summarize_stack(tmp_path)
    dataset = bulk_dataset(tmp_path, N)
    run = bulk_run(tmp_path, "w2", dataset, N, label="cfg", finalize_ms=730.0)
    section = stack.report_text(ok(stack, stack.order(dataset, [run]))).split("## Chốt câu: giải mã và chờ VAD")[1]
    assert "| cfg | 50 / 50 (n=24) | 680 |" in section


def test_without_decode_samples_the_table_says_so(world):
    stack, dataset, tmp = world
    rows = sentence()
    for row in rows:
        row["detail"] = None if row["event"] == "final_emitted" else row["detail"]
    run = ui_run(tmp, dataset, "nodecode", rows + [ack(10_400, 1), ack(12_300, 3)], label="cfg")
    section = stack.report_text(ok(stack, stack.order(dataset, [run]))).split("## Chốt câu: giải mã và chờ VAD")[1]
    assert "| cfg | không có mẫu | không có mẫu |" in section


# ---------------------------------------------------------------- câu không quy được về đoạn nào
def test_a_configuration_with_unassigned_segments_gets_a_warning(world):
    stack, dataset, tmp = world
    stray = write_run(tmp, "stray", dataset, STANDARD_OFFSETS, [Seg(1, 1100, 3000, final="a"), Seg(2, 4200, 4500, final="b")],
                      label="strays")
    clean = engine_label_run(tmp, dataset, "clean", "clean")
    text = stack.report_text(ok(stack, stack.order(dataset, [stray, clean])))
    block = text.split("## Chất lượng")[0]
    assert "Cấu hình `strays`: **1 câu chốt không quy được về đoạn nào**" in block
    assert "`clean`: **" not in block


def test_the_unassigned_count_is_the_largest_over_the_repeats(world):
    stack, dataset, tmp = world
    one = write_run(tmp, "u0", dataset, STANDARD_OFFSETS, [Seg(1, 4200, 4500, final="b")], label="cfg", repeat_index=0)
    three = write_run(tmp, "u1", dataset, STANDARD_OFFSETS,
                      [Seg(i, 4200, 4500, final="b") for i in (1, 2, 3)], label="cfg", repeat_index=1)
    text = stack.report_text(ok(stack, stack.order(dataset, [one, three])))
    assert "**3 câu chốt không quy được về đoạn nào**" in text


# ---------------------------------------------------------------- đọc manifest
def test_a_manifest_without_the_ui_keys_is_422_here_too(world):
    stack, dataset, tmp = world
    run = engine_label_run(tmp, dataset, "old", "cfg")
    manifest = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    del manifest["ui_client_id"], manifest["ui_browser"]
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    label, body = stack.run(stack.order(dataset, [run]))
    assert label == 422 and body["code"] == "ERR_DATASET_INVALID"
