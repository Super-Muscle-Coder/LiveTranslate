"""Dựng bộ dữ liệu dài cho lượt chạy liên tục 3 giờ (B-005) bằng cách chép lặp các đoạn `selection` tiếng Việt. Chỉ thư viện chuẩn.

    py -3.11 scripts\\soak\\build_soak_dataset.py --datasets E:\\LiveTranslateData\\datasets --out E:\\LiveTranslateData\\soak
        --target-hours 3 [--clips-limit K] [--label b005] [--dataset-id soak-b005]

Âm thanh chép nguyên (cùng byte), không sinh, không cắt. Không dùng phần `test` hay `ds-calibration`.
Công cụ không in chữ tham chiếu; chỉ mã đoạn, số đoạn, thời gian.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tomllib
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CONFIG_PATH = os.path.join(HERE, "configs.toml")
EXIT_OK, EXIT_ERROR = 0, 2


class BuildError(Exception):
    """Đầu vào trái quy tắc của plan (thiếu bộ, trùng mã, đường dẫn xấu...)."""


def load_config(path: str = CONFIG_PATH) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


@dataclass(frozen=True)
class BlockClip:
    dataset: str          # bộ gốc, ví dụ "ds-clean"
    clip: dict            # đoạn gốc (dataset_clip)
    source_path: str      # đường dẫn tuyệt đối của tệp âm thanh gốc


# ---------------------------------------------------------------------------------------------------- khối B
def _read_manifest(datasets_dir: str, name: str, cfg: dict) -> dict:
    path = os.path.join(datasets_dir, name, cfg["dataset"]["manifest_name"])
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as exc:
        raise BuildError(f"không đọc được bộ dữ liệu {name}: {exc.strerror}") from exc


def _check_audio_file(rel: str) -> None:
    """Giống validate_dataset: audio_file là đường dẫn tương đối, không '..', không tuyệt đối."""
    parts = rel.replace("\\", "/").split("/")
    if os.path.isabs(rel) or rel.startswith(("/", "\\")) or ".." in parts or re.match(r"^[A-Za-z]:", rel):
        raise BuildError("audio_file phải là đường dẫn tương đối, không '..'")


def select_block(datasets_dir: str, cfg: dict) -> list[BlockClip]:
    """Khối B: mọi đoạn selection + tiếng Việt (không im lặng) của từng bộ theo thứ tự cấu hình, mỗi bộ theo clip_id;
    rồi các đoạn im lặng của silence_set (clip_id) ở cuối. Phần `test` và bộ ngoài danh sách không bao giờ vào."""
    d = cfg["dataset"]
    block: list[BlockClip] = []
    for name in d["sets"]:
        manifest = _read_manifest(datasets_dir, name, cfg)
        clips = [c for c in manifest["clips"]
                 if c["split"] == d["split"] and c["language"] == d["language"] and not c["expect_silence"]]
        for clip in sorted(clips, key=lambda c: c["clip_id"]):
            _check_audio_file(clip["audio_file"])
            block.append(BlockClip(name, clip, os.path.join(datasets_dir, name, clip["audio_file"])))
    manifest = _read_manifest(datasets_dir, d["silence_set"], cfg)
    silent = [c for c in manifest["clips"] if c["expect_silence"] and c["split"] == d["silence_split"]]
    for clip in sorted(silent, key=lambda c: c["clip_id"]):
        _check_audio_file(clip["audio_file"])
        block.append(BlockClip(d["silence_set"], clip, os.path.join(datasets_dir, d["silence_set"], clip["audio_file"])))
    return block


# ---------------------------------------------------------------------------------------------------- số lần lặp
def wall_ms(durations: list[int], repeats: int, lead_ms: int, gap_ms: int) -> int:
    """Thời gian tường của dòng ghép: lead + mọi đoạn + gap giữa các đoạn (khớp clip_offsets của bench:
    đoạn đầu ở lead, đoạn sau cách đoạn trước đúng gap)."""
    count = len(durations) * repeats
    if count == 0:
        return 0
    return lead_ms + repeats * sum(durations) + gap_ms * (count - 1)


def repeats_for(durations: list[int], target_ms: int, lead_ms: int, gap_ms: int) -> int:
    """N nhỏ nhất (>= 1) để wall_ms(N) >= target_ms."""
    if not durations:
        raise BuildError("khối rỗng")
    n = 1
    while wall_ms(durations, n, lead_ms, gap_ms) < target_ms:
        n += 1
    return n


def new_clip_id(repeat: int, dataset: str, clip_id: str, cfg: dict) -> str:
    d = cfg["dataset"]
    digits = max(d["repeat_min_digits"], 2)
    new = f"{d['repeat_prefix']}{repeat:0{digits}d}-{dataset}-{clip_id}"
    if not re.match(d["id_pattern"], new):
        raise BuildError(f"mã đoạn mới không đúng formats.id: {new!r}")
    return new


# ---------------------------------------------------------------------------------------------------- tuning
def derive_tuning(assess_cfg: dict, tier: str, logical_cpus: int) -> dict:
    """Số luồng theo R1-R6 của assess_machine: asr = min(cận trên của mức, asr_threads_with_mt_cap) khi chạy cùng dịch;
    mt = min(cận trên, mt_threads_with_asr_max, luồng logic − 1). Đọc từ configs.toml của assess_machine, không gõ tay."""
    t = assess_cfg["tiers"][tier]
    asr = min(t["asr_threads_max"], assess_cfg["asr_threads_with_mt_cap"])
    mt = min(t["mt_threads_max"], assess_cfg["mt_threads_with_asr_max"], max(logical_cpus - 1, 1))
    return {"asr_threads": asr, "mt_threads": mt, "partials_enabled": t["partials_enabled"],
            "partial_interval_min_ms": t["partial_interval_min_ms"], "partial_interval_max_ms": t["partial_interval_max_ms"]}


# ---------------------------------------------------------------------------------------------------- dựng
def _slash(path: str) -> str:
    return os.path.abspath(path).replace("\\", "/")


def build(datasets_dir: str, out_dir: str, target_hours: float, clips_limit: int | None, label: str | None,
          dataset_id: str | None, cfg: dict | None = None, template_order: str | None = None) -> dict:
    cfg = cfg or load_config()
    d, timing, o = cfg["dataset"], cfg["timing"], cfg["order"]
    block = select_block(datasets_dir, cfg)
    if clips_limit is not None:
        block = block[:clips_limit]
    if not block:
        raise BuildError("khối rỗng")
    durations = [b.clip["duration_ms"] for b in block]
    lead, gap = timing["lead_silence_ms"], timing["gap_ms"]
    repeats = d["dry_clips_repeat"] if clips_limit is not None else repeats_for(durations, int(target_hours * 3600_000), lead, gap)

    dataset_id = dataset_id or d["dataset_id"]
    label = label or o["label"]
    dataset_dir = os.path.join(out_dir, "dataset")
    audio_dir = os.path.join(dataset_dir, d["audio_subdir"])
    os.makedirs(audio_dir, exist_ok=True)

    consent_ref = _read_manifest(datasets_dir, block[0].dataset, cfg)["consent_ref"]   # consent_ref nằm ở cấp bộ; lấy của bộ đầu

    clips, layout_iterations, seen = [], [], set()
    for k in range(1, repeats + 1):
        items = []
        for b in block:
            new_id = new_clip_id(k, b.dataset, b.clip["clip_id"], cfg)
            if new_id in seen:
                raise BuildError(f"mã đoạn trùng: {new_id}")
            seen.add(new_id)
            rel = f"{d['audio_subdir']}/{new_id}.wav"
            shutil.copyfile(b.source_path, os.path.join(dataset_dir, rel))
            clip = dict(b.clip)
            clip["clip_id"], clip["audio_file"] = new_id, rel
            clips.append(clip)
            items.append({"clip_id": new_id, "duration_ms": b.clip["duration_ms"]})
        layout_iterations.append({"k": k, "clips": items})
    manifest = {"dataset_id": dataset_id, "kind": d["kind"], "consent_ref": consent_ref, "clips": clips}
    with open(os.path.join(dataset_dir, d["manifest_name"]), "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1)

    # replay_order
    with open(os.path.join(REPO, o["assess_machine_configs"]), "rb") as handle:
        assess = tomllib.load(handle)
    logical = o["cpu_core_limit"]
    tuning = derive_tuning(assess, o["tier"], logical)
    template_path = template_order or o["template_order"]
    try:
        with open(template_path, encoding="utf-8") as handle:
            packs = json.load(handle)["pack_archives"]
    except OSError as exc:
        raise BuildError(f"không đọc được mẫu order ({template_path}): {exc.strerror}") from exc
    order = {
        "dataset_dir": _slash(dataset_dir), "clip_ids": [c["clip_id"] for c in clips],
        "direction": {"source_lang": o["source_lang"], "target_lang": o["target_lang"]}, "tuning": tuning,
        "pack_archives": packs, "repeat_count": o["repeat_count"], "label": label, "cpu_core_limit": o["cpu_core_limit"],
        "engine_data_root": _slash(os.path.join(out_dir, o["engine_data_subdir"])),
        "out_dir": _slash(os.path.join(out_dir, o["runs_subdir"])),
    }
    order_path = os.path.join(out_dir, f"order_{label}.json")
    with open(order_path, "w", encoding="utf-8") as handle:
        json.dump(order, handle, ensure_ascii=False, indent=1)

    layout = {"dataset_id": dataset_id, "label": label, "repeats": repeats, "lead_silence_ms": lead, "gap_ms": gap,
              "target_hours": target_hours, "clips_limit": clips_limit, "tuning": tuning,
              "tuning_source": f"{o['assess_machine_configs']} tier={o['tier']}, luồng logic={logical} (cpu_core_limit)",
              "iterations": layout_iterations}
    layout_path = os.path.join(out_dir, "soak_layout.json")
    with open(layout_path, "w", encoding="utf-8") as handle:
        json.dump(layout, handle, ensure_ascii=False, indent=1)

    audio_ms = repeats * sum(durations)
    return {"repeats": repeats, "clips_per_block": len(block), "clips_total": len(clips), "audio_hours": audio_ms / 3600_000,
            "wall_hours": wall_ms(durations, repeats, lead, gap) / 3600_000, "order": order_path, "layout": layout_path,
            "dataset_dir": dataset_dir}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="Dựng bộ dữ liệu dài từ các đoạn selection tiếng Việt (chỉ thư viện chuẩn).")
    parser.add_argument("--datasets", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--target-hours", type=float, default=3.0)
    parser.add_argument("--clips-limit", type=int)
    parser.add_argument("--label")
    parser.add_argument("--dataset-id")
    parser.add_argument("--template-order")
    args = parser.parse_args(argv)
    try:
        result = build(args.datasets, args.out, args.target_hours, args.clips_limit, args.label, args.dataset_id,
                       template_order=args.template_order)
    except BuildError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return EXIT_ERROR
    print(f"N (số lần lặp): {result['repeats']}")
    print(f"Đoạn mỗi khối: {result['clips_per_block']}; tổng đoạn: {result['clips_total']}")
    print(f"Giờ âm thanh: {result['audio_hours']:.3f}; giờ tường dự kiến: {result['wall_hours']:.3f}")
    print(f"Bộ dữ liệu: {result['dataset_dir']}")
    print(f"Order: {result['order']}")
    print(f"Layout: {result['layout']}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
