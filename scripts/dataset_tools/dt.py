# ===WCA-CHECKPOINT-START===
# workflow: dataset_tools
# clause: none
# component: main
# last_updated_by: coding-agent@2026-10-23#006
# last_updated_at: 2026-10-23T01:22:07+00:00
#
# EXPERIENCES:
#   - id: dataset_tools-EXP-001
#     content: >
#       pip 24.0 trong venv mới báo CERTIFICATE_VERIFY_FAILED với PyPI (không có
#       truststore). Cài bằng pip hệ thống mới hơn nhưng đích là venv:
#       py -3.11 -m pip --python <venv>\Scripts\python.exe install -r requirements.txt.
#       Không dùng --trusted-host (tắt kiểm chứng chỉ).
#   - id: dataset_tools-EXP-002
#     content: >
#       Thu đủ N giây phải đếm theo số mẫu đã nhận, không theo đồng hồ: mở luồng micro
#       mất khoảng 0,25 giây nên thu "5 giây" theo đồng hồ chỉ được 4,74 giây.
#       Callback chỉ cộng bộ đếm và chép khối vào hàng đợi.
#   - id: dataset_tools-EXP-003
#     content: >
#       Mỗi bộ dữ liệu chỉ có một dataset_manifest.json cố định tên, nên terminology và
#       calibration phải là bộ mới (chép WAV + tệp kèm từ bộ nguồn) và từ chối khi
#       --dataset-id trùng --source-dataset, nếu không manifest scripted_speech bị ghi đè.
#   - id: dataset_tools-EXP-004
#     content: >
#       Tệp kèm (.json) ghi sau WAV, mỗi tệp qua .part + os.replace; "đã xong" nghĩa là có
#       tệp kèm status ok và WAV tồn tại. Nhờ vậy bị ngắt giữa chừng không để câu dở và
#       chạy tiếp được.
#   - id: dataset_tools-EXP-005
#     content: >
#       Chia phần theo câu (S-004): xếp câu trong tầng (ngôn ngữ, thể loại, có thuật ngữ) theo băm
#       sha256(seed:mã câu), số câu test của tầng = mục tiêu tích lũy làm tròn trừ số đã giao. Nhờ vậy
#       tổng mỗi ngôn ngữ đúng 60/40, mỗi thể loại lệch dưới 1 câu, và sửa một câu kịch bản chỉ dịch
#       ranh giới trong tầng đó (cộng dồn có thể đổi thêm 1 câu ở tầng sau), không xáo toàn bộ.
#   - id: dataset_tools-EXP-006
#     content: >
#       Điều kiện đọc (--condition) chỉ nằm ở tệp kèm .json và tên bộ; manifest vẫn đúng khóa hợp đồng.
#       Một tệp split.csv dùng cho mọi bộ (build-manifest --split-file), loại trừ với --test-speakers.
#
# UNSOLVED_PROBLEMS:
#   - id: dataset_tools-PROB-001
#     description: >
#       Trên máy phát triển mọi lần thu thử cho tín hiệu gần như số 0 (đỉnh -90,3 dBFS ở
#       MME/DirectSound, -120 dBFS ở WASAPI), dù luồng mở và đếm mẫu đúng. Nghi micro bị tắt
#       cứng/ngắt quyền riêng tư; chưa phân biệt được vì không có ai nói trong lúc thử.
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-22#005
#         tried: level-check 2-5 giây trên thiết bị 0, 1, 6, 12 (không nói gì); thiết bị 19 không mở được.
#         result: Đỉnh -90,3 (MME, DirectSound) và -120 (WASAPI). Chưa thử nói vào micro.
#     next_suggested: >
#       Chủ dự án nói gần micro trong lúc chạy level-check; nếu vẫn -90 dBFS thì kiểm công
#       tắc micro của laptop và Cài đặt > Quyền riêng tư > Micro, rồi thử --device 12.
#
# EVIDENCE:
#   - claim: Bộ test qua hết sau S-004 (27 test cũ + 16 test mới).
#     how: python -m pytest scripts/dataset_tools/tests -q (3 lần liên tiếp)
#     result: 43 passed mỗi lần
#     recorded_at: 2026-10-23T01:22:07+00:00
#   - claim: split-sentences và pick-stress chạy thật trên d001_script.jsonl (seed 20261022), không thu âm thanh.
#     how: dt.py split-sentences / pick-stress --per-language 20
#     result: mỗi ngôn ngữ 60/40, mỗi thể loại 30/20; tập thử khó 20 vi + 20 en, 12/8 mỗi ngôn ngữ, 8 câu thuật ngữ mỗi ngôn ngữ.
#     recorded_at: 2026-10-23T01:22:07+00:00
#   - claim: Bộ test qua hết (27 test).
#     how: scripts\dataset_tools\.venv\Scripts\python -m pytest scripts\dataset_tools\tests -q
#     result: 27 passed
#     recorded_at: 2026-10-22T15:10:00+07:00
#   - claim: devices và level-check chạy thật, không ghi đĩa, tần số gốc 44100 Hz.
#     how: dt.py devices; dt.py level-check --seconds 3
#     result: Liệt kê 10 thiết bị thu; level-check ra seconds 3.01, sample_rate_hz 44100.
#     recorded_at: 2026-10-22T15:08:00+07:00
#   - claim: Quy trình trọn vẹn (kiểm kịch bản, chia câu, thu 2 câu, thu nhiễu, dựng 2 manifest) chạy được vào %TEMP%\dt_smoke rồi đã xóa.
#     how: xem báo cáo phiên 005; các lệnh như README mục 2-6 với examples\script_example.jsonl
#     result: build-manifest ra clips 2 (scripted_speech) và clips 1 (silence_noise), ok.
#     recorded_at: 2026-10-22T15:05:00+07:00
#
# NOTES:
#   - content: >
#       Chạy: scripts\dataset_tools\.venv\Scripts\python scripts\dataset_tools\dt.py <lệnh>;
#       xem README.md. Hợp đồng không có trường tần số mẫu, tên thiết bị, cờ duyệt bản dịch
#       trong dataset_clip: những thứ đó chỉ nằm ở tệp kèm, manifest không thêm trường.
#       Giới hạn: speakers trong tóm tắt không đếm "none"; terminology/calibration chép
#       tệp sang bộ mới; không có chế độ nhiều micro (D-1b).
#       S-004: lệnh split-sentences, pick-stress; build-manifest --split-file; record --condition.
#       Môi trường phiên 006 là Linux, Python 3.13 (không có venv Windows của dự án): test chạy
#       trong venv tạm; chủ dự án/Orchestrator cần chạy lại trên Python 3.11 của máy phát triển.
#     written_at: 2026-10-22
# ===WCA-CHECKPOINT-END===
"""Công cụ thu bộ dữ liệu thử (S-003, S-004). Không thuộc layer WCA, không vào bộ cài.

Lệnh con: check-script, assign, split-sentences, pick-stress, devices, level-check, record, record-noise,
build-manifest. Chạy: scripts\\dataset_tools\\.venv\\Scripts\\python scripts\\dataset_tools\\dt.py <lệnh>
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import datetime as dt
import hashlib
import json
import math
import os
import queue
import random
import re
import shutil
import sys
import textwrap
import time
import tomllib
import wave
from collections import Counter
from pathlib import Path

import numpy as np

TOOL_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOL_DIR.parents[1]  # thư mục cha của scripts/

ID_RE = re.compile(r"[a-z0-9._-]{1,64}")  # formats.id của hợp đồng
LANGUAGES = ("vi", "en")
GENRES = ("conversation", "lecture", "presentation", "work")
OPPOSITE_LANG = {"vi": "en", "en": "vi"}
SCRIPT_KEYS = ("sentence_id", "language", "genre", "text", "reference_translation",
               "translation_target_lang", "terms")
CONSENT_COLUMNS = ("speaker_id", "consent_ref", "signed_date", "calibration_ok", "withdrawn")
CONSENT_FILE = "consent_register.csv"
CONSENT_REF = "register:" + CONSENT_FILE
NO_SPEAKER = "none"
# Đúng khóa và thứ tự của dataset_clip / dataset_manifest trong data_schema.yaml.
CLIP_KEYS = ("clip_id", "speaker_id", "split", "language", "audio_file", "duration_ms",
             "reference_text", "reference_translation", "translation_target_lang", "terms",
             "expect_silence", "mic_label")
MANIFEST_KEYS = ("dataset_id", "kind", "consent_ref", "clips")
SPLIT_VALUES = ("selection", "test")
SPLIT_FILE_COLUMNS = ["sentence_id", "split"]
SUPPORTED_KINDS = ("scripted_speech", "terminology", "silence_noise", "calibration")
DERIVED_KINDS = ("terminology", "calibration")
SILENCE_FLOOR_DBFS = -120.0
FULL_SCALE = 32768.0


class DtError(Exception):
    """Lỗi người dùng có thể sửa; in thông điệp, mã thoát 1."""


# --------------------------------------------------------------------------- cấu hình

@dataclasses.dataclass(frozen=True)
class Config:
    too_quiet_peak_dbfs: float = -30.0
    clip_fraction_limit: float = 0.001
    clip_sample_abs: int = 32767
    precheck_seconds: float = 5.0
    tail_seconds: float = 0.3
    countdown_seconds: float = 3
    default_noise_language: str = "vi"
    test_percent: int = 40
    stress_min_terms: int = 6
    stress_terms_per_cell: int = 1


def load_config(path: Path | None = None) -> Config:
    path = path or TOOL_DIR / "config.toml"
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    return Config(
        too_quiet_peak_dbfs=float(raw["level"]["too_quiet_peak_dbfs"]),
        clip_fraction_limit=float(raw["level"]["clip_fraction_limit"]),
        clip_sample_abs=int(raw["level"]["clip_sample_abs"]),
        precheck_seconds=float(raw["level"]["precheck_seconds"]),
        tail_seconds=float(raw["record"]["tail_seconds"]),
        countdown_seconds=float(raw["noise"]["countdown_seconds"]),
        default_noise_language=str(raw["noise"]["default_language"]),
        test_percent=int(raw["split"]["test_percent"]),
        stress_min_terms=int(raw["stress"]["min_terms_per_language"]),
        stress_terms_per_cell=int(raw["stress"]["terms_per_genre_split"]),
    )


# --------------------------------------------------------------------------- tiện ích chung

def is_valid_id(value) -> bool:
    return isinstance(value, str) and ID_RE.fullmatch(value) is not None


def require_id(value: str, what: str) -> str:
    if not is_valid_id(value):
        raise DtError(f"{what} '{value}' sai định dạng (chỉ a-z, 0-9, '.', '_', '-'; dài 1-64 ký tự).")
    return value


def utc_timestamp() -> str:
    now = dt.datetime.now(dt.timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def ensure_outside_repo(data_root: str | Path) -> Path:
    """Từ chối thư mục dữ liệu nằm trong kho mã (âm thanh không được vào git)."""
    root = Path(data_root).resolve()
    if root == REPO_ROOT or REPO_ROOT in root.parents:
        raise DtError(f"--data-root '{root}' nằm trong kho mã '{REPO_ROOT}'. "
                      "Hãy chọn thư mục ngoài kho, ví dụ E:\\LiveTranslateData.")
    return root


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    with open(part, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(part, path)


def atomic_write_json(path: Path, obj) -> None:
    atomic_write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def write_wav(path: Path, samples: np.ndarray, rate: int) -> None:
    """WAV PCM 16 bit mono; ghi .part rồi đổi tên."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    with wave.open(str(part), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(rate))
        w.writeframes(np.asarray(samples, dtype="<i2").tobytes())
    os.replace(part, path)


