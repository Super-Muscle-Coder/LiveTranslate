"""score_run qua điểm giao tiếp thật (ScoreRunRouter.score_in_process) trên thư mục `synthetic_run_*` do mã dựng.

Mọi số ở đây là số do test đặt để công thức có đáp án biết trước; không phải số đo.
"""
from __future__ import annotations

import json

import pytest
from sr_support import (
    STANDARD_OFFSETS,
    Seg,
    build_standard_run,
    clip_entry,
    event,
    make_score_stack,
    perfect_texts,
    score_of,
    standard_clips,
    write_dataset,
    write_run,
)

from workflows.score_run.entities import CLIP_SCORE_KEYS, LATENCY_KEYS, PERCENTILE_KEYS, RESOURCE_KEYS, RUN_SCORE_KEYS


@pytest.fixture
def world(tmp_path):
    return make_score_stack(tmp_path), write_dataset(tmp_path, standard_clips()), tmp_path


def clip_map(score: dict) -> dict:
    return {c["clip_id"]: c for c in score["clip_scores"]}


# ---------------------------------------------------------------- hình dạng đầu ra
def test_output_has_exactly_the_contract_keys_and_is_json(world):
    stack, dataset, tmp = world
    score = score_of(stack, build_standard_run(tmp, "shape", dataset), dataset)
    assert tuple(score) == RUN_SCORE_KEYS
    assert tuple(score["latency"]) == LATENCY_KEYS and tuple(score["resources"]) == RESOURCE_KEYS
    assert all(tuple(score["latency"][k]) == PERCENTILE_KEYS for k in LATENCY_KEYS[:4])
    assert all(tuple(c) == CLIP_SCORE_KEYS for c in score["clip_scores"])
    assert score["direction"] == {"source_lang": "vi", "target_lang": "en"}
    json.dumps(score)


def test_clip_scores_follow_the_run_manifest_order(world):
    stack, dataset, tmp = world
    score = score_of(stack, build_standard_run(tmp, "order", dataset), dataset)
    assert [c["clip_id"] for c in score["clip_scores"]] == [c for c, _, _ in STANDARD_OFFSETS]


# ---------------------------------------------------------------- S3, S4: nhận dạng và dịch
def test_perfect_recognition_and_translation(world):
    stack, dataset, tmp = world
    score = score_of(stack, build_standard_run(tmp, "perfect", dataset), dataset)
    clips = clip_map(score)
    assert clips["c1"]["ref_words"] == 8 and clips["c1"]["asr_errors"] == 0
    assert clips["c2"]["ref_words"] == 6 and clips["c2"]["asr_errors"] == 0           # "7" đọc thành "bảy" ở cả hai phía
    assert all(clips[c]["asr_char_errors"] == 0 for c in ("c1", "c2", "c3", "c4"))
    assert all(clips[c]["chrf_plus_plus"] == pytest.approx(100.0) for c in ("c1", "c2", "c3", "c4"))
    assert all(clips[c]["comet"] == 0.9 for c in ("c1", "c2", "c3", "c4"))
    assert clips["c5"]["chrf_plus_plus"] is None and clips["c5"]["comet"] is None       # không có bản dịch tham chiếu


def test_errors_are_substitutions_deletions_and_insertions_on_normalized_text(world):
    stack, dataset, tmp = world
    texts = perfect_texts()
    texts["c1"] = ("Hoà bình là mục tiêu", "Peace")                    # mất 3 từ (cuối) so với 8 từ; hoà = hòa sau chuẩn hóa
    texts["c3"] = ("hôm nay trời đẹp quá", "x")                         # chèn 1
    texts["c4"] = ("chúng tôi bắt đầu", "x")                            # thay 1
    clips = clip_map(score_of(stack, build_standard_run(tmp, "errors", dataset, texts=texts), dataset))
    assert (clips["c1"]["ref_words"], clips["c1"]["asr_errors"]) == (8, 3)
    assert (clips["c3"]["ref_words"], clips["c3"]["asr_errors"]) == (4, 1)
    assert (clips["c4"]["ref_words"], clips["c4"]["asr_errors"]) == (4, 1)
    assert clips["c4"]["asr_char_errors"] == 2                           # "ta" -> "tôi": a thành ô (thay) và chèn i
    assert clips["c4"]["ref_chars"] == len("chúngtabắtđầu")


