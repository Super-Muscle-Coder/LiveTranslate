# ===WCA-CHECKPOINT-START===
# workflow: validate_dataset
# clause: clause_c_bench
# component: services
# last_updated_by: coding-agent@2026-11-20#C-004
# last_updated_at: 2026-11-20T11:35:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test của validate_dataset xanh (mã vấn đề E_/W_, hình dạng manifest, WAV, người nói, phần chia).
#     how: >
#       bench\.venv\Scripts\python -m pytest bench\tests\validate_dataset -q  (Python 3.11.9, Windows, một lần chạy).
#     result: >
#       60 passed in 1.58s.
#     recorded_at: 2026-11-20T11:30:00+07:00
#
# NOTES:
#   - content: >
#       Quyết định V1-V6 của plan B-002, làm đúng như plan. Chỗ plan để mở, đã chọn: (a) manifest không phải UTF-8/JSON
#       hoặc sai hình dạng cấp ngoài (khóa thừa/thiếu, sai kiểu, sai enum dataset_kind) -> một vấn đề E_MANIFEST_SHAPE
#       không có clip_id rồi dừng (không đoán tiếp), báo cáo có speaker_count 0; (b) đoạn sai hình dạng
#       (khóa, kiểu, enum split, terms) -> E_MANIFEST_SHAPE kèm clip_id nếu đọc được, các kiểm khác bỏ qua đoạn đó và
#       đoạn đó không tính vào speaker_count; (c) W_NO_TERMS và W_SPLIT_NONE báo theo từng đoạn, còn
#       W_SPEAKER_IN_BOTH_SPLITS báo theo từng người nói (clip_id null) theo thứ tự tên; (d) WAV không phải PCM 16 bit
#       một kênh, hoặc tần số 0 -> E_AUDIO_FORMAT; (e) thứ tự vấn đề: vấn đề cấp bộ dữ liệu (id, phiếu đồng ý) xếp đầu,
#       rồi theo thứ tự đoạn trong manifest, vấn đề theo người nói xếp cuối.
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import PureWindowsPath

from .adapters import DatasetFiles
from .entities import (
    DatasetNotFound,
    DatasetReport,
    Issue,
    ValidateConfig,
    WavUnreadable,
)

MS_PER_SECOND = 1000


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_str_or_none(value: object) -> bool:
    return value is None or isinstance(value, str)