def read_wav(path: Path) -> tuple[int, np.ndarray]:
    try:
        with wave.open(str(path), "rb") as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2:
                raise DtError(f"{path.name}: không phải WAV mono 16 bit.")
            rate = w.getframerate()
            data = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as e:
        raise DtError(f"{path.name}: WAV không đọc được ({e}).") from e
    except OSError as e:
        raise DtError(f"{path.name}: không mở được ({e}).") from e
    return rate, np.frombuffer(data, dtype="<i2")


def to_dbfs(value: float) -> float:
    if value <= 0:
        return SILENCE_FLOOR_DBFS
    return max(SILENCE_FLOOR_DBFS, 20.0 * math.log10(value / FULL_SCALE))


@dataclasses.dataclass(frozen=True)
class LevelStats:
    peak_dbfs: float
    rms_dbfs: float
    clip_fraction: float
    too_quiet: bool
    clipped: bool


def level_stats(samples: np.ndarray, cfg: Config) -> LevelStats:
    if samples.size == 0:
        return LevelStats(SILENCE_FLOOR_DBFS, SILENCE_FLOOR_DBFS, 0.0, True, False)
    x = samples.astype(np.float64)
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x * x)))
    clip_fraction = float(np.mean(np.abs(x) >= cfg.clip_sample_abs))
    peak_db = to_dbfs(peak)
    return LevelStats(round(peak_db, 1), round(to_dbfs(rms), 1), clip_fraction,
                      peak_db < cfg.too_quiet_peak_dbfs, clip_fraction > cfg.clip_fraction_limit)


def level_warnings(stats: LevelStats, cfg: Config) -> list[str]:
    out = []
    if stats.too_quiet:
        out.append(f"QUÁ NHỎ: đỉnh {stats.peak_dbfs} dBFS < {cfg.too_quiet_peak_dbfs} dBFS. "
                   "Nói gần micro hơn hoặc tăng âm lượng thu trong Windows.")
    if stats.clipped:
        out.append(f"VỠ TIẾNG: {stats.clip_fraction * 100:.2f}% mẫu chạm trần. "
                   "Giảm âm lượng thu hoặc ngồi xa micro hơn.")
    return out


# --------------------------------------------------------------------------- kịch bản

def _issue(line, sentence_id, code, message) -> dict:
    return {"line": line, "sentence_id": sentence_id, "code": code, "message": message}