def test_a_clip_with_several_pieces_is_the_concatenation_in_segment_order(world):
    stack, dataset, tmp = world
    segs = [
        Seg(2, 5100, 6500, final="lúc bảy giờ"),             # segment_id lớn hơn đứng sau dù ở đây ghi trước trong tệp
        Seg(1, 5050, 5900, final="tôi đi học"),
    ]
    segs.sort(key=lambda s: -s.segment_id)
    run = write_run(tmp, "pieces", dataset, STANDARD_OFFSETS, segs)
    clips = clip_map(score_of(stack, run, dataset))
    assert clips["c2"]["asr_errors"] == 0 and clips["c2"]["ref_words"] == 6


def test_asr_text_comes_only_from_final_sentences(world):
    stack, dataset, tmp = world
    segs = [Seg(1, 1100, 3050, final=None, partials=[(1, "chỉ có chữ tạm", 100.0)])]
    run = write_run(tmp, "partial_only", dataset, STANDARD_OFFSETS, segs)
    clips = clip_map(score_of(stack, run, dataset))
    assert clips["c1"]["asr_errors"] == 8                  # không có câu chốt = xóa hết 8 từ
    assert clips["c1"]["subtitles_generated"] == 1         # nhưng chữ tạm có hiện ra


def test_comet_receives_source_translation_and_reference_in_clip_order(world):
    stack, dataset, tmp = world
    texts = perfect_texts()
    texts["c2"] = (texts["c2"][0], "I go to school at 7")
    score_of(stack, build_standard_run(tmp, "cometitems", dataset, texts=texts), dataset)
    (items,) = stack.comet.calls                                              # một lần gọi cho cả lần chạy
    assert [i["ref"] for i in items] == ["Peace is our goal", "I go to school at seven", "The weather is nice today", "We begin"]
    assert items[1] == {"src": "tôi đi học lúc 7 giờ", "mt": "I go to school at 7", "ref": "I go to school at seven"}
    assert items[0]["src"] == "Hòa bình là mục tiêu của chúng ta"             # src là đáp án nguồn, không phải chữ nhận dạng


def test_a_wrong_translation_scores_lower_chrf_and_comet(world):
    stack, dataset, tmp = world
    texts = perfect_texts()
    texts["c4"] = (texts["c4"][0], "Completely different words")
    clips = clip_map(score_of(stack, build_standard_run(tmp, "wrong", dataset, texts=texts), dataset))
    assert clips["c4"]["chrf_plus_plus"] < 30 < clips["c1"]["chrf_plus_plus"]
    assert clips["c4"]["comet"] == 0.3 and clips["c1"]["comet"] == 0.9


def test_subtitle_only_direction_has_no_translation_scores(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "same", dataset)
    manifest = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    manifest["direction"] = {"source_lang": "vi", "target_lang": "vi"}
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    clips = clip_map(score_of(stack, run, dataset))
    assert all(c["chrf_plus_plus"] is None and c["comet"] is None for c in clips.values())
    assert stack.comet.calls == []


def test_reference_translation_for_another_target_language_is_not_scored(world):
    stack, dataset, tmp = world
    clips = standard_clips()
    clips[0]["translation_target_lang"] = "fr"
    other = write_dataset(tmp / "other", clips)
    run = build_standard_run(tmp, "otherlang", other)
    scored = clip_map(score_of(stack, run, other))
    assert scored["c1"]["chrf_plus_plus"] is None and scored["c2"]["chrf_plus_plus"] is not None