class ValidateDatasetService:
    """V1-V6. Chỉ báo cáo; không sửa tệp nào của bộ dữ liệu."""

    def __init__(self, config: ValidateConfig, files: DatasetFiles) -> None:
        self._c = config
        self._files = files
        self._id_re = re.compile(config.id_pattern)
        self._language_re = re.compile(config.language_pattern)

    def validate(self, dataset_dir: str) -> DatasetReport:
        c = self._c
        if not self._files.dir_exists(dataset_dir):
            raise DatasetNotFound("dataset directory not found", "dataset_dir")
        raw = self._files.read_manifest(dataset_dir, c.manifest_name)
        if raw is None:
            raise DatasetNotFound("dataset manifest not found", c.manifest_name)
        try:
            manifest = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            return self._shape_report("", 0, "manifest is not UTF-8 JSON")
        problems = self._manifest_shape(manifest)
        if problems:
            clips = manifest.get("clips") if isinstance(manifest, dict) else None
            dataset_id = manifest.get("dataset_id") if isinstance(manifest, dict) else None
            return self._shape_report(
                dataset_id if isinstance(dataset_id, str) else "", len(clips) if isinstance(clips, list) else 0,
                "; ".join(problems))
        issues: list[Issue] = []
        self._check_dataset(manifest, issues)
        clips = manifest["clips"]
        valid_clips: list[dict] = []
        seen_ids: set[str] = set()
        for clip in clips:
            clip_problems = self._clip_shape(clip)
            clip_id = clip.get("clip_id") if isinstance(clip, dict) else None
            if clip_problems:
                issues.append(Issue(clip_id if isinstance(clip_id, str) else None, c.codes.manifest_shape,
                                    "clip shape is wrong: " + "; ".join(clip_problems)))
                continue
            valid_clips.append(clip)
            self._check_clip(dataset_dir, manifest["kind"], clip, seen_ids, issues)
        self._check_speaker_splits(valid_clips, issues)
        speakers = {clip["speaker_id"] for clip in valid_clips} - {c.no_speaker}
        ok = not any(issue.code.startswith(c.error_prefix) for issue in issues)
        return DatasetReport(manifest["dataset_id"], ok, len(clips), len(speakers), tuple(issues))

    # ------------------------------------------------------------------ hình dạng
    def _shape_report(self, dataset_id: str, clip_count: int, message: str) -> DatasetReport:
        text = "manifest shape is wrong: " + message[:self._c.details_max_chars]
        return DatasetReport(dataset_id, False, clip_count, 0, (Issue(None, self._c.codes.manifest_shape, text),))

    def _manifest_shape(self, manifest: object) -> list[str]:
        c = self._c
        if not isinstance(manifest, dict):
            return ["manifest is not a JSON object"]
        if set(manifest) != set(c.manifest_keys):
            return [f"keys: missing={sorted(set(c.manifest_keys) - set(manifest))} "
                    f"extra={sorted(set(manifest) - set(c.manifest_keys))}"]
        problems = []
        if not isinstance(manifest["dataset_id"], str):
            problems.append("dataset_id is not a string")
        if not isinstance(manifest["kind"], str) or manifest["kind"] not in c.dataset_kinds:
            problems.append("kind is not a dataset_kind")
        if not isinstance(manifest["consent_ref"], str):
            problems.append("consent_ref is not a string")
        if not isinstance(manifest["clips"], list):
            problems.append("clips is not a list")
        return problems

    def _clip_shape(self, clip: object) -> list[str]:
        c = self._c
        if not isinstance(clip, dict):
            return ["clip is not an object"]
        if set(clip) != set(c.clip_keys):
            return [f"keys: missing={sorted(set(c.clip_keys) - set(clip))} extra={sorted(set(clip) - set(c.clip_keys))}"]
        problems = []
        for key in ("clip_id", "speaker_id", "language", "audio_file"):
            if not isinstance(clip[key], str):
                problems.append(f"{key} is not a string")
        if not isinstance(clip["split"], str) or clip["split"] not in c.splits:
            problems.append("split is not selection/test/none")
        if not _is_int(clip["duration_ms"]):
            problems.append("duration_ms is not an integer")
        for key in ("reference_text", "reference_translation", "translation_target_lang", "mic_label"):
            if not _is_str_or_none(clip[key]):
                problems.append(f"{key} is not a string or null")
        if not isinstance(clip["expect_silence"], bool):
            problems.append("expect_silence is not a boolean")
        if not self._terms_shape(clip["terms"]):
            problems.append("terms is not a list of term_reference")
        return problems

    def _terms_shape(self, terms: object) -> bool:
        if not isinstance(terms, list):
            return False
        for term in terms:
            if not isinstance(term, dict) or set(term) != set(self._c.term_keys):
                return False
            translations = term["acceptable_translations"]
            if not isinstance(term["term"], str) or not isinstance(translations, list) \
                    or not all(isinstance(t, str) for t in translations):
                return False
        return True

    # ------------------------------------------------------------------ kiểm nội dung
    def _check_dataset(self, manifest: dict, issues: list[Issue]) -> None:
        codes = self._c.codes
        if not self._id_re.match(manifest["dataset_id"]):
            issues.append(Issue(None, codes.id_format, "dataset_id has wrong format"))
        if not manifest["consent_ref"].strip():
            issues.append(Issue(None, codes.consent_missing, "consent_ref is empty"))

    def _check_clip(self, dataset_dir: str, kind: str, clip: dict, seen_ids: set[str], issues: list[Issue]) -> None:
        c = self._c
        clip_id = clip["clip_id"]

        def add(code: str, message: str) -> None:
            issues.append(Issue(clip_id, code, message))

        if not self._id_re.match(clip_id):
            add(c.codes.id_format, "clip_id has wrong format")
        if clip_id in seen_ids:
            add(c.codes.duplicate_clip_id, "clip_id appears more than once")
        seen_ids.add(clip_id)
        if not self._id_re.match(clip["speaker_id"]):
            add(c.codes.id_format, "speaker_id has wrong format")
        if not self._language_re.match(clip["language"]):
            add(c.codes.language_format, "language has wrong format")
        target = clip["translation_target_lang"]
        if target is not None and not self._language_re.match(target):
            add(c.codes.language_format, "translation_target_lang has wrong format")
        self._check_audio(dataset_dir, clip, add)
        self._check_references(kind, clip, add)
        if clip["split"] == c.split_none and kind in c.split_required_kinds:
            add(c.codes.split_none, "clip is not assigned to selection or test")

    def _check_audio(self, dataset_dir: str, clip: dict, add) -> None:
        c = self._c
        relative = clip["audio_file"]
        path = PureWindowsPath(relative)
        if not relative or path.is_absolute() or path.drive or path.root or ".." in path.parts:
            add(c.codes.audio_path, "audio_file must be a relative path without '..'")
            return
        if not self._files.file_exists(dataset_dir, relative):
            add(c.codes.audio_missing, "audio file does not exist")
            return
        try:
            info = self._files.probe_wav(dataset_dir, relative)
        except WavUnreadable:
            add(c.codes.audio_format, "audio file cannot be opened as PCM WAV")
            return
        if (info.channels != c.wav_channels or info.sample_width_bytes != c.wav_sample_width_bytes
                or info.sample_rate_hz <= 0):
            add(c.codes.audio_format, "audio must be PCM 16 bit, one channel")
            return
        actual_ms = info.frame_count * MS_PER_SECOND / info.sample_rate_hz
        if abs(actual_ms - clip["duration_ms"]) > c.duration_tolerance_ms:
            add(c.codes.duration_mismatch,
                f"duration_ms is {clip['duration_ms']} but the audio is {round(actual_ms)} ms")

    def _check_references(self, kind: str, clip: dict, add) -> None:
        c = self._c
        text, translation = clip["reference_text"], clip["reference_translation"]
        silent = clip["expect_silence"]
        if silent and (text is not None or translation is not None):
            add(c.codes.silence_has_reference, "a clip that expects silence has a reference")
        if kind in c.scored_kinds and not silent and text is None:
            add(c.codes.reference_missing, "reference_text is missing")
        if translation is not None and (clip["translation_target_lang"] is None
                                        or clip["translation_target_lang"] == clip["language"]):
            add(c.codes.translation_lang, "reference_translation needs a target language different from language")
        if kind == c.terminology_kind and not clip["terms"]:
            add(c.codes.no_terms, "terminology clip has no terms")
        if kind == c.silence_kind and not silent:
            add(c.codes.silence_flag, "a silence_noise dataset clip must expect silence")

    def _check_speaker_splits(self, clips: list[dict], issues: list[Issue]) -> None:
        c = self._c
        splits: dict[str, set[str]] = defaultdict(set)
        for clip in clips:
            splits[clip["speaker_id"]].add(clip["split"])
        for speaker in sorted(splits):
            if speaker != c.no_speaker and {c.split_selection, c.split_test} <= splits[speaker]:
                issues.append(Issue(None, c.codes.speaker_in_both_splits,
                                    f"speaker {speaker} has clips in both selection and test"))
