# ===WCA-CHECKPOINT-START===
# workflow: l2arctic_t7
# clause: none
# component: build_t7
# last_updated_by: coding-agent@2026-11-20#C-005
# last_updated_at: 2026-11-20T00:00:00+07:00
#
# EXPERIENCES:
#   - id: l2arctic_t7-EXP-001
#     content: >
#       Không in chữ tham chiếu của bộ t7; chỉ in số đếm (build_t7.py và báo cáo S-019 theo quy tắc này).
#   - id: l2arctic_t7-EXP-002
#     content: >
#       validate-dataset không bắt buộc split selection: bộ t7 chỉ có split test, selection_per_speaker = 0 trong config.toml.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test của l2arctic_t7 qua hết (S-019: 5 passed x3, 2 phép cắn bị bắt; chạy lại 20/11/2026: 5 passed).
#     how: >
#       scripts/survey/.venv/Scripts/python -m pytest scripts/l2arctic_t7/tests -q
#     result: >
#       5 passed
#     recorded_at: 2026-11-20T00:00:00+07:00
#   - claim: >
#       Hai bộ dữ liệu t7 (read 400 đoạn, suitcase 4 đoạn) dựng xong, validate-dataset 0 vấn đề, theo báo cáo S-019.
#     how: >
#       Lệnh trong results/survey/s019_report.md (mục validate-dataset); băm ở results/survey/s019_t7_hashes.md
#     result: >
#       Theo báo cáo S-019; không chạy lại ở C-005 (dữ liệu ngoài kho).
#     recorded_at: 2026-11-16T16:44:45+07:00
#
# NOTES:
#   - content: >
#       Khối này dựng ở C-005 từ báo cáo results/survey/s019_report.md: S-019 chỉ để lại một mục 'Checkpoint' dạng gạch đầu dòng, không có khối giao thức 07.
#     written_at: 2026-11-20
#   - content: >
#       Chưa kiểm (theo báo cáo S-019): chưa nghe/so khớp âm thanh với chữ; chưa chạy bench run (việc của S5-A).
#     written_at: 2026-11-20
# ===WCA-CHECKPOINT-END===
"""S-019: dựng dataset_manifest cho bộ kiểm tra t7 (L2-ARCTIC). KHÔNG in chữ tham chiếu: chỉ số đếm."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import sys
import tomllib
from pathlib import Path

import soundfile as sf

HERE = Path(__file__).resolve().parent


def load_config(path: Path | None = None) -> dict:
    with open(path or HERE / "config.toml", "rb") as fh:
        return tomllib.load(fh)


def select_stems(stems: list[str], seed: int, n_test: int, n_sel: int) -> tuple[list[str], list[str]]:
    """Một bộ sinh số mới cho mỗi người: random.Random(seed).sample(sorted(stems), n_test + n_sel).
    n_test đầu = test, n_sel sau = selection; kết quả sắp xếp lại theo tên."""
    pool = sorted(stems)
    picked = random.Random(seed).sample(pool, n_test + n_sel)
    return sorted(picked[:n_test]), sorted(picked[n_test:])


def make_clip_id(speaker: str, stem: str, pattern: str) -> str:
    cid = f"{speaker.lower()}-{stem.lower()}"
    if not re.fullmatch(pattern, cid):
        raise ValueError("bad clip_id shape")
    return cid


def count_foreign(text: str, allowed: str) -> int:
    return sum(1 for ch in text if ch not in allowed)


def read_reference(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def make_clip(cfg: dict, speaker: str, clip_id: str, split: str, duration_ms: int, text: str) -> dict:
    return {
        "clip_id": clip_id,
        "speaker_id": speaker.lower(),
        "split": split,
        "language": cfg["language"],
        "audio_file": f"audio/{speaker.lower()}/{clip_id}.wav",
        "duration_ms": duration_ms,
        "reference_text": text,
        "reference_translation": None,
        "translation_target_lang": None,
        "terms": [],
        "expect_silence": False,
        "mic_label": None,
    }


def check_wav(cfg: dict, path: Path) -> int:
    info = sf.info(str(path))
    if info.channels != cfg["wav_channels"] or info.subtype != cfg["wav_subtype"]:
        raise SystemExit("STOP: wav is not PCM16 mono")
    return round(info.frames * 1000 / info.samplerate)


def plan_items(cfg: dict, src: Path, n_sel: int):
    """Trả (đường_dẫn_wav, đường_dẫn_chữ, speaker, clip_id, split) cho bộ đọc, rồi cho suitcase."""
    read, suit = [], []
    for spk in cfg["speakers"]:
        wavs = sorted(p.stem for p in (src / spk / "wav").glob("*.wav"))
        txts = sorted(p.stem for p in (src / spk / "transcript").glob("*.txt"))
        if wavs != txts:
            raise SystemExit("STOP: wav/transcript mismatch")
        test, sel = select_stems(wavs, cfg["seed"], cfg["test_per_speaker"], n_sel)
        for split, group in ((cfg["split_test"], test), (cfg["split_selection"], sel)):
            for stem in group:
                read.append((src / spk / "wav" / f"{stem}.wav", src / spk / "transcript" / f"{stem}.txt",
                             spk, make_clip_id(spk, stem, cfg["clip_id_pattern"]), split))
        s = spk.lower()
        suit.append((src / cfg["suitcase_dir"] / "wav" / f"{s}.wav", src / cfg["suitcase_dir"] / "transcript" / f"{s}.txt",
                     spk, make_clip_id(spk, cfg["suitcase_clip_suffix"], cfg["clip_id_pattern"]), cfg["split_test"]))
    return read, suit


def build_one(cfg: dict, items, out: Path, dataset_id: str, kind: str, dry: bool) -> dict:
    clips, stats = [], {"foreign_chars": 0, "empty_lines": 0, "words": 0, "newlines_inside": 0}
    for wav, txt, spk, cid, split in items:
        dur = check_wav(cfg, wav)
        text = read_reference(txt)
        stats["foreign_chars"] += count_foreign(text, cfg["allowed_chars"])
        stats["empty_lines"] += 1 if not text else 0
        stats["newlines_inside"] += text.count("\n")
        stats["words"] += len(text.split())
        clips.append(make_clip(cfg, spk, cid, split, dur, text))
        if not dry:
            dst = out / clips[-1]["audio_file"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(wav, dst)
    manifest = {"dataset_id": dataset_id, "kind": kind, "consent_ref": cfg["consent_ref"], "clips": clips}
    if not dry and stats["foreign_chars"] == 0:
        (out / cfg["manifest_name"]).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"manifest": manifest, "stats": stats}


def summarize(manifest: dict) -> dict:
    per: dict = {}
    for c in manifest["clips"]:
        k = (c["speaker_id"], c["split"])
        n, ms = per.get(k, (0, 0))
        per[k] = (n + 1, ms + c["duration_ms"])
    return per


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path)
    ap.add_argument("--selection-per-speaker", type=int)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    n_sel = cfg["selection_per_speaker"] if a.selection_per_speaker is None else a.selection_per_speaker
    src = Path(cfg["source_root"])
    read, suit = plan_items(cfg, src, n_sel)
    for name, items, out, did, kind in (
        ("read", read, Path(cfg["out_read"]), cfg["read_dataset_id"], cfg["read_kind"]),
        ("suitcase", suit, Path(cfg["out_suitcase"]), cfg["suitcase_dataset_id"], cfg["suitcase_kind"]),
    ):
        if not a.dry_run and (out / cfg["manifest_name"]).exists():
            raise SystemExit("STOP: output already exists")
        r = build_one(cfg, items, out, did, kind, a.dry_run)
        print(name, "clips", len(r["manifest"]["clips"]), "stats", r["stats"])
        for (spk, split), (n, ms) in sorted(summarize(r["manifest"]).items()):
            print(f"  {spk} {split} n={n} sec={ms / 1000:.1f}")
        if r["stats"]["foreign_chars"]:
            print("STOP: foreign characters found; manifest not written")
            return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
