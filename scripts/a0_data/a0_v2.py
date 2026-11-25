"""S-020c: dựng bộ lời nói dài -v2 từ câu thật đã cắt lặng đầu/cuối bằng Silero VAD. KHÔNG in chữ tham chiếu: chỉ số đếm.

Bộ cũ giữ nguyên. Không import torch. Bộ v5test-*: chỉ dựng, không mở chữ, không đo.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a0_build as b  # noqa: E402


def vad_spans(x: np.ndarray, cfg: dict) -> list[tuple[int, int]]:
    """Các đoạn tiếng nói (mẫu bắt đầu, mẫu kết thúc) do Silero VAD (sherpa-onnx) tìm ra."""
    import sherpa_onnx
    c = sherpa_onnx.VadModelConfig()
    c.silero_vad.model = cfg["vad_model"]
    c.silero_vad.threshold = cfg["vad_threshold"]
    c.silero_vad.min_silence_duration = cfg["vad_min_silence_s"]
    c.silero_vad.min_speech_duration = cfg["vad_min_speech_s"]
    c.silero_vad.window_size = cfg["vad_window"]
    c.sample_rate = cfg["sample_rate"]
    det = sherpa_onnx.VoiceActivityDetector(c, buffer_size_in_seconds=len(x) / cfg["sample_rate"] + 5)
    w = cfg["vad_window"]
    for s in range(0, len(x) - w + 1, w):
        det.accept_waveform(x[s:s + w])
    det.flush()
    spans = []
    while not det.empty():
        seg = det.front
        spans.append((seg.start, seg.start + len(seg.samples)))
        det.pop()
    return spans


def refine_edges(x: np.ndarray, s: int, e: int, cfg: dict) -> tuple[int, int]:
    """Siết mép của đoạn VAD theo năng lượng: khung 20 ms có RMS >= refine_frac * đỉnh khung của đoạn. VAD để lại đuôi rất nhỏ
    (dưới 5 % đỉnh) ở hai đầu; phép đo của audit dùng đúng ngưỡng này nên mép tiếng nói phải khớp với nó."""
    fr = int(cfg["sample_rate"] * cfg["measure_frame_ms"] / 1000)
    n = (e - s) // fr
    if n < 1:
        return s, e
    rms = np.sqrt(np.mean(x[s:s + n * fr].reshape(n, fr) ** 2, axis=1))
    idx = np.flatnonzero(rms >= cfg["measure_threshold_frac"] * rms.max())
    s2, e2 = s + int(idx[0]) * fr, s + (int(idx[-1]) + 1) * fr
    ext = int(cfg.get("edge_extend_ms", 0) * cfg["sample_rate"] / 1000)
    if ext:  # S-020d: VAD hay cắt sớm hơn chỗ năng lượng thật sự tắt; mở rộng ra ngoài chừng nào khung còn >= ngưỡng (tối đa ext)
        thr = cfg["measure_threshold_frac"] * rms.max()

        def active(a: int) -> bool:
            return 0 <= a and a + fr <= len(x) and float(np.sqrt(np.mean(x[a:a + fr] ** 2))) >= thr

        lim = ext
        while lim > 0 and active(e2):
            e2 += fr
            lim -= fr
        lim = ext
        while lim > 0 and active(s2 - fr):
            s2 -= fr
            lim -= fr
    return s2, e2


def trim_speech(x: np.ndarray, cfg: dict, spans_fn=vad_spans) -> dict | None:
    """Cắt lặng đầu và cuối, giữ pad_ms mỗi đầu. None khi VAD không thấy tiếng.
    core = từ pad trước tiếng nói đến pad sau tiếng nói; cut = phần lặng đã cắt (đầu + cuối)."""
    spans = spans_fn(x, cfg)
    if not spans:
        return None
    pad = round(cfg["sample_rate"] * cfg["pad_ms"] / 1000)
    s, e = spans[0][0], spans[-1][1]
    s, e = refine_edges(x, s, e, cfg)
    a, z = max(0, s - pad), min(len(x), e + pad)
    fr = int(cfg["sample_rate"] * cfg["measure_frame_ms"] / 1000)
    core = x[a:z]
    cut = np.concatenate([x[:a], x[z:]])
    gain = None
    if cfg.get("norm_target_dbfs") is not None:  # S-020d: chuẩn hóa mức từng câu sau khi cắt lặng
        core, cut, gain = normalise_level(core, cut, cfg)
    m = len(core) // fr
    peak = float(np.sqrt(np.mean(core[:m * fr].reshape(m, fr) ** 2, axis=1)).max()) if m else 0.0
    out = {"core": core, "cut": cut, "lead": s - a, "tail": z - e, "peak_rms": peak,
           "speech_ms": round((e - s) * 1000 / cfg["sample_rate"])}
    if gain is not None:
        out["gain"] = gain
        out["speech_rms"] = speech_rms(core, cfg)
    return out


def speech_rms(core: np.ndarray, cfg: dict) -> float:
    """RMS của phần có tiếng: các khung 20 ms có RMS >= measure_threshold_frac * đỉnh khung của câu."""
    fr = int(cfg["sample_rate"] * cfg["measure_frame_ms"] / 1000)
    m = len(core) // fr
    if not m:
        return 0.0
    f = core[:m * fr].reshape(m, fr).astype(np.float64)
    rms = np.sqrt(np.mean(f ** 2, axis=1))
    act = rms >= cfg["measure_threshold_frac"] * rms.max()
    return float(np.sqrt(np.mean(f[act] ** 2))) if act.any() else 0.0


def normalise_level(core: np.ndarray, cut: np.ndarray, cfg: dict) -> tuple[np.ndarray, np.ndarray, float]:
    """Đưa RMS phần có tiếng về norm_target_dbfs; đỉnh mẫu <= norm_peak_limit_dbfs (chạm giới hạn thì hạ cả câu, không cắt méo).
    Phần lặng đã cắt (nguồn tạp âm) nhân cùng hệ số để giữ tỉ lệ tiếng/nền gốc."""
    r = speech_rms(core, cfg)
    pk = float(np.abs(core).max()) if len(core) else 0.0
    if r <= 0 or pk <= 0:
        return core, cut, 1.0
    gain = min(10 ** (cfg["norm_target_dbfs"] / 20) / r, 10 ** (cfg["norm_peak_limit_dbfs"] / 20) / pk)
    return (core * gain).astype(np.float32), (cut * gain).astype(np.float32), float(gain)


def make_noise_v2(cut: np.ndarray, n: int, cfg: dict, rng: np.random.Generator) -> tuple[np.ndarray, str]:
    """Tạp âm từ chính phần lặng đã cắt (cửa sổ vừa độ dài nếu ngắn); dưới 2 khung thì tổng hợp."""
    sr = cfg["sample_rate"]
    ms = int(len(cut) * 1000 / sr)
    if ms < 2 * cfg["noise_frame_ms"]:
        return rng.normal(0.0, cfg["noise_fallback_rms"], n), "synthetic"
    return b.make_noise(cut, n, sr, dict(cfg, noise_window_ms=min(cfg["noise_window_ms"], ms)), rng)


def render_clip_v2(plan: dict, trimmed: dict[str, dict], cfg: dict, np_rng: np.random.Generator) -> tuple[np.ndarray, dict]:
    """Lặng thật giữa hai câu = gap_ms: chèn gap_ms - (đệm đuôi câu trước + đệm đầu câu sau).
    start_ms/end_ms là mép đoạn đã cắt (kể cả đệm); position_ms = chỗ hết tiếng nói của câu trước;
    next_start_ms = chỗ bắt đầu tiếng nói của câu sau."""
    sr = cfg["sample_rate"]
    fade = int(sr * cfg["noise_fade_ms"] / 1000)
    out, utts, pos, speech = [], [], 0, []
    for i, it in enumerate(plan["items"]):
        t = trimmed[it["key"]]
        gap_ms, src = 0, None
        if i:
            prev = trimmed[plan["items"][i - 1]["key"]]
            gap_ms = plan["gaps_ms"][i - 1]
            n = round(sr * gap_ms / 1000) - t["lead"] - prev["tail"]
            if n < 0:
                raise ValueError("gap shorter than pads")
            noise, src = make_noise_v2(prev["cut"], n, cfg, np_rng)
            cap = cfg["noise_cap_frac"] * cfg["measure_threshold_frac"] * min(prev["peak_rms"], t["peak_rms"])
            r = float(np.sqrt(np.mean(noise ** 2))) if len(noise) else 0.0
            if cfg.get("noise_below_speech_db") is not None and "speech_rms" in prev:  # S-020d: nền thấp hơn tiếng nói >= N dB
                cap = min(cap if cap > 0 else 1e9, 10 ** (-cfg["noise_below_speech_db"] / 20) * min(prev["speech_rms"], t["speech_rms"]))
            if r > cap > 0:  # tạp âm nền nhẹ: dưới ngưỡng "có tiếng" của phép đo, vẫn nghe được là nền
                noise = noise * (cap / r)
            f = min(fade, n // 2)
            if f:
                ramp = np.linspace(0, 1, f)
                noise[:f] *= ramp
                noise[-f:] *= ramp[::-1]
            out.append(noise)
            pos += n
        start = pos
        out.append(t["core"])
        speech.append((start + t["lead"], start + len(t["core"]) - t["tail"]))
        pos += len(t["core"])
        utts.append({"index": i, "source_id": it["sid"], "source_key": it["key"], "start_ms": round(start * 1000 / sr),
                     "end_ms": round(pos * 1000 / sr), "gap_before_ms": gap_ms, "noise_source": src, "reference_text": it["text"]})

    def ms(v: int) -> int:
        return round(v * 1000 / sr)

    bounds = [{"after_utterance": i, "position_ms": ms(speech[i][1]), "gap_ms": ms(speech[i + 1][0]) - ms(speech[i][1]),
               "next_start_ms": ms(speech[i + 1][0]), "from_source_id": utts[i]["source_id"],
               "to_source_id": utts[i + 1]["source_id"]} for i in range(len(utts) - 1)]
    detail = {"utterances": utts, "boundaries": bounds}
    if all("gain" in trimmed[it["key"]] for it in plan["items"]):  # S-020d: hệ số khuếch đại từng câu (tuyến tính), ghi ra tệp riêng
        detail["_gains"] = [{"source_key": it["key"], "gain": trimmed[it["key"]]["gain"]} for it in plan["items"]]
    return np.concatenate(out), detail


def trim_all(audio: dict[str, np.ndarray], cfg: dict) -> tuple[dict[str, dict], dict]:
    """Cắt mọi câu ứng viên; bỏ câu thiếu tiếng hoặc ngắn hơn min_sentence_ms; dừng nếu bỏ quá max_drop_frac."""
    kept, dropped = {}, {"no_speech": 0, "too_short": 0}
    for k, x in audio.items():
        t = trim_speech(x, cfg)
        if t is None:
            dropped["no_speech"] += 1
        elif t["speech_ms"] < cfg["min_sentence_ms"]:
            dropped["too_short"] += 1
        else:
            kept[k] = t
    n = len(audio)
    frac = (n - len(kept)) / max(n, 1)
    if frac > cfg["max_drop_frac"]:
        raise SystemExit(f"STOP: dropped {frac:.1%} of sentences (> {cfg['max_drop_frac']:.0%})")
    return kept, {"candidates": n, "kept": len(kept), "dropped": dropped, "drop_frac": round(frac, 4)}


def _plan_cfg(cfg: dict) -> dict:
    return dict(cfg, max_clip_s=cfg["max_clip_s"] - 1)  # chừa chỗ cho đệm ở hai đầu clip


def _specs(plans, trimmed, cfg, np_rng, name_fn, speaker_fn, split, lang, extra_fn):
    specs = []
    for i, p in enumerate(plans, 1):
        x, detail = render_clip_v2(p, trimmed, cfg, np_rng)
        gains = detail.pop("_gains", None)
        specs.append({"clip_id": name_fn(i, p), "speaker_id": speaker_fn(p), "split": split, "language": lang, "samples": x,
                      "gains": gains, "detail": {**extra_fn(p), **detail}})
    return specs


def write_gains(out: Path, specs) -> None:
    if any(s.get("gains") for s in specs):
        import json
        (out / "gains.json").write_text(json.dumps({s["clip_id"]: s["gains"] for s in specs}, indent=1), encoding="utf-8")


def _noise_counts(specs) -> dict:
    c: dict = {}
    for s in specs:
        for u in s["detail"]["utterances"]:
            c[str(u["noise_source"])] = c.get(str(u["noise_source"]), 0) + 1
    return c


def build_fleurs_v2(cfg: dict, lang_cfg: dict, split: str, dataset_id: str | None = None, extra_out=None) -> dict:
    root = Path(cfg["public_root"]) / lang_cfg["dir"] / "data" / lang_cfg["cfg"]
    fsplit = cfg["splits"][split]
    rows = b.read_tsv(root / f"{fsplit}.tsv")
    did = dataset_id or f"v5{split}-{lang_cfg['lang']}-longform{cfg['v2_suffix']}"
    out = Path(cfg["datasets_root"]) / did
    if (out / cfg["manifest_name"]).exists():
        raise SystemExit("STOP: output already exists")
    raw = b.read_tar_members(root / "audio" / f"{fsplit}.tar.gz", {r["key"] for r in rows})
    audio = {k: b.load_wav16k(io.BytesIO(v), cfg["sample_rate"]) for k, v in raw.items()}
    del raw
    trimmed, tstats = trim_all(audio, cfg)
    del audio
    items = [dict(r, dur_ms=trimmed[r["key"]]["speech_ms"]) for r in rows if r["key"] in trimmed]
    genders = sorted({r["group"] for r in rows})
    plans = b.plan_clips(items, b.make_rng(cfg["seed"], lang_cfg["lang"], split), cfg["clips_per_set"], _plan_cfg(cfg), genders)
    np_rng = np.random.default_rng(int(hashlib.sha256(f"{cfg['seed']}|{lang_cfg['lang']}|{split}|v2".encode()).hexdigest()[:8], 16))
    specs = _specs(plans, trimmed, cfg, np_rng, lambda i, p: f"{lang_cfg['lang']}-{split}-{i:03d}", lambda p: "fleurs-" + p["group"].lower(),
                   cfg["split_in_manifest"][split], lang_cfg["lang"], lambda p: {"gender": p["group"]})
    b.write_dataset(out, did, cfg, cfg["consent_ref_fleurs"], cfg["label_fleurs"] + "; đã cắt lặng đầu/cuối từng câu bằng VAD, đệm 50 ms", specs,
                    {"seed": cfg["seed"], "source": f"google/fleurs {lang_cfg['cfg']} {fsplit}", "speaker_overlap": "không kiểm được (FLEURS không có mã người nói)"})
    write_gains(out, specs)
    if extra_out:  # S-028: tep phu (vd. dap an FLORES) ghi cung thu muc bo
        extra_out(out, specs)
    return {"dataset": did, **tstats, "clips": len(plans), "short_of": cfg["clips_per_set"] - len(plans), "noise_sources": _noise_counts(specs)}


def build_l2_v2(cfg: dict) -> dict:
    excluded = b.t7_stems(Path(cfg["t7_manifest"]))
    did = cfg["l2_dataset_id"] + cfg["v2_suffix"]
    out = Path(cfg["datasets_root"]) / did
    if (out / cfg["manifest_name"]).exists():
        raise SystemExit("STOP: output already exists")
    specs, stats = [], {"dataset": did, "per_speaker": {}}
    np_rng = np.random.default_rng(int(hashlib.sha256(f"{cfg['seed']}|l2|v2".encode()).hexdigest()[:8], 16))
    for spk in cfg["l2_speakers"]:
        items = b.l2_items(cfg, spk, excluded)
        audio = {it["key"]: b.load_wav16k(str(it["wav"]), cfg["sample_rate"]) for it in items}
        trimmed, tstats = trim_all(audio, cfg)
        keep = [dict(it, dur_ms=trimmed[it["key"]]["speech_ms"], text=it["txt"].read_text(encoding="utf-8").strip()) for it in items if it["key"] in trimmed]
        plans = b.plan_clips(keep, b.make_rng(cfg["seed"], "l2", spk), cfg["l2_clips_per_speaker"], _plan_cfg(cfg), [spk])
        stats["per_speaker"][spk] = {**tstats, "clips": len(plans)}
        specs += _specs(plans, trimmed, cfg, np_rng, lambda i, p, spk=spk: f"en-l2vi-dev-{spk.lower()}-{i:02d}", lambda p: p["group"].lower(),
                        cfg["split_in_manifest"]["dev"], cfg["l2_language"], lambda p: {"gender": None})
    b.write_dataset(out, did, cfg, cfg["consent_ref_l2"], cfg["label_l2"] + "; đã cắt lặng đầu/cuối từng câu bằng VAD, đệm 50 ms", specs,
                    {"seed": cfg["seed"], "source": "L2-ARCTIC v5.0 (4 người nói tiếng Việt, câu ngoài t7)",
                     "speaker_overlap": "cùng người nói trong mỗi đoạn; 4 người đều có trong t7 test nên không có test mới"})
    write_gains(out, specs)
    stats["clips"] = len(specs)
    stats["noise_sources"] = _noise_counts(specs)
    return stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="fleurs:<lang>:<dev|test> hoặc l2")
    a = ap.parse_args(argv)
    cfg = b.load_config()
    jobs = [("fleurs", lc, s) for lc in cfg["fleurs_langs"] if not lc.get("chk") for s in ("dev", "test")] + [("l2", None, None)]
    for kind, lc, s in jobs:
        tag = "l2" if kind == "l2" else f"fleurs:{lc['lang']}:{s}"
        if a.only and a.only != tag:
            continue
        print(tag, build_l2_v2(cfg) if kind == "l2" else build_fleurs_v2(cfg, lc, s), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
