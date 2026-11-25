"""S-020d: phép kiểm của audit trên bộ -v3: ngưỡng = 5 % đỉnh khung (20 ms) CỦA TỪNG CÂU; lặng thật quanh ranh giới so với gap_ms +- 100 ms.
Chỉ đọc mảng `boundaries` của từng clip (bộ test cũng vậy). Không đọc reference_text, không in chữ."""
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


def load_boundaries(path: Path) -> dict[str, list[dict]]:
    """Chỉ lấy clip_id -> boundaries; phần còn lại của đáp án bị bỏ ngay."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    out = {c["clip_id"]: c["boundaries"] for c in raw["clips"]}
    del raw
    return out


def boundary_silences_ms(x: np.ndarray, sr: int, bounds: list[dict], cfg: dict) -> list[float]:
    """Câu i chiếm [next_start_{i-1}, position_i] (câu đầu từ 0, câu cuối đến hết clip). Ngưỡng mỗi câu = 5 % đỉnh khung của chính nó;
    trong khoảng lặng ghi trong đáp án dùng min của hai ngưỡng. Lặng thật = chuỗi khung dưới ngưỡng liên tục quanh điểm giữa."""
    fr = int(sr * cfg["measure_frame_ms"] / 1000)
    n = len(x) // fr
    e = np.sqrt(np.mean(x[:n * fr].reshape(n, fr) ** 2, axis=1))

    def f(ms):
        return min(max(int(ms * sr / 1000 / fr), 0), n)

    out = []
    for i, bd in enumerate(bounds):
        l0 = f(bounds[i - 1]["next_start_ms"]) if i else 0
        l1 = f(bd["position_ms"])
        r0 = f(bd["next_start_ms"])
        r1 = f(bounds[i + 1]["position_ms"]) if i + 1 < len(bounds) else n
        t0 = cfg["measure_threshold_frac"] * e[l0:max(l1, l0 + 1)].max()
        t1 = cfg["measure_threshold_frac"] * e[r0:max(r1, r0 + 1)].max()
        thr = np.full(n, min(t0, t1))
        thr[l0:l1] = t0
        thr[r0:r1] = t1
        active = e >= thr
        mid = min(max(int((bd["position_ms"] + bd["next_start_ms"]) / 2 * sr / 1000 / fr), 0), n - 1)
        if active[mid]:
            out.append(0.0)
            continue
        lo, hi = l0, max(r1 - 1, mid)
        a = mid
        while a > lo and not active[a - 1]:
            a -= 1
        z = mid
        while z < hi and not active[z + 1]:
            z += 1
        out.append((z - a + 1) * cfg["measure_frame_ms"])
    return out


def measure_set(dataset_id: str, cfg: dict) -> dict:
    if not re.fullmatch(r"v5(dev|test|chk)-[a-z0-9-]+-v3", dataset_id):
        raise SystemExit("STOP: only v5*-v3 sets")
    root = Path(cfg["datasets_root"]) / dataset_id
    bds = load_boundaries(root / cfg["answer_name"])
    reals, gaps = [], []
    for cid, bl in bds.items():
        x, sr = sf.read(str(root / "audio" / f"{cid}.wav"), dtype="float32")
        reals += boundary_silences_ms(x, sr, bl, cfg)
        gaps += [bd["gap_ms"] for bd in bl]
    tol = cfg["measure_tol_ms"]
    ok = sum(1 for r, g in zip(reals, gaps) if abs(r - g) <= tol) / len(gaps)
    return {"dataset": dataset_id, "boundaries": len(gaps), "gap_median_ms": statistics.median(gaps),
            "real_median_ms": statistics.median(reals), "real_p90_ms": float(np.percentile(reals, 90)), "ok_sentence_peak": round(ok, 4)}


if __name__ == "__main__":
    cfg = b.load_config()
    for d in sys.argv[1:]:
        print(measure_set(d, cfg), flush=True)