# ---------------------------------------------------------------- S5: thuật ngữ
def test_term_is_correct_when_the_translation_contains_an_acceptable_form(world):
    stack, dataset, tmp = world
    texts = perfect_texts()
    texts["c1"] = (texts["c1"][0], "PEACE is the aim")                    # không phân biệt hoa thường
    texts["c3"] = (texts["c3"][0], "The clouds are nice today")          # không có weather/sky
    clips = clip_map(score_of(stack, build_standard_run(tmp, "terms", dataset, texts=texts), dataset))
    assert (clips["c1"]["terms_total"], clips["c1"]["terms_correct"]) == (1, 1)
    assert (clips["c3"]["terms_total"], clips["c3"]["terms_correct"]) == (1, 0)
    assert (clips["c2"]["terms_total"], clips["c2"]["terms_correct"]) == (0, 0)


def test_term_matching_is_nfc_and_casefold(world):
    stack, dataset, tmp = world
    clips = standard_clips()
    clips[0]["terms"] = [{"term": "x", "acceptable_translations": ["Straße"]}]
    ds = write_dataset(tmp / "fold", clips)
    texts = perfect_texts()
    texts["c1"] = (texts["c1"][0], "the STRASSE is long")                # casefold: ß == ss
    scored = clip_map(score_of(stack, build_standard_run(tmp, "fold", ds, texts=texts), ds))
    assert scored["c1"]["terms_correct"] == 1


# ---------------------------------------------------------------- S1, S6: gán đoạn và phụ đề tự sinh
def test_a_sentence_in_the_silence_after_a_clip_belongs_to_that_clip(world):
    stack, dataset, tmp = world
    segs = [Seg(1, 1100, 3900, final="hòa bình")]                      # dứt câu 900 ms sau cuối đoạn c1 (3000)
    clips = clip_map(score_of(stack, write_run(tmp, "late", dataset, STANDARD_OFFSETS, segs), dataset))
    assert clips["c1"]["asr_errors"] == 6                              # 2 trên 8 từ đúng
    assert clips["c2"]["asr_errors"] == 6                              # đoạn c2 không có câu: xóa hết 6 từ


def test_a_sentence_outside_every_window_is_ignored_and_counted_in_unassigned_segments(world):
    # B-004 (Q11): trước 1.2.0 đây là một dòng cảnh báo ra stderr; nay là trường run_score.unassigned_segments.
    stack, dataset, tmp = world
    segs = [Seg(1, 1100, 3000, final="hòa bình là mục tiêu của chúng ta"), Seg(2, 4200, 4500, final="câu lạc")]
    score = score_of(stack, write_run(tmp, "stray", dataset, STANDARD_OFFSETS, segs), dataset)
    assert clip_map(score)["c1"]["asr_errors"] == 0
    assert sum(c["subtitles_generated"] for c in score["clip_scores"]) == 1
    assert score["unassigned_segments"] == 1
    assert stack.notifier.notes == []


def test_subtitles_generated_counts_distinct_segments_with_text_in_a_silent_clip(world):
    stack, dataset, tmp = world
    segs = [Seg(1, 19100, 19500, final="ừ", partials=[(1, "ừ", 50.0)]), Seg(2, 20000, 20500, final="  ", partials=[(1, " ", 50.0)]),
            Seg(3, 21000, 21500, final=None, partials=[(1, "hm", 50.0)])]
    clips = clip_map(score_of(stack, write_run(tmp, "silent", dataset, STANDARD_OFFSETS, segs), dataset))
    assert clips["c5"]["subtitles_generated"] == 2                     # câu 2 chỉ có khoảng trắng: không tính
    assert (clips["c5"]["ref_words"], clips["c5"]["asr_errors"]) == (0, 0)


def test_hallucination_in_the_silence_clip_is_counted(world):
    stack, dataset, tmp = world
    score = score_of(stack, build_standard_run(tmp, "halluc", dataset, hallucinate_in_silence=True), dataset)
    assert clip_map(score)["c5"]["subtitles_generated"] == 1
    assert sum(c["subtitles_generated"] for c in score["clip_scores"]) == 5


