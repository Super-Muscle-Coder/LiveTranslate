"""S-020d: chuẩn hóa mức từng câu; nền thấp hơn tiếng >= 40 dB; phép kiểm chỉ dùng boundaries."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import a0_build as b  # noqa: E402
import a0_v2 as v  # noqa: E402
import a0_v3 as v3  # noqa: E402
import a0_measure_v3 as m3  # noqa: E402

CFG = v3.v3_config(b.load_config())
SR = CFG["sample_rate"]


def tone(lead_ms, speech_ms, tail_ms, amp):
    n = lambda ms: round(SR * ms / 1000)
    t = np.arange(n(speech_ms)) / SR
    return np.concatenate([np.zeros(n(lead_ms)), amp * np.cos(2 * np.pi * 220 * t), np.zeros(n(tail_ms))]).astype(np.float32)


def trim(x, cfg=CFG):
    return v.trim_speech(x, cfg, spans_fn=lambda a, c: [(int(np.flatnonzero(np.abs(a) > 0)[0]), int(np.flatnonzero(np.abs(a) > 0)[-1]) + 1)])


def db(r):
    return 20 * np.log10(r)


def test_loud_and_quiet_sentences_reach_same_rms():
    for amp in (0.004, 0.05, 0.3):
        t = trim(tone(500, 1500, 500, amp))
        assert abs(db(v.speech_rms(t["core"], CFG)) - CFG["norm_target_dbfs"]) < 0.3 or np.abs(t["core"]).max() >= 10 ** (CFG["norm_peak_limit_dbfs"] / 20) - 1e-3


def test_peak_limit_lowers_whole_sentence_without_clipping():
    x = tone(500, 1500, 500, 0.01)
    x[SR] = 0.9  # một mẫu đỉnh rất cao: RMS nhỏ nhưng đỉnh chạm giới hạn
    t = trim(x)
    assert np.abs(t["core"]).max() <= 10 ** (CFG["norm_peak_limit_dbfs"] / 20) + 1e-4
    assert db(v.speech_rms(t["core"], CFG)) < CFG["norm_target_dbfs"] - 3  # bị hạ, không đạt mức mục tiêu
    assert t["gain"] > 0
    assert np.count_nonzero(np.abs(t["core"]) >= np.abs(t["core"]).max() - 1e-6) == 1


def test_noise_floor_40db_below_speech_and_gain_recorded():
    items = [{"key": f"k{i}", "sid": f"s{i}", "text": "t"} for i in range(2)]
    trimmed = {"k0": trim(tone(500, 1500, 500, 0.3)), "k1": trim(tone(500, 1500, 500, 0.004))}
    for k in trimmed:  # nguồn tạp âm ồn tương đối: 3 % biên độ
        trimmed[k]["cut"] = (np.random.default_rng(3).normal(0, 0.03, SR) * trimmed[k]["gain"]).astype(np.float32)
    x, d = v.render_clip_v2({"items": items, "gaps_ms": [600]}, trimmed, CFG, np.random.default_rng(1))
    bd = d["boundaries"][0]
    seg = x[round(bd["position_ms"] * SR / 1000):round(bd["next_start_ms"] * SR / 1000)]
    speech = min(v.speech_rms(trimmed[k]["core"], CFG) for k in trimmed)
    assert db(np.sqrt(np.mean(seg ** 2)) / speech) <= -40 + 0.5
    assert [g["source_key"] for g in d["_gains"]] == ["k0", "k1"] and all(g["gain"] > 0 for g in d["_gains"])


def test_v2_behaviour_unchanged_without_norm_keys():
    plain = b.load_config()
    t = v.trim_speech(tone(500, 1500, 500, 0.3), plain, spans_fn=lambda a, c: [(int(500 * SR / 1000), int(2000 * SR / 1000))])
    assert "gain" not in t and np.abs(t["core"]).max() > 0.29


def test_measure_uses_per_sentence_threshold_and_only_boundaries():
    # câu 1 to, câu 2 nhỏ 30 dB: ngưỡng theo từng câu vẫn thấy lặng đúng 600 ms
    a, c = tone(0, 1500, 0, 0.3), tone(0, 1500, 0, 0.3 / 31.6)
    x = np.concatenate([a, np.zeros(round(SR * 0.6), dtype=np.float32), c])
    bd = [{"after_utterance": 0, "position_ms": 1500, "gap_ms": 600, "next_start_ms": 2100}]
    r = m3.boundary_silences_ms(x, SR, bd, CFG)[0]
    assert abs(r - 600) <= 100
    # ngưỡng theo đỉnh toàn clip sẽ coi cả câu nhỏ là lặng -> sai (phép cắn)
    thr = CFG["measure_threshold_frac"] * 0.3 / 1.414
    e = np.sqrt(np.mean(x[:len(x) // 320 * 320].reshape(-1, 320) ** 2, axis=1))
    assert (e[105:] < thr).all()


def test_edge_extension_covers_energy_tail_missed_by_vad():
    # VAD (giả) kết thúc sớm 100 ms; phần đuôi còn to hơn 5 % đỉnh. Có mở rộng: đuôi nằm trong lõi, không rơi vào khoảng lặng.
    x = tone(500, 1500, 500, 0.3)
    end = round(SR * 2.0)
    early = lambda a, c: [(round(SR * 0.5), end - round(SR * 0.1))]
    t = v.trim_speech(x, CFG, spans_fn=early)
    off = v.trim_speech(x, dict(CFG, edge_extend_ms=0), spans_fn=early)
    assert t["tail"] == round(SR * CFG["pad_ms"] / 1000)
    loud = np.abs(x) > 0.01
    assert t["speech_ms"] > off["speech_ms"] + 60  # mở rộng lấy lại đuôi
    assert not np.any(np.abs(t["core"][len(t["core"]) - t["tail"]:]) > 0.01) and loud.sum() > 0
