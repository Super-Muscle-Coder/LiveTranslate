"""B-004: độ trễ tới lúc giao diện vẽ (bảng U), finalize_decode_ms và unassigned_segments.

Mọi nhật ký ở đây là DỤNG CỤ TEST do mã dựng (`synthetic_run_*` trong thư mục tạm của pytest) với số do test đặt để công thức có
đáp án biết trước. Chúng không phải số đo và không bao giờ vào results/.

Quy ước số: giờ hệ thống của engine = BASE + t. Giao diện chạy nhanh hơn engine OFFSET ms (clock_offset_ms = giao diện trừ engine),
nên một xác nhận vẽ lúc engine-giờ T mang peer_wall_ms = BASE + T + OFFSET.
"""
from __future__ import annotations

import pytest
from sr_support import (
    STANDARD_OFFSETS,
    Seg,
    make_score_stack,
    score_of,
    standard_clips,
    write_dataset,
    write_run,
)
from ui_support import OFFSET, OTHER_SESSION, OTHER_UI, UI, ack, ev, probe, sent, sentence, ui_run


@pytest.fixture
def world(tmp_path):
    return make_score_stack(tmp_path), write_dataset(tmp_path, standard_clips()), tmp_path


# ---------------------------------------------------------------- bảng U: công thức
def test_latency_is_measured_to_the_ui_render_not_to_the_engine_milestone(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_400, 1), ack(12_300, 3)]
    latency = score_of(stack, ui_run(tmp, dataset, "formula", rows), dataset)["latency"]
    assert latency["first_text_ms"] == {"median": 400.0, "p95": 400.0, "sample_count": 1}      # 10 400 − t_start 10 000
    assert latency["finalize_ms"]["median"] == 450.0                                              # 12 300 − t_ref 11 850
    assert latency["translation_ms"]["median"] == 450.0


def test_acknowledgement_is_cumulative_one_ack_covers_every_earlier_message(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_400, 1), ack(12_300, 3)]          # seq 2 chỉ được phủ bởi xác nhận count = 3
    latency = score_of(stack, ui_run(tmp, dataset, "cumulative", rows), dataset)["latency"]
    assert latency["finalize_ms"]["sample_count"] == 1 and latency["finalize_ms"]["median"] == 450.0


def test_render_time_is_the_earliest_ack_that_covers_the_message(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_400, 1), ack(12_300, 3), ack(12_900, 3), ack(13_500, 4)]
    latency = score_of(stack, ui_run(tmp, dataset, "earliest", rows), dataset)["latency"]
    assert latency["translation_ms"]["median"] == 450.0           # không phải 12 900 hay 13 500


def test_clock_offset_sign_is_ui_minus_engine(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_400, 1, offset=-250), ack(12_300, 3, offset=-250)]
    process = [probe(9000, offset=-250)]
    latency = score_of(stack, ui_run(tmp, dataset, "sign", rows, process=process), dataset)["latency"]
    assert latency["first_text_ms"]["median"] == 400.0            # engine-giờ = peer − offset, offset âm vẫn đúng


def test_foreign_client_and_foreign_session_acks_are_ignored(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_100, 1, client=OTHER_UI), ack(10_150, 1, session=OTHER_SESSION), ack(10_400, 1),
                         ack(12_000, 3, client=OTHER_UI), ack(12_300, 3)]
    process = [probe(9000), probe(9001, offset=5000, client=OTHER_UI)]
    latency = score_of(stack, ui_run(tmp, dataset, "foreign", rows, process=process), dataset)["latency"]
    assert latency["first_text_ms"]["median"] == 400.0
    assert latency["finalize_ms"]["median"] == 450.0


def test_the_nearest_earlier_clock_probe_of_the_same_client_is_used(world):
    stack, dataset, tmp = world
    # Lượt hỏi thứ hai (t = 11 000) đổi độ lệch sang 1 200: xác nhận trước nó dùng 1 000, sau nó dùng 1 200.
    rows = sentence() + [ack(10_400, 1), probe(11_000, offset=1200), ack(12_300, 3, offset=1200)]
    latency = score_of(stack, ui_run(tmp, dataset, "nearest", rows), dataset)["latency"]
    assert latency["first_text_ms"]["median"] == 400.0
    assert latency["translation_ms"]["median"] == 450.0