# ---------------------------------------------------------------- S2: cần chữ
def test_a_run_without_text_is_422(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "notext", dataset)
    log = run / "log_events.jsonl"
    rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        row["text"] = None
    log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert (label, body["code"], body["message"]) == (422, "ERR_DATASET_INVALID", "run has no text (log_text was off)")


# ---------------------------------------------------------------- M1: độ trễ
def latency_world(world):
    stack, dataset, tmp = world
    segs = [
        Seg(1, 1100, 3050, final="a", partials=[(1, "a", 200.0), (2, "a b", 250.0)], finalize_ms=120.0, decode_ms=60.0,
            speech_len_ms=2000.0, translation="x", translate_ms=30.0, sent_delay_ms=25.0),
        Seg(2, 5100, 8050, final="b", partials=[(1, "b", 400.0)], finalize_ms=300.0, decode_ms=150.0, speech_len_ms=3000.0,
            translation="y", translate_ms=70.0, sent_delay_ms=100.0),
        Seg(3, 10100, 12550, final="c", partials=[(2, "c", 900.0)], finalize_ms=200.0, decode_ms=None, speech_len_ms=2500.0,
            translation=None, sent_delay_ms=None),
    ]
    run = write_run(tmp, "latency", dataset, STANDARD_OFFSETS, segs)
    return score_of(stack, run, dataset)["latency"]


def test_first_text_uses_only_the_first_update_of_each_sentence(world):
    latency = latency_world(world)["first_text_ms"]
    assert latency == {"median": 300.0, "p95": 400.0, "sample_count": 2}      # 200 và 400; 250 và 900 (cập nhật thứ hai, không có lần đầu) không tính


def test_finalize_is_the_final_emitted_value(world):
    latency = latency_world(world)["finalize_ms"]
    assert latency == {"median": 200.0, "p95": 300.0, "sample_count": 3}


def test_translation_ms_is_the_message_gap_on_the_monotonic_clock_plus_the_finalize_value(world):
    latency = latency_world(world)["translation_ms"]
    # câu 1: mono(message_sent) - mono(final_emitted) + final.value_ms = 25 + 120; câu 2: 100 + 300; câu 3 không có bản dịch
    assert latency == {"median": 272.5, "p95": 400.0, "sample_count": 2}


def test_translate_only_and_rtf(world):
    latency = latency_world(world)
    assert latency["translate_only_ms"] == {"median": 50.0, "p95": 70.0, "sample_count": 2}
    assert latency["asr_rtf_median"] == pytest.approx(0.04)                      # 60/2000 và 150/3000 = 0,03 và 0,05; trung vị 0,04


def test_latency_percentiles_use_the_nearest_rank_p95(world):
    stack, dataset, tmp = world
    segs = [Seg(i, 1100, 3050, final="a", finalize_ms=float(i * 10), decode_ms=None) for i in range(1, 21)]
    run = write_run(tmp, "p95", dataset, STANDARD_OFFSETS, segs)
    stat = score_of(stack, run, dataset)["latency"]["finalize_ms"]
    assert stat["sample_count"] == 20 and stat["p95"] == 190.0 and stat["median"] == 105.0


def test_empty_samples_are_zero(world):
    stack, dataset, tmp = world
    run = write_run(tmp, "empty", dataset, STANDARD_OFFSETS, [])
    score = score_of(stack, run, dataset)
    assert score["latency"]["first_text_ms"] == {"median": 0.0, "p95": 0.0, "sample_count": 0}
    assert score["latency"]["asr_rtf_median"] == 0.0
    assert score["flicker_ratio"] == 0.0 and score["mean_revisions_per_segment"] == 0.0
    assert score["reading_speed_over_limit_ratio"] is None