def _nonempty_str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def load_script(path: Path) -> tuple[list[dict], list[dict]]:
    """Đọc kịch bản JSONL. Trả (câu hợp lệ, danh sách issue); câu lỗi không nằm trong danh sách đầu."""
    sentences: list[dict] = []
    issues: list[dict] = []
    seen: dict[str, int] = {}
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except OSError as e:
        raise DtError(f"Không đọc được kịch bản '{path}': {e}") from e
    for n, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as e:
            issues.append(_issue(n, None, "bad_json", f"JSON sai: {e}"))
            continue
        if not isinstance(obj, dict):
            issues.append(_issue(n, None, "not_object", "Dòng không phải đối tượng JSON."))
            continue
        sid = obj.get("sentence_id") if isinstance(obj.get("sentence_id"), str) else None
        before = len(issues)
        missing = [k for k in SCRIPT_KEYS if k not in obj]
        extra = [k for k in obj if k not in SCRIPT_KEYS]
        if missing:
            issues.append(_issue(n, sid, "missing_field", f"Thiếu trường: {', '.join(missing)}"))
        if extra:
            issues.append(_issue(n, sid, "extra_field", f"Thừa trường: {', '.join(extra)}"))
        if not missing:
            if not is_valid_id(obj["sentence_id"]):
                issues.append(_issue(n, sid, "bad_id", "sentence_id sai định dạng formats.id."))
            elif obj["sentence_id"] in seen:
                issues.append(_issue(n, sid, "duplicate_id",
                                     f"sentence_id trùng với dòng {seen[obj['sentence_id']]}."))
            else:
                seen[obj["sentence_id"]] = n
            if obj["language"] not in LANGUAGES:
                issues.append(_issue(n, sid, "bad_language", f"language phải thuộc {list(LANGUAGES)}."))
            if obj["genre"] not in GENRES:
                issues.append(_issue(n, sid, "bad_genre", f"genre phải thuộc {list(GENRES)}."))
            if not _nonempty_str(obj["text"]):
                issues.append(_issue(n, sid, "bad_text", "text phải là chuỗi không rỗng."))
            rt, tl = obj["reference_translation"], obj["translation_target_lang"]
            if rt is not None and not _nonempty_str(rt):
                issues.append(_issue(n, sid, "bad_translation", "reference_translation phải là chuỗi không rỗng hoặc null."))
            if rt is None and tl is not None:
                issues.append(_issue(n, sid, "target_lang_mismatch", "Không có bản dịch thì translation_target_lang phải là null."))
            elif rt is not None and obj["language"] in OPPOSITE_LANG and tl != OPPOSITE_LANG[obj["language"]]:
                issues.append(_issue(n, sid, "target_lang_mismatch",
                                     f"Câu '{obj['language']}' có bản dịch thì translation_target_lang phải là '{OPPOSITE_LANG[obj['language']]}'."))
            if not isinstance(obj["terms"], list):
                issues.append(_issue(n, sid, "bad_terms", "terms phải là danh sách."))
            else:
                for i, t in enumerate(obj["terms"]):
                    ok = (isinstance(t, dict) and set(t) == {"term", "acceptable_translations"}
                          and _nonempty_str(t["term"])
                          and isinstance(t["acceptable_translations"], list)
                          and len(t["acceptable_translations"]) > 0
                          and all(_nonempty_str(a) for a in t["acceptable_translations"]))
                    if not ok:
                        issues.append(_issue(n, sid, "bad_term", f"terms[{i}] sai: cần {{term, acceptable_translations}} với danh sách không rỗng."))
        if len(issues) == before:
            sentences.append(obj)
    return sentences, issues


def cmd_check_script(args, ctx) -> int:
    sentences, issues = load_script(Path(args.script))
    ctx.console.say(json.dumps({
        "ok": not issues,
        "sentences": len(sentences),
        "by_language": dict(Counter(s["language"] for s in sentences)),
        "by_genre": dict(Counter(s["genre"] for s in sentences)),
        "terms": sum(len(s["terms"]) for s in sentences),
        "issues": issues,
    }, ensure_ascii=False))
    return 0 if not issues else 1


# --------------------------------------------------------------------------- chia câu

def assign_sentences(sentences: list[dict], speakers: list[str], seed: int) -> list[tuple[str, str]]:
    """Chia vòng theo nhóm (ngôn ngữ × thể loại × có thuật ngữ) sau khi xáo bằng seed.

    Con trỏ chia vòng chạy liên tục qua các nhóm, nên mỗi người nhận số câu mỗi ngôn ngữ
    chênh nhau tối đa 1 (các nhóm của một ngôn ngữ nằm liền nhau).
    """
    if not speakers:
        raise DtError("Danh sách người nói rỗng.")
    if len(set(speakers)) != len(speakers):
        raise DtError("Danh sách người nói có mã trùng.")
    for s in speakers:
        require_id(s, "Mã người nói")
    groups: dict[tuple, list[dict]] = {}
    for s in sentences:
        groups.setdefault((s["language"], s["genre"], bool(s["terms"])), []).append(s)
    rng = random.Random(seed)
    owner: dict[str, str] = {}
    pointer = 0
    for key in sorted(groups):
        members = sorted(groups[key], key=lambda s: s["sentence_id"])
        rng.shuffle(members)
        for s in members:
            owner[s["sentence_id"]] = speakers[pointer % len(speakers)]
            pointer += 1
    order = {s["sentence_id"]: i for i, s in enumerate(sentences)}
    pairs = [(owner[sid], sid) for sid in owner]
    pairs.sort(key=lambda p: (speakers.index(p[0]), order[p[1]]))
    return pairs


def cmd_assign(args, ctx) -> int:
    sentences, issues = load_script(Path(args.script))
    if issues:
        raise DtError(f"Kịch bản có {len(issues)} lỗi; chạy check-script trước.")
    speakers = [s.strip() for s in args.speakers.split(",") if s.strip()]
    pairs = assign_sentences(sentences, speakers, args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["speaker_id", "sentence_id"])
        w.writerows(pairs)
    per = Counter(p[0] for p in pairs)
    ctx.console.say(json.dumps({"ok": True, "sentences": len(pairs), "per_speaker": dict(per),
                                "out": str(out)}, ensure_ascii=False))
    return 0


def read_assignment(path: Path) -> list[tuple[str, str]]:
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != ["speaker_id", "sentence_id"]:
                raise DtError("Tệp chia câu phải có đúng hai cột: speaker_id,sentence_id.")
            return [(r["speaker_id"].strip(), r["sentence_id"].strip()) for r in reader]
    except OSError as e:
        raise DtError(f"Không đọc được tệp chia câu '{path}': {e}") from e


# --------------------------------------------------------------------------- chia phần theo câu

def _rank(seed: int, purpose: str, sentence_id: str) -> tuple[int, str]:
    """Thứ hạng ổn định của một câu: chỉ phụ thuộc seed, mục đích và mã câu, không phụ thuộc câu khác."""
    digest = hashlib.sha256(f"{seed}:{purpose}:{sentence_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big"), sentence_id


def split_sentences(sentences: list[dict], seed: int, test_percent: int) -> dict[str, str]:
    """Gán selection/test cho từng câu, phân tầng theo (ngôn ngữ, thể loại, có thuật ngữ).

    Trong mỗi ngôn ngữ, các tầng xếp theo (thể loại, có thuật ngữ) và số câu `test` của tầng là
    phần chênh giữa mục tiêu tích lũy (làm tròn) và số đã giao, nên tổng mỗi ngôn ngữ đúng tỷ lệ
    và mỗi thể loại lệch dưới 1 câu. Tầng từ 2 câu có đủ cả hai phần; tầng 1 câu vào selection.
    Trong tầng, câu xếp theo băm (seed, mã câu): đổi một câu chỉ dịch ranh giới trong tầng đó
    (và có thể thêm/bớt 1 câu test ở tầng sau do cộng dồn), không xáo toàn bộ.
    """
    if not 0 < test_percent < 100:
        raise DtError("test_percent phải nằm trong khoảng (0, 100).")
    result: dict[str, str] = {}
    for language in sorted({s["language"] for s in sentences}):
        strata: dict[tuple, list[dict]] = {}
        for s in sentences:
            if s["language"] == language:
                strata.setdefault((s["genre"], bool(s["terms"])), []).append(s)
        seen = given = 0
        for key in sorted(strata):
            members = sorted(strata[key], key=lambda s: _rank(seed, "split", s["sentence_id"]))
            n = len(members)
            seen += n
            want = (seen * test_percent + 50) // 100 - given
            n_test = 0 if n == 1 else max(1, min(n - 1, want))
            given += n_test
            for i, s in enumerate(members):
                result[s["sentence_id"]] = "test" if i < n_test else "selection"
    return result


