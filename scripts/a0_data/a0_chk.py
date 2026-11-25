"""S-028: bộ kiểm an toàn ghép câu cho tiếng Đức `v5chk-de-longform-v3` = đúng quy trình S-020d (a0_v3) trên FLEURS de_de test,
kèm tệp phụ `flores_targets.json` (câu FLORES eng, vie khớp từng câu nguồn). Không đổi tham số S-020d. Không mở bộ test của A2.
Không in chữ tham chiếu: chỉ số đếm."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a0_build as b  # noqa: E402
import a0_v2 as v2  # noqa: E402
import a0_v3 as v3  # noqa: E402


def norm_key(s: str) -> str:
    """NFC, chữ thường, bỏ dấu câu (cùng cách S-025)."""
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFC", s).lower()).strip()


def read_flores(cfg: dict, code: str) -> list[str]:
    out = []
    for split in ("dev", "devtest"):
        out += (Path(cfg["chk_flores_dir"]) / split / f"{code}.{split}").read_text(encoding="utf-8").splitlines()
    return out


def flores_lookup(cfg: dict) -> dict:
    src = read_flores(cfg, cfg["chk_flores_src"])
    idx: dict[str, list[int]] = {}
    for i, s in enumerate(src):
        idx.setdefault(norm_key(s), []).append(i)
    return {"idx": idx, "targets": {k: read_flores(cfg, c) for k, c in cfg["chk_flores_targets"].items()}, "n": len(src)}


def match_clip(utterances: list[dict], lookup: dict) -> list[dict]:
    """Mỗi câu nguồn -> chỉ số dòng FLORES (null nếu không khớp) và các câu đích cùng dòng."""
    out = []
    for u in utterances:
        ids = lookup["idx"].get(norm_key(u["reference_text"]))
        row = {"index": u["index"], "source_id": u["source_id"], "flores_index": ids[0] if ids else None}
        for k, lines in lookup["targets"].items():
            row[k] = lines[ids[0]] if ids else None
        out.append(row)
    return out


def write_flores(out: Path, specs: list[dict], cfg: dict) -> None:
    lookup = flores_lookup(cfg)
    clips = {s["clip_id"]: match_clip(s["detail"]["utterances"], lookup) for s in specs}
    total = sum(len(v) for v in clips.values())
    hit = sum(1 for v in clips.values() for r in v if r["flores_index"] is not None)
    if total == 0 or hit / total < cfg["chk_min_flores_match"]:
        raise SystemExit(f"STOP: FLORES match {hit}/{total} below {cfg['chk_min_flores_match']:.0%}")
    (out / cfg["chk_flores_name"]).write_text(json.dumps(
        {"dataset_id": cfg["chk_dataset_id"], "source_lang": cfg["chk_lang"], "match": "NFC, lower case, punctuation removed",
         "license": "FLORES-200 CC-BY-SA-4.0", "matched": hit, "total": total, "clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")


def build(cfg: dict | None = None) -> dict:
    cfg = v3.v3_config(cfg or b.load_config())
    lc = next(x for x in cfg["fleurs_langs"] if x["lang"] == cfg["chk_lang"])
    return v2.build_fleurs_v2(cfg, lc, cfg["chk_split"], dataset_id=cfg["chk_dataset_id"],
                              extra_out=lambda out, specs: write_flores(out, specs, cfg))


if __name__ == "__main__":
    print(build(), flush=True)