def test_ui_rendered_events_are_ignored_when_the_run_has_no_ui_client(world):
    # B-004 (Q9): trước 1.2.0 gặp ui_rendered là ValueError; nay bỏ qua và giữ nguyên mốc trong engine (bảng M của B-003).
    stack, dataset, tmp = world
    extra = [event("ui_rendered", "ui", 1.0, segment_id=1, peer_wall_ms=5, client_id="c", count=1)]
    plain = score_of(stack, write_run(tmp, "plain", dataset, STANDARD_OFFSETS, [Seg(1, 1100, 3050)]), dataset)
    with_ui = score_of(stack, write_run(tmp, "ui", dataset, STANDARD_OFFSETS, [Seg(1, 1100, 3050)], extra_events=extra), dataset)
    assert with_ui["latency"] == plain["latency"]


# ---------------------------------------------------------------- M3: tài nguyên
def test_resources_p95_is_nearest_rank_peak_and_last(world):
    stack, dataset, tmp = world
    samples = [(float(i * 5), 100.0 + i) for i in range(1, 21)]
    samples[7] = (7.0, 900.0)
    run = write_run(tmp, "res", dataset, STANDARD_OFFSETS, [], samples=samples)
    resources = score_of(stack, run, dataset)["resources"]
    assert resources == {"cpu_p95_percent": 95.0, "rss_peak_mb": 900.0, "rss_last_mb": 120.0}


def test_no_resource_samples_gives_zeros(world):
    stack, dataset, tmp = world
    run = write_run(tmp, "nores", dataset, STANDARD_OFFSETS, [], samples=[])
    assert score_of(stack, run, dataset)["resources"] == {"cpu_p95_percent": 0.0, "rss_peak_mb": 0.0, "rss_last_mb": 0.0}


# ---------------------------------------------------------------- M4, M5
def test_flicker_ratio_and_revisions_per_segment(world):
    stack, dataset, tmp = world
    segs = [
        Seg(1, 1100, 3050, final="tôi đến trường", partials=[(1, "tôi", 1.0), (2, "tôi đi", 1.0), (3, "tôi đến", 1.0)]),
        Seg(2, 5100, 8050, final="một hai ba bốn năm"),                           # không có chữ tạm
    ]
    score = score_of(stack, write_run(tmp, "flicker", dataset, STANDARD_OFFSETS, segs), dataset)
    assert score["flicker_ratio"] == pytest.approx(1 / 8)                        # 1 từ sửa / (3 + 5 từ chốt)
    assert score["mean_revisions_per_segment"] == 1.0                            # chỉ tính câu có chữ tạm


def test_placeholders_chunks_and_reading_speed(world):
    stack, dataset, tmp = world
    segs = [
        Seg(1, 1000, 2000, final="mười ký tự"),                                  # 10 ký tự / 1 s: không vượt 17
        Seg(2, 5000, 6000, final="x" * 40),                                      # 40 ký tự / 1 s: vượt
        Seg(3, 10000, 12000, final="y" * 40, partials=[(1, "y", 1.0)]),          # 20 ký tự / s: vượt (chữ tạm cho điểm bắt đầu)
        Seg(4, 14500, 16500, final="z" * 30),                                    # 15 ký tự / s: không vượt
    ]
    extra = [event("placeholder_broken", "mt", 5.0, segment_id=1, count=2), event("placeholder_broken", "mt", 6.0, segment_id=2, count=3)]
    run = write_run(tmp, "misc", dataset, STANDARD_OFFSETS, segs, extra_events=extra, chunks_dropped=7)
    score = score_of(stack, run, dataset)
    assert score["placeholders_broken"] == 5 and score["chunks_dropped"] == 7
    assert score["reading_speed_over_limit_ratio"] == 0.5