def _split_counts(sentences: list[dict], split_map: dict[str, str], field) -> dict:
    out: dict = {}
    for s in sentences:
        bucket = out.setdefault(field(s), {v: 0 for v in SPLIT_VALUES})
        bucket[split_map[s["sentence_id"]]] += 1
    return dict(sorted(out.items()))


def cmd_split_sentences(args, ctx) -> int:
    sentences, issues = load_script(Path(args.script))
    if issues:
        raise DtError(f"Kịch bản có {len(issues)} lỗi; chạy check-script trước.")
    split_map = split_sentences(sentences, args.seed, ctx.cfg.test_percent)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(SPLIT_FILE_COLUMNS)
        w.writerows((s["sentence_id"], split_map[s["sentence_id"]]) for s in sentences)
    with_terms = [s for s in sentences if s["terms"]]
    ctx.console.say(json.dumps({
        "ok": True, "sentences": len(sentences),
        "by_split": dict(Counter(split_map.values())),
        "by_language_split": _split_counts(sentences, split_map, lambda s: s["language"]),
        "by_genre_split": _split_counts(sentences, split_map, lambda s: s["genre"]),
        "terms_by_split": dict(Counter(split_map[s["sentence_id"]] for s in with_terms)),
        "out": str(out),
    }, ensure_ascii=False))
    return 0


def read_split_file(path: Path) -> dict[str, str]:
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != SPLIT_FILE_COLUMNS:
                raise DtError("Tệp chia phần phải có đúng hai cột: sentence_id,split.")
            out: dict[str, str] = {}
            for n, r in enumerate(reader, start=2):
                sid, value = (r["sentence_id"] or "").strip(), (r["split"] or "").strip()
                if value not in SPLIT_VALUES:
                    raise DtError(f"Tệp chia phần dòng {n}: split '{value}' phải thuộc {list(SPLIT_VALUES)}.")
                if sid in out:
                    raise DtError(f"Tệp chia phần dòng {n}: câu '{sid}' bị trùng.")
                out[sid] = value
            return out
    except OSError as e:
        raise DtError(f"Không đọc được tệp chia phần '{path}': {e}") from e


