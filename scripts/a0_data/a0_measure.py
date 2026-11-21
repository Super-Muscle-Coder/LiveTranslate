"""S-020c: phép đo của audit trên bộ dev. Lặng thật quanh mỗi ranh giới đo bằng năng lượng (ngưỡng 5 % đỉnh, khung 20 ms).
Chỉ mở bộ v5dev-*. Không in chữ."""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a0_build as b  # noqa: E402


def real_silences_ms(x: np.ndarray, sr: int, bounds: list[dict], cfg: dict, utts: list[dict] | None = None, per_sentence: bool = False) -> list[float]:
    """Với mỗi ranh giới: lặng thật liên tục quanh điểm giữa khoảng lặng ghi trong đáp án (từ khung có tiếng gần nhất bên trái đến bên phải)."""
    fr = int(sr * cfg["measure_frame_ms"] / 1000)
    n = len(x) // fr
    e = np.sqrt(np.mean(x[:n * fr].reshape(n, fr) ** 2, axis=1))
    active_clip = e >= cfg["measure_threshold_frac"] * e.max()
    out = []
    for bd in bounds:
        active = active_clip
        if utts is not None:  # đỉnh cục bộ: hai câu kề ranh giới (một câu to không làm các câu khác thành "lặng")
            lo = int(utts[bd["after_utterance"]]["start_ms"] * sr / 1000 / fr)
            hi = min(n, int(utts[bd["after_utterance"] + 1]["end_ms"] * sr / 1000 / fr) + 1)
            active = e >= cfg["measure_threshold_frac"] * e[lo:hi].max()
            if per_sentence:  # mỗi câu theo đỉnh của chính nó (FLEURS lệch tới 20-30 dB giữa các câu)
                u0, u1 = utts[bd["after_utterance"]], utts[bd["after_utterance"] + 1]
                m0, m1 = int(u0["end_ms"] * sr / 1000 / fr), int(u1["start_ms"] * sr / 1000 / fr)
                t0 = cfg["measure_threshold_frac"] * e[lo:max(m0, lo + 1)].max()
                t1 = cfg["measure_threshold_frac"] * e[min(m1, hi - 1):hi].max()
                thr = np.full(n, min(t0, t1))
                thr[lo:m0] = t0
                thr[m1:hi] = t1
                active = e >= thr
        mid = int((bd["position_ms"] + bd["next_start_ms"]) / 2 * sr / 1000 / fr)
        mid = min(max(mid, 0), n - 1)
        if active[mid]:
            out.append(0.0)
            continue
        lo_f, hi_f = 0, n - 1
        if utts is not None:  # đo trong cửa sổ hai câu kề ranh giới
            lo_f, hi_f = lo, hi - 1
        a = mid
        while a > lo_f and not active[a - 1]:
            a -= 1
        z = mid
        while z < hi_f and not active[z + 1]:
            z += 1
        out.append((z - a + 1) * cfg["measure_frame_ms"])
    return out


def measure_set(dataset_id: str, cfg: dict) -> dict:
    if not re.fullmatch(r"v5dev-[a-z0-9-]+", dataset_id):
        raise SystemExit("STOP: only v5dev-* sets")
    root = Path(cfg["datasets_root"]) / dataset_id
    key = json.loads((root / cfg["answer_name"]).read_text(encoding="utf-8"))
    reals, reals_local, reals_sent, gaps = [], [], [], []
    for c in key["clips"]:
        x, sr = sf.read(str(root / "audio" / f"{c['clip_id']}.wav"), dtype="float32")
        reals += real_silences_ms(x, sr, c["boundaries"], cfg)
        reals_local += real_silences_ms(x, sr, c["boundaries"], cfg, c["utterances"])
        reals_sent += real_silences_ms(x, sr, c["boundaries"], cfg, c["utterances"], per_sentence=True)
        gaps += [bd["gap_ms"] for bd in c["boundaries"]]
    tol = cfg["measure_tol_ms"]

    def frac(rs):
        return round(sum(1 for r, g in zip(rs, gaps) if abs(r - g) <= tol) / len(gaps), 4)

    return {"dataset": dataset_id, "boundaries": len(gaps), "gap_median_ms": statistics.median(gaps),
            "real_median_ms": statistics.median(reals), "real_p90_ms": float(np.percentile(reals, 90)), "ok_clip_peak": frac(reals),
            "real_local_median_ms": statistics.median(reals_local), "real_local_p90_ms": float(np.percentile(reals_local, 90)), "ok_local_peak": frac(reals_local),
            "real_sent_median_ms": statistics.median(reals_sent), "real_sent_p90_ms": float(np.percentile(reals_sent, 90)), "ok_sentence_peak": frac(reals_sent)}


if __name__ == "__main__":
    cfg = b.load_config()
    for d in sys.argv[1:]:
        print(measure_set(d, cfg), flush=True)
