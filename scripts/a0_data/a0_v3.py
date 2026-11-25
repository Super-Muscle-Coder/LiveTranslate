"""S-020d: bộ -v3 = bộ -v2 (cắt lặng như S-020c) + chuẩn hóa mức từng câu (RMS -23 dBFS, đỉnh <= -1 dBFS, nền <= tiếng - 40 dB).
Bộ cũ giữ nguyên. Không in chữ tham chiếu."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a0_build as b  # noqa: E402
import a0_v2 as v2  # noqa: E402


def v3_config(cfg: dict) -> dict:
    return dict(cfg, v2_suffix=cfg["v3_suffix"], norm_target_dbfs=cfg["v3_norm_target_dbfs"],
                norm_peak_limit_dbfs=cfg["v3_norm_peak_limit_dbfs"], noise_below_speech_db=cfg["v3_noise_below_speech_db"], edge_extend_ms=cfg["v3_edge_extend_ms"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="fleurs:<lang>:<dev|test> hoặc l2")
    a = ap.parse_args(argv)
    cfg = v3_config(b.load_config())
    jobs = [("fleurs", lc, s) for lc in cfg["fleurs_langs"] if not lc.get("chk") for s in ("dev", "test")] + [("l2", None, None)]
    for kind, lc, s in jobs:
        tag = "l2" if kind == "l2" else f"fleurs:{lc['lang']}:{s}"
        if a.only and a.only != tag:
            continue
        print(tag, v2.build_l2_v2(cfg) if kind == "l2" else v2.build_fleurs_v2(cfg, lc, s), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