def test_reading_speed_limit_depends_on_the_language_and_is_null_when_unknown(world):
    stack, dataset, tmp = world
    segs = [Seg(1, 1000, 2000, final="x" * 18)]                                  # 18 ký tự/s: vượt 17 (vi), không vượt 20 (en)
    assert score_of(stack, write_run(tmp, "vi", dataset, STANDARD_OFFSETS, segs), dataset)["reading_speed_over_limit_ratio"] == 1.0
    en = write_run(tmp, "en", dataset, STANDARD_OFFSETS, segs, direction=("en", "vi"))
    assert score_of(stack, en, dataset)["reading_speed_over_limit_ratio"] == 0.0
    fr = write_run(tmp, "fr", dataset, STANDARD_OFFSETS, segs, direction=("fr", "vi"))
    assert score_of(stack, fr, dataset)["reading_speed_over_limit_ratio"] is None


# ---------------------------------------------------------------- M6: lỗi
def test_missing_run_or_dataset_is_404(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "ok", dataset)
    label, body = stack.router.score_in_process({"run_dir": str(tmp / "nope"), "dataset_dir": str(dataset)})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(tmp / "nope")})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")


def test_missing_log_file_is_404(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "nolog", dataset)
    (run / "log_events.jsonl").unlink()
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")


def test_dataset_id_mismatch_is_422(world):
    stack, dataset, tmp = world
    run = write_run(tmp, "other", dataset, STANDARD_OFFSETS, [], dataset_id="another-set")
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert (label, body["code"], body["details"]) == (422, "ERR_DATASET_INVALID", "dataset_id")


def test_clip_offset_with_an_unknown_clip_is_422(world):
    stack, dataset, tmp = world
    run = write_run(tmp, "unknownclip", dataset, STANDARD_OFFSETS + [("ghost", 30000, 31000)], [])
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert (label, body["code"], body["details"]) == (422, "ERR_DATASET_INVALID", "ghost")


def test_a_bad_log_line_or_dataset_manifest_is_422(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "badlog", dataset)
    with open(run / "log_events.jsonl", "a", encoding="utf-8") as handle:
        handle.write("not json\n")
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert (label, body["code"]) == (422, "ERR_DATASET_INVALID") and "log_events.jsonl" in body["details"]
    (dataset / "dataset_manifest.json").write_text("{}", encoding="utf-8")
    good = build_standard_run(tmp, "badmanifest", dataset)
    label, body = stack.router.score_in_process({"run_dir": str(good), "dataset_dir": str(dataset)})
    assert (label, body["code"]) == (422, "ERR_DATASET_INVALID")


def test_log_path_outside_the_run_directory_is_refused(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "escape", dataset)
    manifest = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    manifest["log_events_path"] = "../synthetic_run_ok/log_events.jsonl"
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    label, body = stack.router.score_in_process({"run_dir": str(run), "dataset_dir": str(dataset)})
    assert (label, body["code"]) == (422, "ERR_DATASET_INVALID")


@pytest.mark.parametrize("query", [
    None, [], {}, {"run_dir": "a"}, {"run_dir": "a", "dataset_dir": "b", "extra": 1}, {"run_dir": "", "dataset_dir": "b"},
    {"run_dir": 1, "dataset_dir": "b"},
])
def test_wrong_shaped_query_is_a_value_error(world, query):
    stack, _, _ = world
    with pytest.raises(ValueError):
        stack.router.score_in_process(query)


def test_scoring_writes_nothing(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "readonly", dataset)
    before = sorted((p.relative_to(tmp).as_posix(), p.stat().st_size) for p in tmp.rglob("*") if p.is_file())
    score_of(stack, run, dataset)
    after = sorted((p.relative_to(tmp).as_posix(), p.stat().st_size) for p in tmp.rglob("*") if p.is_file())
    assert before == after


def test_scoring_is_repeatable(world):
    stack, dataset, tmp = world
    run = build_standard_run(tmp, "repeat", dataset)
    assert score_of(stack, run, dataset) == score_of(stack, run, dataset)


def test_dataset_clip_entry_helper_matches_contract_keys():
    from workflows.score_run.entities import ScoreRunConfig  # noqa: F401  (đảm bảo import không nạp thư viện nặng)
    assert len(clip_entry("x")) == 12