def test_clock_probe_may_live_only_in_the_process_log(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_400, 1), ack(12_300, 3)]
    run = ui_run(tmp, dataset, "process-only", rows, process=[probe(9000, session=None)])
    assert not any("clock_offset_estimated" in line for line in (run / "log_events.jsonl").read_text(encoding="utf-8").splitlines())
    assert score_of(stack, run, dataset)["latency"]["first_text_ms"]["median"] == 400.0


def test_without_any_clock_probe_the_run_is_422(world):
    stack, dataset, tmp = world
    run = ui_run(tmp, dataset, "no-probe", sentence() + [ack(10_400, 1), ack(12_300, 3)], process=[])
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert label == 422 and body["details"] == "clock_offset"


def test_first_text_falls_back_to_the_sentence_end_without_a_first_partial(world):
    stack, dataset, tmp = world
    rows = [r for r in sentence() if r["event"] != "partial_emitted" and r["detail"] != "source_partial"]
    rows += [ack(12_300, 3)]
    latency = score_of(stack, ui_run(tmp, dataset, "no-partial", rows), dataset)["latency"]
    assert latency["first_text_ms"]["median"] == 450.0            # message source_final, t_start := t_ref


def test_translate_only_and_rtf_stay_on_engine_milestones(world):
    stack, dataset, tmp = world
    rows = sentence() + [ev("translate_done", "mt", 12_090, segment_id=1, value_ms=40.0, count=1, text="x"),
                         ev("speech_end", "vad", 11_990, segment_id=1, stream_ms=3050, value_ms=2000.0),
                         ack(10_400, 1), ack(12_300, 3)]
    latency = score_of(stack, ui_run(tmp, dataset, "engine-parts", rows), dataset)["latency"]
    assert latency["translate_only_ms"]["median"] == 40.0
    assert latency["asr_rtf_median"] == pytest.approx(60.0 / 2000.0)


# ---------------------------------------------------------------- bản tin không có xác nhận và đồng hồ lệch
def test_unacked_messages_below_the_ratio_are_left_out_with_a_warning(tmp_path):
    stack = make_score_stack(tmp_path, max_unacked_ratio=0.5)
    dataset = write_dataset(tmp_path, standard_clips())
    rows = sentence() + sentence(2, 20_000, 22_000, first_seq=4, stream_end=8050)
    rows += [ack(10_400, 1), ack(12_300, 3), ack(20_400, 4), ack(22_100, 5)]       # seq 6 (bản dịch câu 2) không được phủ
    score = score_of(stack, ui_run(tmp_path, dataset, "unacked-ok", rows), dataset)
    assert score["latency"]["translation_ms"]["sample_count"] == 1
    assert score["latency"]["first_text_ms"]["sample_count"] == 2
    assert any("1/6" in note for note in stack.notifier.notes)


def test_unacked_messages_above_the_ratio_are_422_with_counts(world):
    stack, dataset, tmp = world
    label, body = stack.router.score_in_process(
        {"run_dir": str(ui_run(tmp, dataset, "unacked-high", sentence() + [ack(10_400, 1)])), "dataset_dir": str(dataset)})
    assert label == 422 and body["code"] == "ERR_DATASET_INVALID" and body["details"] == "unacked 2/3"


def test_a_render_far_before_the_message_means_a_bad_clock_422(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_400, 1), ack(12_300 - 400, 3)]    # vẽ 111 ms TRƯỚC khi bản tin bản dịch rời engine (12 100)
    label, body = stack.router.score_in_process({"run_dir": str(ui_run(tmp, dataset, "clock", rows)), "dataset_dir": str(dataset)})
    assert label == 422 and body["details"].startswith("clock")


def test_a_small_negative_gap_within_the_tolerance_is_accepted(world):
    stack, dataset, tmp = world
    rows = sentence() + [ack(10_400, 1), ack(12_100 - 15, 3)]     # −15 ms ≥ −20 ms
    assert score_of(stack, ui_run(tmp, dataset, "tolerance", rows), dataset)["latency"]["translation_ms"]["sample_count"] == 1


