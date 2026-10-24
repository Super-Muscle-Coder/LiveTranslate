"""summarize_runs qua điểm giao tiếp thật (SummarizeRunsRouter.summarize_cli) trên các thư mục `synthetic_run_*` do mã dựng.

Mọi số ở đây do test đặt để công thức có đáp án biết trước; không phải số đo, không được trình bày như kết quả chạy.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from su_support import bulk_dataset, bulk_run, detail, make_summarize_stack

from workflows.summarize_runs.entities import REPORT_KEYS, SUGGESTION_KEYS

N = 24                     # số đoạn: đủ để bootstrap phân biệt được chênh lệch rõ ràng


@pytest.fixture
def world(tmp_path):
    stack = make_summarize_stack(tmp_path)
    return stack, bulk_dataset(tmp_path, N), tmp_path


def ok(stack, order) -> dict:
    label, body = stack.run(order)
    assert label == 200, body
    return body


# ---------------------------------------------------------------- hình dạng và tệp báo cáo
def test_report_is_written_and_findings_report_has_the_contract_keys(world):
    stack, dataset, tmp = world
    base = bulk_run(tmp, "base", dataset, N, label="baseline", session_detail=detail(asr="asr-a@1"))
    other = bulk_run(tmp, "other", dataset, N, label="candidate", session_detail=detail(asr="asr-b@1"))
    body = ok(stack, stack.order(dataset, [other], [base]))
    assert tuple(body) == REPORT_KEYS and body["comparison_count"] == 1
    assert all(tuple(s) == SUGGESTION_KEYS for s in body["suggestions"])
    path = Path(body["report_path"])
    assert path.is_absolute() and path.parent == tmp / "report_out" and path.name == "findings_20261023T120000.md"
    assert path.read_text(encoding="utf-8").startswith("# Báo cáo so sánh cấu hình")
    json.dumps(body)


def test_report_never_overwrites_an_existing_report(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "only", dataset, N, label="cfg")
    first = ok(stack, stack.order(dataset, [run]))["report_path"]
    second = ok(stack, stack.order(dataset, [run]))["report_path"]
    assert first != second and Path(first).exists() and Path(second).exists()


def test_without_a_baseline_there_is_no_comparison_and_no_suggestion(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "solo", dataset, N, label="cfg")
    body = ok(stack, stack.order(dataset, [run]))
    assert body["comparison_count"] == 0 and body["suggestions"] == []
    text = stack.report_text(body)
    assert "## So với cấu hình nền" not in text and "Không có cấu hình nền" in text


# ---------------------------------------------------------------- Y5: dòng cảnh báo bắt buộc
def test_the_warning_says_one_speaker_when_there_is_one(tmp_path):
    stack = make_summarize_stack(tmp_path)
    dataset = bulk_dataset(tmp_path, 10, speakers=("speaker-a",))
    run = bulk_run(tmp_path, "one", dataset, 10, label="cfg")
    text = stack.report_text(ok(stack, stack.order(dataset, [run])))
    assert "một người nói (speaker-a)" in text


def test_the_warning_says_unknown_speaker_when_every_clip_is_an_ignored_speaker(tmp_path):
    stack = make_summarize_stack(tmp_path)
    dataset = bulk_dataset(tmp_path, 10, speakers=("none",))
    run = bulk_run(tmp_path, "zero", dataset, 10, label="cfg")
    text = stack.report_text(ok(stack, stack.order(dataset, [run])))
    assert "không rõ người nói (bộ dữ liệu không ghi người nói)" in text
    assert "0 người nói" not in text and "một người nói" not in text


def test_the_warning_counts_speakers_when_there_are_several(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "two", dataset, N, label="cfg")
    text = stack.report_text(ok(stack, stack.order(dataset, [run])))
    assert "2 người nói" in text and "một người nói" not in text


def test_the_warning_names_the_latency_source_and_the_core_simulation(world):
    stack, dataset, tmp = world
    full = bulk_run(tmp, "full", dataset, N, label="whole-machine")
    limited = bulk_run(tmp, "limited", dataset, N, label="two-cores", cpu_core_limit=2)
    text = stack.report_text(ok(stack, stack.order(dataset, [limited], [full])))
    assert "Mốc độ trễ lấy từ **engine**" in text and "chưa tính tới lúc chữ được vẽ" in text
    assert "`whole-machine`: đo nguyên máy" in text
    assert "`two-cores`: **giả lập 2 nhân**" in text


def test_hard_sets_are_flagged_as_simulated(tmp_path):
    stack = make_summarize_stack(tmp_path)
    for dataset_id, flagged in (("ds-disfluent", True), ("ds-mispron", True), ("ds-clean", False)):
        root = tmp_path / dataset_id
        dataset = bulk_dataset(root, 6, dataset_id=dataset_id)
        run = bulk_run(root, "r", dataset, 6, label="cfg", dataset_id=dataset_id)
        text = stack.report_text(ok(stack, stack.order(dataset, [run], output_dir=str(root / "out"))))
        assert ("mô phỏng" in text) is flagged, dataset_id


def test_quality_table_is_total_errors_over_total_words(tmp_path):
    stack = make_summarize_stack(tmp_path)
    dataset = bulk_dataset(tmp_path, 4)
    run = bulk_run(tmp_path, "w", dataset, 4, label="cfg", wrong_words={0: 5})          # 5 lỗi trên 40 từ
    text = stack.report_text(ok(stack, stack.order(dataset, [run])))
    assert re.search(r"\| cfg \| 1 \| 12,5 %", text)


# ---------------------------------------------------------------- Y2: gộp lặp lại
def test_repeats_are_aggregated_as_median_of_per_run_p95_and_median_of_per_run_wer(tmp_path):
    stack = make_summarize_stack(tmp_path)
    dataset = bulk_dataset(tmp_path, 4)
    runs = []
    for index, (finalize, wrong) in enumerate([(100.0, 1), (200.0, 2), (900.0, 9)]):
        runs.append(bulk_run(tmp_path, f"rep{index}", dataset, 4, label="cfg", finalize_ms=finalize,
                             wrong_words={0: wrong}, repeat_index=index))
    text = stack.report_text(ok(stack, stack.order(dataset, runs)))
    # p95 của ba lần: 100, 200, 900 -> trung vị 200; WER của ba lần: 2,5%, 5%, 22,5% -> trung vị 5%
    assert "| cfg | 3 | 5,0 %" in text
    assert "| cfg | 300 / 300 (n=12) | 200 / 200 (n=12) |" in text               # chữ đầu tiên 300; chốt câu: trung vị của p95 (100, 200, 900)


# ---------------------------------------------------------------- Y4: khâu và ba bước
def clips_wer(tmp, name, dataset, label, detail_text, wrong, **kw):
    return bulk_run(tmp, name, dataset, N, label=label, session_detail=detail_text, wrong_words=wrong, **kw)


def test_asr_stage_step_3_picks_the_lower_wer_when_the_interval_excludes_zero(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "old-asr", detail(asr="asr-a@1"), {i: 4 for i in range(N)})
    good = clips_wer(tmp, "g", dataset, "new-asr", detail(asr="asr-b@1"), {i: 1 for i in range(N)})
    body = ok(stack, stack.order(dataset, [good], [base]))
    (s,) = body["suggestions"]
    assert (s["stage"], s["suggested_choice"], s["rule_step"]) == ("asr", "new-asr", 3)
    assert s["evidence"].startswith("WER hiệu số (cấu hình − nền) -30,00 điểm %")
    assert "[-30,00; -30,00] không chứa 0" in s["evidence"]


def test_step_3_can_pick_the_baseline_when_the_candidate_is_worse(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "old-asr", detail(asr="asr-a@1"), {i: 1 for i in range(N)})
    bad = clips_wer(tmp, "w", dataset, "new-asr", detail(asr="asr-b@1"), {i: 4 for i in range(N)})
    (s,) = ok(stack, stack.order(dataset, [bad], [base]))["suggestions"]
    assert (s["suggested_choice"], s["rule_step"]) == ("old-asr", 3)


def test_asr_stage_step_4_picks_the_faster_finalize_when_wer_is_a_tie(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "slow", detail(asr="asr-a@1"), {}, finalize_ms=400.0)
    fast = clips_wer(tmp, "f", dataset, "fast", detail(asr="asr-b@1"), {}, finalize_ms=300.0)
    (s,) = ok(stack, stack.order(dataset, [fast], [base]))["suggestions"]
    assert (s["stage"], s["suggested_choice"], s["rule_step"]) == ("asr", "fast", 4)
    assert "chứa 0" in s["evidence"] and "finalize_ms" in s["evidence"]


def test_step_5_picks_the_lower_memory_when_quality_and_latency_tie(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "big", detail(asr="asr-a@1"), {}, finalize_ms=300.0, samples=[(10.0, 900.0)])
    lean = clips_wer(tmp, "l", dataset, "lean", detail(asr="asr-b@1"), {}, finalize_ms=310.0, samples=[(10.0, 700.0)])
    (s,) = ok(stack, stack.order(dataset, [lean], [base]))["suggestions"]
    assert (s["suggested_choice"], s["rule_step"]) == ("lean", 5)
    assert "bộ nhớ đỉnh" in s["evidence"]


def test_a_complete_tie_keeps_the_baseline(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "baseline", detail(asr="asr-a@1"), {}, samples=[(10.0, 700.0)])
    same = clips_wer(tmp, "s", dataset, "twin", detail(asr="asr-b@1"), {}, samples=[(10.0, 700.0)])
    (s,) = ok(stack, stack.order(dataset, [same], [base]))["suggestions"]
    assert (s["suggested_choice"], s["rule_step"]) == ("baseline", 5)


def test_the_tie_threshold_is_in_the_configuration(tmp_path):
    stack = make_summarize_stack(tmp_path, tie_ms=5.0)
    dataset = bulk_dataset(tmp_path, N)
    base = clips_wer(tmp_path, "b", dataset, "slow", detail(asr="asr-a@1"), {}, finalize_ms=320.0)
    fast = clips_wer(tmp_path, "f", dataset, "fast", detail(asr="asr-b@1"), {}, finalize_ms=300.0)
    (s,) = ok(stack, stack.order(dataset, [fast], [base]))["suggestions"]
    assert (s["suggested_choice"], s["rule_step"]) == ("fast", 4)           # chênh 20 ms >= tie_ms 5
    stack20 = make_summarize_stack(tmp_path / "t20", tie_ms=50.0)      # chênh 20 ms < tie_ms 50 -> hòa -> bước 5
    (s,) = ok(stack20, stack.order(dataset, [fast], [base], output_dir=str(tmp_path / "t20" / "out")))["suggestions"]
    assert s["rule_step"] == 5


def test_mt_stage_uses_comet_and_translate_only_latency(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "old-mt", detail(mt="mt-a@1"), {}, wrong_translation=set(range(N)))
    good = clips_wer(tmp, "g", dataset, "new-mt", detail(mt="mt-b@1"), {})
    (s,) = ok(stack, stack.order(dataset, [good], [base]))["suggestions"]
    assert (s["stage"], s["suggested_choice"], s["rule_step"]) == ("mt", "new-mt", 3) and "COMET" in s["evidence"]
    base2 = clips_wer(tmp, "b2", dataset, "slow-mt", detail(mt="mt-a@1"), {}, translate_ms=300.0)
    fast2 = clips_wer(tmp, "f2", dataset, "fast-mt", detail(mt="mt-b@1"), {}, translate_ms=100.0)
    (s,) = ok(stack, stack.order(dataset, [fast2], [base2], output_dir=str(tmp / "o2")))["suggestions"]
    assert (s["stage"], s["suggested_choice"], s["rule_step"]) == ("mt", "fast-mt", 4) and "translate_only_ms" in s["evidence"]


def test_tuning_stage_uses_translation_latency_at_step_4(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "threads-1", detail(at=1), {}, sent_delay_ms=500.0)
    fast = clips_wer(tmp, "f", dataset, "threads-2", detail(at=2), {}, sent_delay_ms=100.0)
    (s,) = ok(stack, stack.order(dataset, [fast], [base]))["suggestions"]
    assert (s["stage"], s["suggested_choice"], s["rule_step"]) == ("tuning", "threads-2", 4) and "translation_ms" in s["evidence"]


def test_a_difference_in_the_asr_pack_wins_over_one_in_the_mt_pack(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "base", detail(asr="asr-a@1", mt="mt-a@1"), {})
    both = clips_wer(tmp, "x", dataset, "both", detail(asr="asr-b@1", mt="mt-b@1"), {})
    (s,) = ok(stack, stack.order(dataset, [both], [base]))["suggestions"]
    assert s["stage"] == "asr"


def test_identical_configurations_get_no_suggestion_but_still_count_as_compared(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "base", detail(), {})
    twin = clips_wer(tmp, "t", dataset, "twin", detail(), {})
    body = ok(stack, stack.order(dataset, [twin], [base]))
    assert body["comparison_count"] == 1 and body["suggestions"] == []
    assert "không xác định được khâu khác biệt" in stack.report_text(body)


def test_rule_steps_are_only_ever_3_to_5(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "base", detail(asr="asr-a@1"), {})
    other = clips_wer(tmp, "o", dataset, "other", detail(asr="asr-b@1"), {2: 3})
    for suggestion in ok(stack, stack.order(dataset, [other], [base]))["suggestions"]:
        assert suggestion["rule_step"] in (3, 4, 5)


def test_several_candidates_are_each_compared_with_the_baseline(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "base", detail(asr="asr-a@1"), {i: 3 for i in range(N)})
    one = clips_wer(tmp, "o1", dataset, "cand-1", detail(asr="asr-b@1"), {})
    two = clips_wer(tmp, "o2", dataset, "cand-2", detail(asr="asr-c@1"), {i: 3 for i in range(N)}, finalize_ms=50.0)
    body = ok(stack, stack.order(dataset, [one, two], [base]))
    assert body["comparison_count"] == 2
    assert [s["suggested_choice"] for s in body["suggestions"]] == ["cand-1", "cand-2"]


# ---------------------------------------------------------------- ngưỡng Bảng 7.2 và nội dung báo cáo
def test_thresholds_exceeded_are_listed_for_the_person_to_decide(world):
    stack, dataset, tmp = world
    slow = bulk_run(tmp, "slow", dataset, N, label="slow", finalize_ms=1700.0, sent_delay_ms=2000.0, translate_ms=400.0,
                    samples=[(70.0, 2500.0)])
    fine = bulk_run(tmp, "fine", dataset, N, label="fine", finalize_ms=200.0, sent_delay_ms=100.0, translate_ms=100.0,
                    samples=[(10.0, 500.0)])
    text = stack.report_text(ok(stack, stack.order(dataset, [slow, fine])))
    section = text.split("## Ngưỡng Bảng 7.2")[1].split("## Đề xuất")[0]
    assert "Thời gian chốt câu gốc p95 (ms): 1700,0 vượt mức tối thiểu (1500)" in section
    assert "Thời gian tới bản dịch p95 (ms): 3700,0 vượt mức tối thiểu (3000)" in section
    assert "CPU p95 (%): 70,0 vượt mức tối thiểu (60)" in section
    assert "Bộ nhớ đỉnh (MB): 2500,0 vượt mức tối thiểu (2048)" in section
    assert "Thời gian dịch một câu p95 (ms): 400,0 vượt mức khuyến nghị (300), trong mức tối thiểu" in section
    fine_line = section.split("`fine`:")[1]
    assert "không vượt ngưỡng nào đo được" in fine_line.splitlines()[0]


def test_latency_without_samples_is_reported_as_no_sample(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "nosample", dataset, N, label="cfg")
    manifest = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    log = run / manifest["log_events_path"]
    rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    rows = [r for r in rows if r["event"] not in ("translate_done", "message_sent")]
    log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    text = stack.report_text(ok(stack, stack.order(dataset, [run])))
    assert "không có mẫu" in text


def test_comparison_table_shows_difference_interval_and_verdict(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "old", detail(asr="asr-a@1"), {i: 4 for i in range(N)})
    good = clips_wer(tmp, "g", dataset, "new", detail(asr="asr-b@1"), {i: 1 for i in range(N)})
    text = stack.report_text(ok(stack, stack.order(dataset, [good], [base])))
    section = text.split("### `new`")[1].split("##")[0]
    wer_row = [l for l in section.splitlines() if l.startswith("| Tỷ lệ lỗi từ |")][0]
    assert wer_row == "| Tỷ lệ lỗi từ | -30,00 điểm % | [-30,00; -30,00] | có (tốt hơn) |"
    assert "24 đoạn chung" in text


# ---------------------------------------------------------------- lỗi
def test_bootstrap_rounds_below_1000_is_400(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "r", dataset, N, label="cfg")
    label, body = stack.run(stack.order(dataset, [run], rounds=999))
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert stack.run(stack.order(dataset, [run], rounds=1000))[0] == 200


@pytest.mark.parametrize("change", [
    {"run_dirs": "x"}, {"run_dirs": [1]}, {"bootstrap_rounds": 1000.0}, {"bootstrap_rounds": True}, {"output_dir": ""},
    {"dataset_dir": 3}, {"baseline_run_dirs": None},
])
def test_wrong_typed_order_is_400(world, change):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "r", dataset, N, label="cfg")
    label, body = stack.run({**stack.order(dataset, [run]), **change})
    assert (label, body["code"]) == (400, "ERR_VALIDATION")


def test_extra_or_missing_order_keys_are_400(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "r", dataset, N, label="cfg")
    order = stack.order(dataset, [run])
    assert stack.run({**order, "extra": 1})[0] == 400
    del order["output_dir"]
    assert stack.run(order)[0] == 400
    assert stack.run("not a dict")[0] == 400 and stack.run(None)[0] == 400


def test_empty_run_lists_are_400(world):
    stack, dataset, _ = world
    assert stack.run(stack.order(dataset, []))[0] == 400


def test_a_missing_run_is_404_naming_the_directory(world):
    stack, dataset, tmp = world
    label, body = stack.run(stack.order(dataset, [tmp / "runs" / "synthetic_run_missing"]))
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND") and "synthetic_run_missing" in body["details"]


def test_a_run_of_another_dataset_is_422(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "alien", dataset, N, label="cfg", dataset_id="another-set")
    label, body = stack.run(stack.order(dataset, [run]))
    assert (label, body["code"]) == (422, "ERR_DATASET_INVALID") and "synthetic_run_alien" in body["details"]


def test_baseline_runs_must_share_one_label(world):
    stack, dataset, tmp = world
    a = bulk_run(tmp, "ba", dataset, N, label="base-a")
    b = bulk_run(tmp, "bb", dataset, N, label="base-b")
    other = bulk_run(tmp, "c", dataset, N, label="cand")
    label, body = stack.run(stack.order(dataset, [other], [a, b]))
    assert (label, body["code"]) == (400, "ERR_VALIDATION")


def test_a_run_directory_listed_twice_is_400(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "dup", dataset, N, label="cfg")
    assert stack.run(stack.order(dataset, [run], [run]))[0] == 400
    assert stack.run(stack.order(dataset, [run, run]))[0] == 400


def test_runs_with_different_directions_cannot_be_compared(world):
    stack, dataset, tmp = world
    base = bulk_run(tmp, "vi", dataset, N, label="vi-en")
    other = bulk_run(tmp, "en", dataset, N, label="en-vi", direction=("en", "vi"))
    label, body = stack.run(stack.order(dataset, [other], [base]))
    assert (label, body["code"]) == (400, "ERR_VALIDATION")


def test_a_baseline_label_also_in_run_dirs_is_merged_into_the_baseline_group(world):
    stack, dataset, tmp = world
    first = bulk_run(tmp, "base0", dataset, N, label="base", repeat_index=0)
    second = bulk_run(tmp, "base1", dataset, N, label="base", repeat_index=1)
    cand = bulk_run(tmp, "cand", dataset, N, label="cand", session_detail=detail(asr="asr-b@1"))
    body = ok(stack, stack.order(dataset, [second, cand], [first]))
    assert body["comparison_count"] == 1
    assert "| base (nền) | 2 |" in stack.report_text(body)


def test_summarizing_changes_no_run_file(world):
    stack, dataset, tmp = world
    run = bulk_run(tmp, "ro", dataset, N, label="cfg")
    before = {p.name: p.read_bytes() for p in run.iterdir()}
    ok(stack, stack.order(dataset, [run]))
    assert {p.name: p.read_bytes() for p in run.iterdir()} == before


def test_same_seed_makes_the_whole_report_repeatable(world):
    stack, dataset, tmp = world
    base = clips_wer(tmp, "b", dataset, "old", detail(asr="asr-a@1"), {i: 2 for i in range(N)})
    cand = clips_wer(tmp, "c", dataset, "new", detail(asr="asr-b@1"), {i: i % 3 for i in range(N)})
    first = stack.report_text(ok(stack, stack.order(dataset, [cand], [base])))
    second = stack.report_text(ok(stack, stack.order(dataset, [cand], [base])))
    assert first == second
