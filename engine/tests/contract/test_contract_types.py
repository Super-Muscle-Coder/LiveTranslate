import pytest

from contract_types import object_keys, object_keys_of, split_top_level

LOG_EVENT_KEYS = [
    "v", "wall_ms", "mono_ms", "session_id", "segment_id", "stage", "event", "stream_ms",
    "value_ms", "count", "text", "detail", "peer_wall_ms", "clock_offset_ms", "client_id",
]


def test_log_event_has_15_keys_in_contract_order():
    assert object_keys("log_event") == LOG_EVENT_KEYS


def test_dataset_clip_keys():
    assert object_keys("dataset_clip") == [
        "clip_id", "speaker_id", "split", "language", "audio_file", "duration_ms",
        "reference_text", "reference_translation", "translation_target_lang", "terms",
        "expect_silence", "mic_label",
    ]


def test_pack_manifest_keys():
    assert object_keys("pack_manifest") == [
        "manifest_version", "pack_id", "version", "kind", "languages", "directions",
        "engine_type", "commit_mode", "needs_punctuation", "min_tier", "recommended_threads",
        "min_engine_version", "files", "license", "glossary_file",
    ]


def test_session_summary_keys():
    assert object_keys("session_summary") == [
        "session_id", "ended_reason", "error_code", "audio_duration_ms", "final_segment_count",
        "translated_segment_count", "chunks_dropped", "log_path",
    ]


def test_nested_object_does_not_leak_keys():
    assert object_keys("machine_profile") == [
        "tier", "tier_source", "tuning", "measurements", "advice", "calibrated_wall_ms", "pack_fingerprint",
    ]


def test_error_body_keys_from_api_contract():
    from contract_types import load_api_contract

    assert object_keys_of(load_api_contract()["clause_a_common"]["error_body"]) == ["code", "message", "details"]


def test_quoted_union_with_comma_and_pipe():
    assert object_keys_of("object { a: 'x,y' | 'z', b: list[object { c: integer, d: integer }], e: integer|null }") == ["a", "b", "e"]


def test_split_top_level_rejects_unbalanced():
    with pytest.raises(ValueError):
        split_top_level("a, [b", ",")