def pick_stress(sentences: list[dict], split_map: dict[str, str], per_language: int, seed: int,
                test_percent: int, terms_per_cell: int, min_terms: int) -> list[str]:
    """Chọn tập con câu cho các bộ thử khó: đều thể loại, theo tỷ lệ selection/test, đủ thuật ngữ."""
    missing = [s["sentence_id"] for s in sentences if s["sentence_id"] not in split_map]
    if missing:
        raise DtError(f"Tệp chia phần thiếu {len(missing)} câu của kịch bản (ví dụ '{missing[0]}').")
    if per_language < len(GENRES) or per_language % len(GENRES):
        raise DtError(f"--per-language phải là bội số của {len(GENRES)} (số thể loại).")
    per_genre = per_language // len(GENRES)
    need = {"selection": (per_genre * (100 - test_percent) + 50) // 100}
    need["test"] = per_genre - need["selection"]
    chosen: list[str] = []
    for language in LANGUAGES:
        lang_terms = 0
        for genre in GENRES:
            for split in SPLIT_VALUES:
                pool = sorted((s for s in sentences if s["language"] == language and s["genre"] == genre
                               and split_map[s["sentence_id"]] == split),
                              key=lambda s: _rank(seed, "stress", s["sentence_id"]))
                with_terms = [s for s in pool if s["terms"]]
                plain = [s for s in pool if not s["terms"]]
                take = with_terms[:min(terms_per_cell, need[split])]
                rest = plain + with_terms[len(take):]
                take += rest[:need[split] - len(take)]
                if len(take) < need[split]:
                    raise DtError(f"Không đủ câu '{language}' / '{genre}' / '{split}': cần {need[split]}, có {len(pool)}.")
                lang_terms += sum(1 for s in take if s["terms"])
                chosen.extend(s["sentence_id"] for s in take)
        if lang_terms < min_terms:
            raise DtError(f"Ngôn ngữ '{language}' chỉ có {lang_terms} câu có thuật ngữ, cần ít nhất {min_terms}.")
    order = {s["sentence_id"]: i for i, s in enumerate(sentences)}
    return sorted(chosen, key=order.__getitem__)


def cmd_pick_stress(args, ctx) -> int:
    sentences, issues = load_script(Path(args.script))
    if issues:
        raise DtError(f"Kịch bản có {len(issues)} lỗi; chạy check-script trước.")
    speaker = require_id(args.speaker, "Mã người nói")
    split_map = read_split_file(Path(args.split_file))
    cfg = ctx.cfg
    ids = pick_stress(sentences, split_map, args.per_language, args.seed, cfg.test_percent,
                      cfg.stress_terms_per_cell, args.min_terms if args.min_terms is not None else cfg.stress_min_terms)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["speaker_id", "sentence_id"])
        w.writerows((speaker, sid) for sid in ids)
    picked = [s for s in sentences if s["sentence_id"] in set(ids)]
    ctx.console.say(json.dumps({
        "ok": True, "speaker": speaker, "sentences": len(ids),
        "by_language": dict(Counter(s["language"] for s in picked)),
        "by_genre": dict(sorted(Counter(s["genre"] for s in picked).items())),
        "by_language_split": _split_counts(picked, split_map, lambda s: s["language"]),
        "terms_by_language": dict(Counter(s["language"] for s in picked if s["terms"])),
        "out": str(out),
    }, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------- phiếu đồng ý

def load_consent(data_root: Path) -> dict[str, dict]:
    path = data_root / "consent" / CONSENT_FILE
    if not path.is_file():
        raise DtError(f"Không thấy sổ phiếu đồng ý: {path}")
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in CONSENT_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise DtError(f"Sổ phiếu đồng ý thiếu cột: {', '.join(missing)}")
        return {r["speaker_id"].strip(): {k: (r[k] or "").strip() for k in CONSENT_COLUMNS}
                for r in reader if (r["speaker_id"] or "").strip()}


def require_consent(data_root: Path, speaker_id: str) -> dict:
    row = load_consent(data_root).get(speaker_id)
    if row is None:
        raise DtError(f"Người nói '{speaker_id}' chưa có trong sổ phiếu đồng ý. Không thu.")
    if row["withdrawn"].lower() != "no":
        raise DtError(f"Người nói '{speaker_id}' đã rút lui (withdrawn={row['withdrawn']!r}). Không thu.")
    return row


# --------------------------------------------------------------------------- thiết bị thu

class SdRecorder:
    """Thu một kênh, int16, theo tần số mặc định của thiết bị. Callback chỉ chép khối vào hàng đợi."""

    def __init__(self, device=None):
        import sounddevice as sd
        self._sd = sd
        try:
            info = sd.query_devices(device, "input")
        except Exception as e:
            raise DtError(f"Không tìm thấy thiết bị thu {device!r}: {e}") from e
        if int(info["max_input_channels"]) < 1:
            raise DtError(f"Thiết bị '{info['name']}' không có kênh thu.")
        self._device = info.get("index", device)
        self._max_channels = int(info["max_input_channels"])
        self.device_name = str(info["name"])
        self.sample_rate_hz = int(round(float(info["default_samplerate"])))
        self.overflowed = False
        self._count = 0
        self._stream = None
        self._queue: queue.Queue = queue.Queue()

    def start(self) -> None:
        self.overflowed = False
        self._queue = queue.Queue()
        q = self._queue

        self._count = 0

        def callback(indata, frames, time_info, status):
            if status.input_overflow:
                self.overflowed = True
            self._count += frames
            q.put_nowait(indata[:, 0].copy())

        last_error = None
        for channels in sorted({1, min(2, self._max_channels)}):
            try:
                stream = self._sd.InputStream(device=self._device, samplerate=self.sample_rate_hz,
                                              channels=channels, dtype="int16", callback=callback)
                stream.start()
                self._stream = stream
                return
            except Exception as e:  # thử số kênh khác
                last_error = e
        raise DtError(f"Không mở được micro '{self.device_name}' ({last_error}). "
                      "Kiểm tra quyền micro: Cài đặt Windows > Quyền riêng tư > Micro.")

    def captured_samples(self) -> int:
        return self._count

    def stop(self) -> np.ndarray:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        blocks = []
        while True:
            try:
                blocks.append(self._queue.get_nowait())
            except queue.Empty:
                break
        return np.concatenate(blocks) if blocks else np.zeros(0, dtype="<i2")


def open_sd_recorder(device=None) -> SdRecorder:
    return SdRecorder(device)


def play_sd(samples: np.ndarray, rate: int) -> None:
    import sounddevice as sd
    sd.play(samples, rate)
    sd.wait()


def capture_for(rec, seconds: float, on_tick=None, sleep=time.sleep) -> np.ndarray:
    """Thu đủ `seconds` giây. Thiết bị thật đếm theo số mẫu đã nhận (luồng mở chậm vài trăm ms);
    thiết bị không có captured_samples() thì đếm theo đồng hồ đơn điệu."""
    rec.start()
    try:
        target = int(seconds * rec.sample_rate_hz)
        started = time.monotonic()
        give_up = started + seconds + 5.0  # luồng treo thì không chờ mãi
        last_shown = None
        while True:
            now = time.monotonic()
            if hasattr(rec, "captured_samples"):
                left = (target - rec.captured_samples()) / rec.sample_rate_hz
            else:
                left = seconds - (now - started)
            if left <= 0 or now > give_up:
                break
            if on_tick and math.ceil(left) != last_shown:
                last_shown = math.ceil(left)
                on_tick(left)
            sleep(min(0.1, left))
    finally:
        samples = rec.stop()
    return samples


def cmd_devices(args, ctx) -> int:
    import sounddevice as sd
    apis = sd.query_hostapis()
    default_in = sd.default.device[0]
    ctx.console.say(f"{'Chỉ số':<7}{'Kênh':<5}{'Tần số':<8}{'API':<24}Tên")
    for i, d in enumerate(sd.query_devices()):
        if int(d["max_input_channels"]) < 1:
            continue
        mark = " *" if i == default_in else ""
        ctx.console.say(f"{i:<7}{d['max_input_channels']:<5}{int(d['default_samplerate']):<8}"
                        f"{apis[d['hostapi']]['name']:<24}{d['name']}{mark}")
    ctx.console.say("(* = thiết bị thu mặc định của Windows)")
    return 0


def run_level_check(rec, seconds: float, cfg: Config, console, sleep=time.sleep) -> LevelStats:
    console.say(f"Thiết bị: {rec.device_name} · {rec.sample_rate_hz} Hz. Hãy nói bình thường trong {seconds:g} giây...")
    samples = capture_for(rec, seconds, sleep=sleep)
    stats = level_stats(samples, cfg)
    console.say(json.dumps({"device": rec.device_name, "sample_rate_hz": rec.sample_rate_hz,
                            "seconds": round(samples.size / rec.sample_rate_hz, 2),
                            "peak_dbfs": stats.peak_dbfs, "rms_dbfs": stats.rms_dbfs,
                            "clip_fraction": round(stats.clip_fraction, 6)}, ensure_ascii=False))
    for w in level_warnings(stats, cfg):
        console.say("CẢNH BÁO " + w)
    if getattr(rec, "overflowed", False):
        console.say("CẢNH BÁO: tràn bộ đệm thu (mất mẫu). Đóng bớt ứng dụng nặng.")
    return stats


def cmd_level_check(args, ctx) -> int:
    rec = ctx.recorder_factory(args.device)
    run_level_check(rec, args.seconds, ctx.cfg, ctx.console)
    return 0


# --------------------------------------------------------------------------- giao diện chữ

class Console:
    def __init__(self):
        self.ansi = sys.stdout.isatty()

    def say(self, text: str = "") -> None:
        print(text, flush=True)

    def ask(self, prompt: str) -> str:
        return input(prompt)

    def bold(self, text: str) -> str:
        return f"\x1b[1m{text}\x1b[0m" if self.ansi else f"**{text}**"


def _console_tweaks():
    """UTF-8 cho đầu ra; bật VT; tắt QuickEdit (bôi đen chữ làm treo chương trình). Trả hàm khôi phục."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if os.name != "nt":
        return None
    try:
        import ctypes
        k = ctypes.windll.kernel32
        restore = []
        h_out = k.GetStdHandle(-11)
        m = ctypes.c_uint32()
        if k.GetConsoleMode(h_out, ctypes.byref(m)):
            k.SetConsoleMode(h_out, m.value | 0x0004)
        h_in = k.GetStdHandle(-10)
        m = ctypes.c_uint32()
        if k.GetConsoleMode(h_in, ctypes.byref(m)):
            old = m.value
            k.SetConsoleMode(h_in, (old & ~0x0040) | 0x0080)
            restore.append(lambda: k.SetConsoleMode(h_in, old))
        return lambda: [r() for r in restore]
    except Exception:
        return None


# --------------------------------------------------------------------------- thu theo kịch bản

def clip_paths(data_root: Path, dataset_id: str, speaker_id: str, clip_id: str) -> tuple[Path, Path]:
    d = data_root / "datasets" / dataset_id / "audio" / speaker_id
    return d / f"{clip_id}.wav", d / f"{clip_id}.json"


def read_sidecar(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def is_clip_done(wav: Path, sidecar: Path) -> bool:
    meta = read_sidecar(sidecar)
    return bool(meta) and meta.get("status") == "ok" and wav.is_file()


def _show_sentence(console, idx: int, total: int, s: dict, condition: str | None = None) -> None:
    text = s["text"]
    for t in s["terms"]:
        text = re.sub(re.escape(t["term"]), lambda m: console.bold(m.group(0)), text, flags=re.IGNORECASE)
    console.say("")
    console.say("=" * 72)
    tag = f"  [{condition}]" if condition else ""
    console.say(f"  Câu {idx}/{total}   [{s['language']}]  [{s['genre']}]{tag}   ({s['sentence_id']})")
    console.say("=" * 72)
    console.say("")
    if console.ansi:
        console.say("  " + text)
    else:
        for line in textwrap.wrap(text, 66) or [text]:
            console.say("  " + line)
    console.say("")
    if s["terms"]:
        console.say("  Thuật ngữ: " + ", ".join(console.bold(t["term"]) for t in s["terms"]))


def run_record(args, ctx) -> int:
    cfg, console = ctx.cfg, ctx.console
    root = ensure_outside_repo(args.data_root)
    dataset_id = require_id(args.dataset_id, "dataset_id")
    speaker = require_id(args.speaker, "Mã người nói")
    condition = require_id(args.condition, "Nhãn điều kiện") if args.condition else None
    if speaker == NO_SPEAKER:
        raise DtError(f"'{NO_SPEAKER}' dành cho đoạn im lặng/nhiễu, không dùng làm người nói.")
    require_consent(root, speaker)  # trước mọi thao tác với micro
    sentences, issues = load_script(Path(args.script))
    if issues:
        raise DtError(f"Kịch bản có {len(issues)} lỗi; chạy check-script trước.")
    by_id = {s["sentence_id"]: s for s in sentences}
    ids = []
    for spk, sid in read_assignment(Path(args.assignment)):
        if sid not in by_id:
            raise DtError(f"Tệp chia câu nhắc câu '{sid}' không có trong kịch bản.")
        if spk == speaker:
            ids.append(sid)
    if not ids:
        raise DtError(f"Tệp chia câu không giao câu nào cho '{speaker}'.")

    rec = ctx.recorder_factory(args.device)
    stats = run_level_check(rec, cfg.precheck_seconds, cfg, console)
    if console.ask("Mức âm ổn? Enter = tiếp tục, q = thoát: ").strip().lower() == "q":
        return 0

    total = len(ids)
    done = sum(1 for sid in ids if is_clip_done(*clip_paths(root, dataset_id, speaker, f"{sid}-{speaker}")))
    console.say(f"Người nói {speaker}: {total} câu, đã có {done}.")
    accepted = skipped = 0
    for idx, sid in enumerate(ids, start=1):
        s = by_id[sid]
        clip_id = f"{sid}-{speaker}"
        if not is_valid_id(clip_id):
            raise DtError(f"clip_id '{clip_id}' sai định dạng (sentence_id quá dài?).")
        wav, sidecar = clip_paths(root, dataset_id, speaker, clip_id)
        if is_clip_done(wav, sidecar):
            continue
        outcome = _record_one(ctx, rec, s, idx, total, speaker, clip_id, wav, sidecar, condition)
        if outcome == "ok":
            accepted += 1
        elif outcome == "skip":
            skipped += 1
        else:  # quit
            break
    console.say(f"Xong lượt này: nhận {accepted}, bỏ qua {skipped}. Chạy lại cùng lệnh để tiếp tục.")
    return 0


def _record_one(ctx, rec, s, idx, total, speaker, clip_id, wav, sidecar, condition=None) -> str:
    cfg, console = ctx.cfg, ctx.console
    spoken = s["text"]
    retakes = 0
    samples = None
    _show_sentence(console, idx, total, s, condition)
    while True:
        if samples is None:
            ans = console.ask("Enter = bắt đầu thu · s = bỏ qua · q = thoát: ").strip().lower()
            if ans == "q":
                return "quit"
            if ans == "s":
                return "skip"
            rec.start()
            try:
                console.ask("  ● ĐANG THU — nói câu trên, rồi nhấn Enter để dừng ")
                ctx.sleep(cfg.tail_seconds)
            finally:
                samples = rec.stop()
            stats = level_stats(samples, cfg)
            dur = samples.size / rec.sample_rate_hz
            console.say(f"  Thu {dur:.1f} giây · đỉnh {stats.peak_dbfs} dBFS")
            for w in level_warnings(stats, cfg):
                console.say("  CẢNH BÁO " + w)
            if getattr(rec, "overflowed", False):
                console.say("  CẢNH BÁO: tràn bộ đệm thu (mất mẫu); nên thu lại.")
        if spoken != s["text"]:
            console.say(f"  Chữ thực nói: {spoken}")
        cmd = console.ask("  k=chấp nhận · n=nghe lại · r=thu lại · e=sửa chữ · s=bỏ qua · q=thoát: ").strip().lower()
        if cmd == "k":
            if samples.size == 0:
                console.say("  Không có âm thanh; hãy thu lại (r).")
                continue
            stats = level_stats(samples, cfg)
            meta = {
                "clip_id": clip_id, "sentence_id": s["sentence_id"], "speaker_id": speaker,
                "language": s["language"], "genre": s["genre"], "script_text": s["text"],
                "spoken_text": spoken, "text_edited": spoken != s["text"],
                "reference_translation": s["reference_translation"],
                "translation_target_lang": s["translation_target_lang"], "terms": s["terms"],
                "translation_needs_review": bool(spoken != s["text"] and s["reference_translation"] is not None),
                "device_name": rec.device_name, "sample_rate_hz": int(rec.sample_rate_hz),
                "duration_ms": int(round(samples.size * 1000 / rec.sample_rate_hz)),
                "peak_dbfs": stats.peak_dbfs, "retakes": retakes,
                "recorded_at": utc_timestamp(), "status": "ok",
            }
            if condition:
                meta["condition"] = condition  # chỉ ở tệp kèm; manifest không có trường này
            write_wav(wav, samples, rec.sample_rate_hz)
            atomic_write_json(sidecar, meta)  # sidecar ghi sau cùng: có sidecar ok nghĩa là WAV đã trọn
            console.say("  Đã lưu.")
            return "ok"
        if cmd == "n":
            try:
                ctx.player(samples, rec.sample_rate_hz)
            except Exception as e:
                console.say(f"  Không phát được: {e}")
        elif cmd == "r":
            retakes += 1
            samples = None
        elif cmd == "e":
            new = console.ask("  Gõ câu thực sự đã nói (Enter trống = giữ nguyên): ").strip()
            if new:
                spoken = new
        elif cmd == "s":
            return "skip"
        elif cmd == "q":
            return "quit"


# --------------------------------------------------------------------------- im lặng và nhiễu

def run_record_noise(args, ctx) -> int:
    cfg, console = ctx.cfg, ctx.console
    root = ensure_outside_repo(args.data_root)
    dataset_id = require_id(args.dataset_id, "dataset_id")
    label = require_id(args.label, "Nhãn")
    language = args.language or cfg.default_noise_language
    if language not in LANGUAGES:
        raise DtError(f"--language phải thuộc {list(LANGUAGES)}.")
    wav, sidecar = clip_paths(root, dataset_id, NO_SPEAKER, label)
    if (wav.exists() or sidecar.exists()) and not args.overwrite:
        raise DtError(f"Đã có đoạn '{label}'. Thêm --overwrite để thu lại.")
    rec = ctx.recorder_factory(args.device)
    console.say(f"Thiết bị: {rec.device_name} · {rec.sample_rate_hz} Hz. Không ai nói gần micro.")
    n = int(cfg.countdown_seconds)
    for i in range(n, 0, -1):
        console.say(f"  Bắt đầu sau {i}...")
        ctx.sleep(1)
    console.say("  ● ĐANG THU")
    samples = capture_for(rec, args.seconds, on_tick=lambda left: console.say(f"  còn {math.ceil(left)} giây"),
                          sleep=ctx.sleep)
    stats = level_stats(samples, cfg)
    if getattr(rec, "overflowed", False):
        console.say("CẢNH BÁO: tràn bộ đệm thu (mất mẫu); nên thu lại.")
    if stats.clipped:
        console.say("CẢNH BÁO " + level_warnings(stats, cfg)[-1])
    meta = {
        "clip_id": label, "speaker_id": NO_SPEAKER, "language": language, "label": label,
        "expect_silence": True, "device_name": rec.device_name,
        "sample_rate_hz": int(rec.sample_rate_hz),
        "duration_ms": int(round(samples.size * 1000 / rec.sample_rate_hz)),
        "peak_dbfs": stats.peak_dbfs, "recorded_at": utc_timestamp(), "status": "ok",
    }
    write_wav(wav, samples, rec.sample_rate_hz)
    atomic_write_json(sidecar, meta)
    console.say(json.dumps({"ok": True, "clip_id": label, "duration_ms": meta["duration_ms"],
                            "peak_dbfs": stats.peak_dbfs, "wav": str(wav)}, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------- manifest

def _scan_sidecars(dataset_dir: Path) -> list[tuple[Path, dict]]:
    out = []
    for p in sorted((dataset_dir / "audio").glob("*/*.json")):
        meta = read_sidecar(p)
        if isinstance(meta, dict) and meta.get("status") == "ok":
            out.append((p, meta))
    return out


def _find_source_for_ids(root: Path, target_id: str, clip_ids: list[str]) -> str:
    candidates = []
    for d in sorted((root / "datasets").glob("*")):
        if d.name == target_id or not d.is_dir():
            continue
        have = {m.get("clip_id") for _, m in _scan_sidecars(d)}
        if all(c in have for c in clip_ids):
            candidates.append(d.name)
    if len(candidates) != 1:
        raise DtError("Không xác định được bộ nguồn của các đoạn " + ",".join(clip_ids)
                      + (f" (khớp {candidates})" if candidates else "") + ". Dùng --source-dataset.")
    return candidates[0]


def build_manifest(root: Path, dataset_id: str, kind: str, test_speakers: list[str],
                   clip_ids: list[str] | None, source_dataset: str | None,
                   allow_pending_review: bool, split_map: dict[str, str] | None = None) -> dict:
    require_id(dataset_id, "dataset_id")
    if split_map is not None and test_speakers:
        raise DtError("--split-file và --test-speakers loại trừ nhau.")
    if kind not in SUPPORTED_KINDS:
        raise DtError(f"Công cụ này chỉ dựng các bộ: {', '.join(SUPPORTED_KINDS)} (nhận '{kind}').")
    derived = kind in DERIVED_KINDS
    if kind == "calibration" and not clip_ids:
        raise DtError("--kind calibration cần --clip-ids (thường 2 đoạn, một vi một en).")
    if derived:
        if not source_dataset and kind == "calibration":
            source_dataset = _find_source_for_ids(root, dataset_id, clip_ids)
        if not source_dataset:
            raise DtError(f"--kind {kind} cần --source-dataset (bộ chứa âm thanh gốc).")
        require_id(source_dataset, "source-dataset")
        if source_dataset == dataset_id:
            raise DtError(f"--kind {kind} tạo bộ mới: --dataset-id phải khác --source-dataset "
                          "(nếu không, manifest của bộ gốc bị ghi đè).")
    else:
        if source_dataset and source_dataset != dataset_id:
            raise DtError(f"--source-dataset chỉ dùng với {', '.join(DERIVED_KINDS)}.")
        source_dataset = dataset_id
    src_dir = root / "datasets" / source_dataset
    dst_dir = root / "datasets" / dataset_id
    if not src_dir.is_dir():
        raise DtError(f"Không thấy bộ dữ liệu: {src_dir}")

    errors: list[str] = []
    warnings: list[str] = []
    candidates = []
    for p, meta in _scan_sidecars(src_dir):
        silence = meta.get("expect_silence") is True
        if kind == "silence_noise" and not silence:
            continue
        if kind != "silence_noise" and silence:
            continue
        if clip_ids is not None and meta.get("clip_id") not in clip_ids:
            continue
        if kind == "terminology" and not meta.get("terms"):
            continue
        candidates.append((p, meta))
    if clip_ids is not None:
        found = {m.get("clip_id") for _, m in candidates}
        for c in clip_ids:
            if c not in found:
                errors.append(f"Không thấy đoạn '{c}' (hoặc chưa status ok) trong bộ '{source_dataset}'.")
    if not candidates and not errors:
        errors.append("Không có đoạn nào phù hợp để dựng manifest.")

    needs_register = any(m.get("speaker_id") != NO_SPEAKER for _, m in candidates)
    register: dict[str, dict] = {}
    if needs_register:
        try:
            register = load_consent(root)
        except DtError as e:
            errors.append(str(e))

    clips = []
    for p, meta in candidates:
        cid = meta.get("clip_id")
        spk = meta.get("speaker_id")
        where = f"[{cid}]"
        if not is_valid_id(cid) or p.stem != cid:
            errors.append(f"{where} clip_id sai định dạng hoặc không khớp tên tệp {p.name}.")
            continue
        if not is_valid_id(spk) or p.parent.name != spk:
            errors.append(f"{where} speaker_id sai định dạng hoặc không khớp thư mục.")
            continue
        wav = p.with_suffix(".wav")
        if not wav.is_file():
            errors.append(f"{where} thiếu tệp WAV.")
            continue
        try:
            rate, data = read_wav(wav)
        except DtError as e:
            errors.append(f"{where} {e}")
            continue
        if data.size == 0:
            errors.append(f"{where} WAV rỗng.")
            continue
        if meta.get("sample_rate_hz") != rate:
            warnings.append(f"{where} tần số trong tệp kèm ({meta.get('sample_rate_hz')}) khác WAV ({rate}).")
        silence = meta.get("expect_silence") is True
        if spk != NO_SPEAKER:
            row = register.get(spk)
            if row is None:
                errors.append(f"{where} người nói '{spk}' không có trong sổ phiếu đồng ý.")
                continue
            if row["withdrawn"].lower() != "no":
                errors.append(f"{where} người nói '{spk}' đã rút lui.")
                continue
            if kind == "calibration" and row["calibration_ok"].lower() != "yes":
                errors.append(f"{where} người nói '{spk}' không đồng ý dùng làm đoạn hiệu chuẩn (calibration_ok).")
                continue
        if meta.get("translation_needs_review") is True:
            msg = f"{where} bản dịch tham chiếu chưa duyệt lại sau khi sửa chữ (translation_needs_review) — sửa trong {p.name}."
            if allow_pending_review:
                warnings.append(msg)
            else:
                errors.append(msg)
                continue
        if kind in ("scripted_speech", "terminology"):
            if split_map is not None:
                split = split_map.get(meta.get("sentence_id"))
                if split is None:
                    errors.append(f"{where} câu '{meta.get('sentence_id')}' không có trong tệp chia phần.")
                    continue
            else:
                split = "test" if spk in test_speakers else "selection"
        else:
            split = "none"
        if silence:
            ref_text = ref_tr = tr_lang = None
            terms = []
        elif kind == "calibration":
            ref_text = ref_tr = tr_lang = None
            terms = []
        else:
            ref_text = meta.get("spoken_text")
            ref_tr = meta.get("reference_translation")
            tr_lang = meta.get("translation_target_lang")
            terms = [{"term": t["term"], "acceptable_translations": list(t["acceptable_translations"])}
                     for t in meta.get("terms", [])]
            if not isinstance(ref_text, str) or not ref_text.strip():
                errors.append(f"{where} thiếu spoken_text.")
                continue
            if (ref_tr is None) != (tr_lang is None):
                errors.append(f"{where} reference_translation và translation_target_lang phải cùng null hoặc cùng có.")
                continue
        clips.append({
            "clip_id": cid, "speaker_id": spk, "split": split, "language": meta.get("language"),
            "audio_file": f"audio/{spk}/{cid}.wav", "duration_ms": int(round(data.size * 1000 / rate)),
            "reference_text": ref_text, "reference_translation": ref_tr,
            "translation_target_lang": tr_lang, "terms": terms,
            "expect_silence": silence, "mic_label": None,
        })
    for t in test_speakers:
        if kind in ("scripted_speech", "terminology") and t not in {c["speaker_id"] for c in clips} and not errors:
            errors.append(f"--test-speakers có '{t}' nhưng bộ không có đoạn nào của người này.")
    if kind in ("scripted_speech", "terminology") and not test_speakers and split_map is None:
        warnings.append("Không có --test-speakers: mọi đoạn thuộc 'selection'.")
    if kind not in ("scripted_speech", "terminology") and split_map is not None:
        warnings.append(f"--split-file bị bỏ qua với kind {kind} (split luôn là 'none').")
    if kind == "calibration" and len(clips) != 2:
        warnings.append(f"Bộ hiệu chuẩn có {len(clips)} đoạn (kế hoạch: 2, một vi một en).")
    if errors:
        raise ManifestError(errors, warnings)

    clips.sort(key=lambda c: (c["speaker_id"], c["clip_id"]))
    if src_dir != dst_dir:
        for c in clips:
            for suffix in (".wav", ".json"):
                s_path = src_dir / "audio" / c["speaker_id"] / (c["clip_id"] + suffix)
                d_path = dst_dir / "audio" / c["speaker_id"] / (c["clip_id"] + suffix)
                d_path.parent.mkdir(parents=True, exist_ok=True)
                part = d_path.with_name(d_path.name + ".part")
                shutil.copyfile(s_path, part)
                os.replace(part, d_path)
    manifest = {"dataset_id": dataset_id, "kind": kind, "consent_ref": CONSENT_REF, "clips": clips}
    atomic_write_json(dst_dir / "dataset_manifest.json", manifest)
    by_split = Counter(c["split"] for c in clips)
    return {
        "dataset_id": dataset_id, "kind": kind, "clips": len(clips),
        "speakers": len({c["speaker_id"] for c in clips if c["speaker_id"] != NO_SPEAKER}),
        "by_split": {k: by_split.get(k, 0) for k in ("selection", "test", "none")},
        "total_minutes": round(sum(c["duration_ms"] for c in clips) / 60000, 2),
        "warnings": warnings,
    }


class ManifestError(DtError):
    def __init__(self, errors: list[str], warnings: list[str]):
        super().__init__(f"{len(errors)} lỗi, manifest không được ghi.")
        self.errors = errors
        self.warnings = warnings


def run_build_manifest(args, ctx) -> int:
    root = ensure_outside_repo(args.data_root)
    test_speakers = [s.strip() for s in (args.test_speakers or "").split(",") if s.strip()]
    clip_ids = [c.strip() for c in args.clip_ids.split(",") if c.strip()] if args.clip_ids else None
    if args.split_file and test_speakers:
        raise DtError("--split-file và --test-speakers loại trừ nhau.")
    split_map = read_split_file(Path(args.split_file)) if args.split_file else None
    try:
        summary = build_manifest(root, args.dataset_id, args.kind, test_speakers, clip_ids,
                                 args.source_dataset, args.allow_pending_review, split_map)
    except ManifestError as e:
        ctx.console.say(json.dumps({"ok": False, "errors": e.errors, "warnings": e.warnings},
                                   ensure_ascii=False))
        return 1
    ctx.console.say(json.dumps(summary, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------- dòng lệnh

@dataclasses.dataclass
class Context:
    cfg: Config
    console: object
    recorder_factory: object
    player: object
    sleep: object


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dt.py", description="Công cụ thu dữ liệu thử Live Translate.")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("check-script", help="Kiểm tệp kịch bản JSONL")
    a.add_argument("--script", required=True)

    a = sub.add_parser("assign", help="Chia câu cho người nói")
    a.add_argument("--script", required=True)
    a.add_argument("--speakers", required=True, help="spk01,spk02,...")
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--out", required=True)

    a = sub.add_parser("split-sentences", help="Chia câu thành selection/test theo seed")
    a.add_argument("--script", required=True)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--out", required=True)

    a = sub.add_parser("pick-stress", help="Chọn tập câu chung cho các bộ thử khó")
    a.add_argument("--script", required=True)
    a.add_argument("--split-file", required=True)
    a.add_argument("--speaker", required=True)
    a.add_argument("--per-language", type=int, required=True)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--min-terms", type=int, help="Số câu có thuật ngữ tối thiểu mỗi ngôn ngữ (mặc định theo config.toml)")
    a.add_argument("--out", required=True)

    sub.add_parser("devices", help="Liệt kê thiết bị thu")

    a = sub.add_parser("level-check", help="Thu thử trong bộ nhớ, in mức âm")
    a.add_argument("--device", type=int)
    a.add_argument("--seconds", type=float, default=5.0)

    a = sub.add_parser("record", help="Thu theo kịch bản")
    a.add_argument("--data-root", required=True)
    a.add_argument("--dataset-id", required=True)
    a.add_argument("--speaker", required=True)
    a.add_argument("--script", required=True)
    a.add_argument("--assignment", required=True)
    a.add_argument("--device", type=int)
    a.add_argument("--condition", help="Nhãn điều kiện đọc (formats.id), ví dụ quiet; ghi vào tệp kèm")

    a = sub.add_parser("record-noise", help="Thu đoạn im lặng/nhiễu")
    a.add_argument("--data-root", required=True)
    a.add_argument("--dataset-id", required=True)
    a.add_argument("--label", required=True)
    a.add_argument("--seconds", type=float, default=60.0)
    a.add_argument("--language", choices=LANGUAGES)
    a.add_argument("--device", type=int)
    a.add_argument("--overwrite", action="store_true")

    a = sub.add_parser("build-manifest", help="Dựng dataset_manifest.json")
    a.add_argument("--data-root", required=True)
    a.add_argument("--dataset-id", required=True)
    a.add_argument("--kind", required=True)
    a.add_argument("--test-speakers")
    a.add_argument("--split-file", help="split.csv của split-sentences; loại trừ với --test-speakers")
    a.add_argument("--clip-ids")
    a.add_argument("--source-dataset", help="Bộ nguồn (bắt buộc với terminology; calibration tự tìm nếu bỏ trống)")
    a.add_argument("--allow-pending-review", action="store_true")
    return p


HANDLERS = {
    "check-script": cmd_check_script, "assign": cmd_assign, "split-sentences": cmd_split_sentences,
    "pick-stress": cmd_pick_stress, "devices": cmd_devices,
    "level-check": cmd_level_check, "record": run_record, "record-noise": run_record_noise,
    "build-manifest": run_build_manifest,
}


def main(argv=None, *, console=None, recorder_factory=None, player=None, cfg=None, sleep=None) -> int:
    args = build_parser().parse_args(argv)
    ctx = Context(cfg=cfg or load_config(), console=console or Console(),
                  recorder_factory=recorder_factory or open_sd_recorder,
                  player=player or play_sd, sleep=sleep or time.sleep)
    try:
        return HANDLERS[args.command](args, ctx)
    except DtError as e:
        ctx.console.say(f"LỖI: {e}")
        return 1
    except KeyboardInterrupt:
        ctx.console.say("\nĐã dừng. Mọi câu đã chấp nhận vẫn còn nguyên; chạy lại cùng lệnh để tiếp tục.")
        return 130


if __name__ == "__main__":
    _restore = _console_tweaks()
    try:
        sys.exit(main())
    finally:
        if _restore:
            _restore()
