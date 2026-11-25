"""S-020: dựng bộ lời nói dài, nói liền (A0) từ câu thật nối lại. KHÔNG in chữ tham chiếu: chỉ số đếm.

Nhãn bắt buộc: dữ liệu dựng từ âm thanh thật. FLEURS: nối khác người nói cùng giới tính (không có mã người nói).
L2-ARCTIC: nối câu của cùng một người nói. Không import torch.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import re
import sys
import tarfile
import tomllib
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent


def load_config(path: Path | None = None) -> dict:
    with open(path or HERE / "config.toml", "rb") as fh:
        return tomllib.load(fh)


# ---------------------------------------------------------------- chọn câu (thuần, xác định theo hạt)
def make_rng(seed: int, *parts: str) -> random.Random:
    return random.Random("|".join([str(seed), *parts]))


def plan_clips(items: list[dict], rng: random.Random, n_clips: int, cfg: dict, genders: list[str]) -> list[dict]:
    """items: {key, sid, dur_ms, group}. Mỗi đoạn dài lấy câu của MỘT nhóm (giới tính hoặc người nói), luân phiên theo genders.
    Không dùng lại câu giữa các đoạn; không lặp sid trong một đoạn. Trả [{group, items, gaps_ms}], gaps_ms[i] = khoảng lặng trước câu i+1."""
    max_ms, min_ms = cfg["max_clip_s"] * 1000, cfg["min_clip_s"] * 1000
    pools = {g: [it for it in sorted(items, key=lambda x: x["key"]) if it["group"] == g] for g in genders}
    for g in genders:
        rng.shuffle(pools[g])
    plans = []
    for i in range(n_clips):
        g = genders[i % len(genders)]
        target = rng.uniform(min_ms, max_ms)
        chosen, gaps, total, sids = [], [], 0, set()
        for it in list(pools[g]):
            if it["sid"] in sids:
                continue
            gap = rng.choice(cfg["gap_choices_ms"]) if chosen else 0
            if total + gap + it["dur_ms"] > max_ms:
                continue
            chosen.append(it)
            gaps.append(gap)
            total += gap + it["dur_ms"]
            sids.add(it["sid"])
            if total >= target:
                break
        if total < min_ms:
            break  # hết câu của nhóm này; báo thiếu, không đoán
        for it in chosen:
            pools[g].remove(it)
        plans.append({"group": g, "items": chosen, "gaps_ms": gaps[1:]})
    return plans


# ---------------------------------------------------------------- dựng âm thanh
def make_noise(prev: np.ndarray, n: int, sr: int, cfg: dict, rng: np.random.Generator) -> tuple[np.ndarray, str]:
    """Khoảng lặng dài n mẫu: cắt cửa sổ lặng nhất của chính bản ghi trước nếu thật sự lặng, lát lại luân phiên xuôi/ngược;
    nếu không thì tạp âm trắng rất nhỏ. Trả (mẫu float, nguồn)."""
    win = int(sr * cfg["noise_window_ms"] / 1000)
    frame = int(sr * cfg["noise_frame_ms"] / 1000)
    best, best_rms = None, 1e9
    if len(prev) >= win:
        for s in range(0, len(prev) - win + 1, frame):
            r = float(np.sqrt(np.mean(prev[s:s + win] ** 2)))
            if r < best_rms:
                best, best_rms = s, r
    if best is not None and best_rms < cfg["noise_silence_rms_max"] and best_rms > 0:
        seg = prev[best:best + win].copy()
        seg -= seg.mean()
        pieces, rev, got = [], False, 0
        while got < n:
            pieces.append(seg[::-1] if rev else seg)
            rev = not rev
            got += win
        return np.concatenate(pieces)[:n], "own_silence"
    return rng.normal(0.0, cfg["noise_fallback_rms"], n), "synthetic"


def render_clip(plan: dict, audio: dict[str, np.ndarray], cfg: dict, np_rng: np.random.Generator) -> tuple[np.ndarray, list[dict]]:
    sr = cfg["sample_rate"]
    fade = int(sr * cfg["noise_fade_ms"] / 1000)
    out, utts, pos = [], [], 0
    for i, it in enumerate(plan["items"]):
        x = audio[it["key"]]
        gap_ms, src = 0, None
        if i:
            gap_ms = plan["gaps_ms"][i - 1]
            n = round(sr * gap_ms / 1000)
            noise, src = make_noise(audio[plan["items"][i - 1]["key"]], n, sr, cfg, np_rng)
            f = min(fade, n // 2)
            if f:
                ramp = np.linspace(0, 1, f)
                noise[:f] *= ramp
                noise[-f:] *= ramp[::-1]
            out.append(noise)
            pos += n
        start = pos
        out.append(x)
        pos += len(x)
        utts.append({"index": i, "source_id": it["sid"], "source_key": it["key"], "start_ms": round(start * 1000 / sr),
                     "end_ms": round(pos * 1000 / sr), "gap_before_ms": gap_ms, "noise_source": src, "reference_text": it["text"]})
    bounds = [{"after_utterance": i, "position_ms": utts[i]["end_ms"], "gap_ms": utts[i + 1]["gap_before_ms"],
               "next_start_ms": utts[i + 1]["start_ms"], "from_source_id": utts[i]["source_id"],
               "to_source_id": utts[i + 1]["source_id"]} for i in range(len(utts) - 1)]
    return np.concatenate(out), {"utterances": utts, "boundaries": bounds}


def to_pcm16(x: np.ndarray) -> np.ndarray:
    return np.clip(np.round(x * 32767.0), -32768, 32767).astype(np.int16)


def load_wav16k(data, sr_target: int) -> np.ndarray:
    x, sr = sf.read(data, dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(axis=1)
    if sr != sr_target:
        import soxr
        x = soxr.resample(x, sr, sr_target)
    return x.astype(np.float32)


# ---------------------------------------------------------------- FLEURS
def read_tsv(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if len(p) != 7:
            raise SystemExit("STOP: FLEURS tsv has unexpected column count")
        rows.append({"sid": p[0], "key": p[1], "text": p[2].strip(), "dur_ms": round(int(p[5]) * 1000 / 16000), "group": p[6]})
    return sorted(rows, key=lambda r: r["key"])


def read_tar_members(tar_path: Path, wanted: set[str]) -> dict[str, bytes]:
    got = {}
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf:
            name = Path(m.name).name
            if m.isfile() and name in wanted:
                got[name] = tf.extractfile(m).read()
    return got


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


CLIP_FIELDS = ("clip_id", "speaker_id", "gender", "utterances", "boundaries")  # longform_answer_clip, contract 2.4.0


def contract_clip(clip_id: str, speaker_id: str, detail: dict) -> dict:
    """Đúng năm trường của longform_answer_clip. gender null khi nguồn không nêu (L2-ARCTIC). Trường `speaker` chỉ bỏ khi
    đã nằm trong speaker_id (so không phân biệt hoa thường); khác thì dừng."""
    extra = set(detail) - {"gender", "speaker", "utterances", "boundaries"}
    if extra:
        raise SystemExit(f"STOP: unexpected clip fields {sorted(extra)}")
    spk = detail.get("speaker")
    if spk is not None and spk.lower() != speaker_id.lower():
        raise SystemExit("STOP: speaker not carried by speaker_id")
    return {"clip_id": clip_id, "speaker_id": speaker_id, "gender": detail.get("gender"),
            "utterances": detail["utterances"], "boundaries": detail["boundaries"]}


def normalize_answer_key(key: dict) -> dict:
    out = dict(key)
    out["clips"] = [contract_clip(c["clip_id"], c["speaker_id"], {k: v for k, v in c.items() if k not in ("clip_id", "speaker_id")})
                    for c in key["clips"]]
    return out


def normalize_answer_key_file(cfg: dict, dataset_id: str) -> int:
    """Ghi lại chỉ answer_key.json của một bộ dev. Bộ v5test không bao giờ được mở."""
    if not re.fullmatch(r"v5dev-[a-z0-9-]+", dataset_id):
        raise SystemExit("STOP: only v5dev-* sets are allowed")
    p = Path(cfg["datasets_root"]) / dataset_id / cfg["answer_name"]
    key = normalize_answer_key(json.loads(p.read_text(encoding="utf-8")))
    p.write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(key["clips"])


def write_dataset(out: Path, dataset_id: str, cfg: dict, consent: str, label: str, clip_specs: list[dict], seed_note: dict) -> dict:
    """clip_specs: {clip_id, speaker_id, split, language, samples(float), detail}. Ghi wav, manifest, answer_key, README."""
    (out / "audio").mkdir(parents=True, exist_ok=True)
    clips, key_clips = [], []
    for s in clip_specs:
        if not re.fullmatch(cfg["clip_id_pattern"], s["clip_id"]):
            raise ValueError("bad clip_id shape")
        rel = f"audio/{s['clip_id']}.wav"
        sf.write(str(out / rel), to_pcm16(s["samples"]), cfg["sample_rate"], subtype=cfg["wav_subtype"])
        text = " ".join(u["reference_text"] for u in s["detail"]["utterances"])
        clips.append({"clip_id": s["clip_id"], "speaker_id": s["speaker_id"], "split": s["split"], "language": s["language"],
                      "audio_file": rel, "duration_ms": round(len(s["samples"]) * 1000 / cfg["sample_rate"]),
                      "reference_text": text, "reference_translation": None, "translation_target_lang": None,
                      "terms": [], "expect_silence": False, "mic_label": None})
        key_clips.append(contract_clip(s["clip_id"], s["speaker_id"], s["detail"]))
    manifest = {"dataset_id": dataset_id, "kind": cfg["kind"], "consent_ref": consent, "clips": clips}
    (out / cfg["manifest_name"]).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    key = {"dataset_id": dataset_id, "label": label, "answer_key_note": "reference_text = raw_transcription (có dấu câu) hoặc bản chữ L2-ARCTIC; ranh giới câu gốc = boundaries",
           **seed_note, "clips": key_clips}
    (out / cfg["answer_name"]).write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "README.txt").write_text(label + "\n", encoding="utf-8")
    return manifest


def build_fleurs(cfg: dict, lang_cfg: dict, split: str, dry: bool) -> dict:
    root = Path(cfg["public_root"]) / lang_cfg["dir"] / "data" / lang_cfg["cfg"]
    fsplit = cfg["splits"][split]
    rows = read_tsv(root / f"{fsplit}.tsv")
    plans = plan_clips(rows, make_rng(cfg["seed"], lang_cfg["lang"], split), cfg["clips_per_set"], cfg, sorted({r["group"] for r in rows}))
    stats = {"dataset": f"v5{split}-{lang_cfg['lang']}-longform", "source_rows": len(rows), "clips": len(plans),
             "short_of": cfg["clips_per_set"] - len(plans),
             "genders": {g: sum(1 for r in rows if r["group"] == g) for g in sorted({r["group"] for r in rows})}}
    if dry:
        return stats
    wanted = {it["key"] for p in plans for it in p["items"]}
    raw = read_tar_members(root / "audio" / f"{fsplit}.tar.gz", wanted)
    if wanted - set(raw):
        raise SystemExit("STOP: audio missing in tar")
    audio = {k: load_wav16k(io.BytesIO(v), cfg["sample_rate"]) for k, v in raw.items()}
    np_rng = np.random.default_rng(int(hashlib.sha256(f"{cfg['seed']}|{lang_cfg['lang']}|{split}".encode()).hexdigest()[:8], 16))
    specs = []
    for i, p in enumerate(plans, 1):
        x, detail = render_clip(p, audio, cfg, np_rng)
        specs.append({"clip_id": f"{lang_cfg['lang']}-{split}-{i:03d}", "speaker_id": "fleurs-" + p["group"].lower(),
                      "split": cfg["split_in_manifest"][split], "language": lang_cfg["lang"], "samples": x,
                      "detail": {"gender": p["group"], **detail}})
    did = stats["dataset"]
    out = Path(cfg["datasets_root"]) / did
    if (out / cfg["manifest_name"]).exists():
        raise SystemExit("STOP: output already exists")
    write_dataset(out, did, cfg, cfg["consent_ref_fleurs"], cfg["label_fleurs"], specs,
                  {"seed": cfg["seed"], "source": f"google/fleurs {lang_cfg['cfg']} {fsplit}", "speaker_overlap": "không kiểm được (FLEURS không có mã người nói)"})
    return stats


# ---------------------------------------------------------------- L2-ARCTIC (chỉ dev, cùng người nói)
def t7_stems(manifest_path: Path) -> set[str]:
    """Chỉ lấy clip_id (không đụng chữ) của bộ t7 read."""
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {c["clip_id"] for c in m["clips"]}


def l2_items(cfg: dict, speaker: str, excluded_ids: set[str]) -> list[dict]:
    src = Path(cfg["l2_source_root"]) / speaker
    items = []
    for w in sorted((src / "wav").glob("*.wav")):
        cid = f"{speaker.lower()}-{w.stem.lower()}"
        if cid in excluded_ids:
            continue
        info = sf.info(str(w))
        items.append({"key": w.stem, "sid": w.stem, "dur_ms": round(info.frames * 1000 / info.samplerate), "group": speaker,
                      "wav": w, "txt": src / "transcript" / f"{w.stem}.txt"})
    return items


def build_l2(cfg: dict, dry: bool) -> dict:
    excluded = t7_stems(Path(cfg["t7_manifest"]))
    all_plans, stats = [], {"dataset": cfg["l2_dataset_id"], "per_speaker": {}}
    for spk in cfg["l2_speakers"]:
        items = l2_items(cfg, spk, excluded)
        plans = plan_clips(items, make_rng(cfg["seed"], "l2", spk), cfg["l2_clips_per_speaker"], cfg, [spk])
        stats["per_speaker"][spk] = {"candidates": len(items), "clips": len(plans)}
        all_plans += [(spk, p, {i["key"]: i for i in items}) for p in plans]
    stats["clips"] = len(all_plans)
    if dry:
        return stats
    specs, counter = [], {}
    np_rng = np.random.default_rng(int(hashlib.sha256(f"{cfg['seed']}|l2".encode()).hexdigest()[:8], 16))
    for spk, p, byk in all_plans:
        audio = {}
        for it in p["items"]:
            audio[it["key"]] = load_wav16k(str(it["wav"]), cfg["sample_rate"])
            it["text"] = it["txt"].read_text(encoding="utf-8").strip()
        x, detail = render_clip(p, audio, cfg, np_rng)
        counter[spk] = counter.get(spk, 0) + 1
        specs.append({"clip_id": f"en-l2vi-dev-{spk.lower()}-{counter[spk]:02d}", "speaker_id": spk.lower(), "split": cfg["split_in_manifest"]["dev"],
                      "language": cfg["l2_language"], "samples": x, "detail": {"speaker": spk, **detail}})
    out = Path(cfg["datasets_root"]) / cfg["l2_dataset_id"]
    if (out / cfg["manifest_name"]).exists():
        raise SystemExit("STOP: output already exists")
    write_dataset(out, cfg["l2_dataset_id"], cfg, cfg["consent_ref_l2"], cfg["label_l2"], specs,
                  {"seed": cfg["seed"], "source": "L2-ARCTIC v5.0 (4 người nói tiếng Việt, câu ngoài t7)", "speaker_overlap": "cùng người nói trong mỗi đoạn; 4 người đều có trong t7 test nên không có test mới"})
    return stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="fleurs:<lang>:<dev|test> hoặc l2")
    ap.add_argument("--normalize-keys", nargs="+", metavar="DATASET_ID", help="ghi lại answer_key.json của bộ v5dev-* theo hợp đồng; không đụng âm thanh")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    if a.normalize_keys:
        for did in a.normalize_keys:
            print(did, "clips", normalize_answer_key_file(cfg, did))
        return 0
    jobs = [("fleurs", lc, s) for lc in cfg["fleurs_langs"] if not lc.get("chk") for s in ("dev", "test")] + [("l2", None, None)]
    for kind, lc, s in jobs:
        tag = "l2" if kind == "l2" else f"fleurs:{lc['lang']}:{s}"
        if a.only and a.only != tag:
            continue
        r = build_l2(cfg, a.dry_run) if kind == "l2" else build_fleurs(cfg, lc, s, a.dry_run)
        print(tag, r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