# ---------------------------------------------------------------- Q10: finalize_decode_ms
def test_finalize_decode_ms_is_the_percentile_pair_of_decode_ms(world):
    stack, dataset, tmp = world
    segs = [Seg(i, 1100, 3000, final="a", finalize_ms=100.0, decode_ms=float(10 * i)) for i in range(1, 6)]
    score = score_of(stack, write_run(tmp, "decode", dataset, STANDARD_OFFSETS, segs), dataset)
    assert score["latency"]["finalize_decode_ms"] == {"median": 30.0, "p95": 50.0, "sample_count": 5}


@pytest.mark.parametrize("detail", ["decode_ms=12", "decode_ms=abc", "foo", "decode_ms=12.34", "decode_ms=1.5;x=1", " decode_ms=1.5"])
def test_a_decode_ms_detail_out_of_shape_is_422(world, detail):
    stack, dataset, tmp = world
    rows = [ev("final_emitted", "asr", 12_000, segment_id=1, stream_ms=3050, value_ms=150.0, text="a", detail=detail)]
    run = write_run(tmp, "bad-decode", dataset, STANDARD_OFFSETS, [], extra_events=rows)
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert label == 422 and body["details"] == "decode_ms"


@pytest.mark.parametrize("suffix", ["", ";lane=1", ";lane=2"])
def test_a_decode_ms_detail_with_or_without_lane_gives_the_same_value(world, suffix):
    stack, dataset, tmp = world
    rows = [ev("final_emitted", "asr", 12_000, segment_id=1, stream_ms=3050, value_ms=150.0, text="a", detail=f"decode_ms=42.5{suffix}")]
    run = write_run(tmp, "lane-decode", dataset, STANDARD_OFFSETS, [], extra_events=rows)
    score = score_of(stack, run, dataset)
    assert score["latency"]["finalize_decode_ms"] == {"median": 42.5, "p95": 42.5, "sample_count": 1}


@pytest.mark.parametrize("detail", ["decode_ms=1.5;lane=", "decode_ms=1.5;lane=x", "decode_ms=1.5;lane=1;x=2", "decode_ms=12;lane=1"])
def test_a_decode_ms_detail_with_a_bad_lane_suffix_is_422(world, detail):
    stack, dataset, tmp = world
    rows = [ev("final_emitted", "asr", 12_000, segment_id=1, stream_ms=3050, value_ms=150.0, text="a", detail=detail)]
    run = write_run(tmp, "bad-lane", dataset, STANDARD_OFFSETS, [], extra_events=rows)
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert label == 422 and body["details"] == "decode_ms"


def test_a_final_without_detail_adds_no_decode_sample(world):
    stack, dataset, tmp = world
    segs = [Seg(1, 1100, 3000, final="a", decode_ms=None), Seg(2, 5100, 8000, final="b", decode_ms=40.0)]
    score = score_of(stack, write_run(tmp, "no-detail", dataset, STANDARD_OFFSETS, segs), dataset)
    assert score["latency"]["finalize_decode_ms"]["sample_count"] == 1


# ---------------------------------------------------------------- Q11: unassigned_segments
def test_unassigned_segments_counts_finals_outside_every_window(world):
    stack, dataset, tmp = world
    segs = [Seg(1, 1100, 3000, final="a"), Seg(2, 4200, 4500, final="b"), Seg(3, 24_000, 24_500, final="c"),
            Seg(4, 24_800, 24_900, final=None, partials=[(1, "d", 10.0)])]
    score = score_of(stack, write_run(tmp, "stray2", dataset, STANDARD_OFFSETS, segs), dataset)
    assert score["unassigned_segments"] == 2                      # câu 4 không có final_emitted: không tính


def test_unassigned_segments_is_zero_when_every_sentence_is_in_a_window(world):
    stack, dataset, tmp = world
    score = score_of(stack, write_run(tmp, "all-in", dataset, STANDARD_OFFSETS, [Seg(1, 1100, 3000, final="a")]), dataset)
    assert score["unassigned_segments"] == 0
