# ===WCA-CHECKPOINT-START===
# workflow: run_text_eval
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
#       Test của run_text_eval xanh (đơn, đọc manifest, luồng dịch với engine giả, lỗi). Không gồm test e2e engine thật (cờ tắt).
#     how: >
#       bench\.venv\Scripts\python -m pytest bench\tests\run_text_eval -q  (Python 3.11.9, Windows, một lần chạy).
#     result: >
#       98 passed in 23.95s.
#     recorded_at: 2026-11-20T11:30:00+07:00
#
# NOTES:
#   - content: >
#       B-008 làm đúng plan (Việc 1-7). Chỗ plan để mở, đã chọn: (a) thư mục cha của engine_data_root/out_dir không có -> 400
#       (như output_path của E-018); gói zip không có -> 404 (như run_replay). (b) run_id = <label>-r0-<yyyymmddThhmmss>
#       (cùng quy tắc run_replay, repeat_index 0); trùng -> 400. (c) data_root của engine là CHÍNH engine_data_root (không
#       thêm thư mục con theo run_id, vì pack_archives rỗng phải dùng gói đã có trong đó). (d) started_wall_ms đọc ngay
#       trước khi chạy `translate-text` (sau khi nhập gói). (e) Lỗi sau khi tạo thư mục lần chạy: xóa thư mục lần chạy
#       (chưa có manifest); engine_data_root giữ nguyên. (f) Tệp kết quả: chỉ kiểm số items và index 0..n-1 (đúng plan) cùng
#       kiểu các trường; không so source với câu gốc. (g) environment.json là tệp phụ, không phải kiểu hợp đồng.
#     written_at: 2026-11-10
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import PureWindowsPath

from .adapters import Clock, EngineRunner, EnvironmentProbe, EvalFiles, Notifier
from .entities import (
    DIRECTION_KEYS,
    ENGINE_ORDER_KEYS,
    MANIFEST_KEYS,
    Direction,
    EngineFailed,
    EngineResult,
    EngineSummary,
    EvalNotFound,
    OrderInvalid,
    Sentence,
    SentencesInvalid,
    TextEvalConfig,
    TextEvalManifest,
    TextEvalOrder,
    is_int,
)


def is_absolute(path: str) -> bool:
    """Đường dẫn tuyệt đối kiểu Windows (ổ đĩa và gốc); không phụ thuộc hệ điều hành đang chạy test."""
    return PureWindowsPath(path).is_absolute()


def manifest_dict(manifest: TextEvalManifest) -> dict:
    data = asdict(manifest)
    data["sentence_ids"] = list(data["sentence_ids"])
    data["pack_ids"] = list(data["pack_ids"])
    assert tuple(data) == MANIFEST_KEYS
    return data


class RunTextEvalService:
    """Việc 1-7 của B-008: kiểm đơn, đọc tệp câu, chép, nhập gói, gọi `engine translate-text`, ghi manifest. Không chấm điểm."""

    def __init__(self, config: TextEvalConfig, files: EvalFiles, engine: EngineRunner, clock: Clock,
                 notifier: Notifier, probe: EnvironmentProbe) -> None:
        self._c = config
        self._files = files
        self._engine = engine
        self._clock = clock
        self._notify = notifier
        self._probe = probe
        self._id_re = config.id_regex()
        self._language_re = config.language_regex()

    # ------------------------------------------------------------------ điểm vào
    def run(self, order: TextEvalOrder) -> TextEvalManifest:
        self._check_order(order)
        raw = self._files.read_bytes(order.sentences_path)
        sentences = self._select(self._parse_sentences(raw), order)
        run_id = f"{order.label}{self._c.run_id_repeat_infix}{self._clock.utc_stamp()}"
        run_dir = os.path.join(order.out_dir, run_id)
        self._files.make_dirs(order.engine_data_root)
        self._files.make_dirs(order.out_dir)
        try:
            self._files.make_new_dir(run_dir)
        except FileExistsError:
            raise OrderInvalid("run directory already exists", run_id) from None
        try:
            return self._run_in(order, sentences, run_id, run_dir)
        except BaseException:
            self._files.remove_tree(run_dir)
            raise

    # ------------------------------------------------------------------ read_manifest (in_process, v2.2.0)
    def read_manifest(self, run_dir: str) -> TextEvalManifest:
        """Đọc text_eval_manifest của một lần chạy. Không có tệp -> EvalNotFound (404); sai hình dạng -> ValueError."""
        raw = self._files.read_bytes(os.path.join(run_dir, self._c.manifest_name))
        if raw is None:
            raise EvalNotFound("text eval manifest not found", self._c.manifest_name)
        return self._manifest_from(json.loads(raw.decode("utf-8-sig")))

    @staticmethod
    def _manifest_from(data: object) -> TextEvalManifest:
        if not isinstance(data, dict) or set(data) != set(MANIFEST_KEYS):
            raise ValueError("text_eval_manifest has wrong keys")
        direction = data["direction"]
        if not isinstance(direction, dict) or set(direction) != set(DIRECTION_KEYS)                 or not all(isinstance(direction[k], str) for k in DIRECTION_KEYS):
            raise ValueError("text_eval_manifest direction is wrong")
        strings = ("run_id", "label", "sentences_path", "result_path", "engine_version")
        ids, packs = data["sentence_ids"], data["pack_ids"]
        if not all(isinstance(data[k], str) for k in strings) or not is_int(data["load_ms"])                 or not is_int(data["started_wall_ms"])                 or not isinstance(ids, list) or not all(isinstance(x, str) for x in ids)                 or not isinstance(packs, list) or not all(isinstance(x, str) for x in packs):
            raise ValueError("text_eval_manifest values are wrong")
        return TextEvalManifest(
            run_id=data["run_id"], label=data["label"], direction=Direction(direction["source_lang"], direction["target_lang"]),
            sentences_path=data["sentences_path"], sentence_ids=tuple(ids), result_path=data["result_path"],
            engine_version=data["engine_version"], pack_ids=tuple(packs), load_ms=data["load_ms"],
            started_wall_ms=data["started_wall_ms"],
        )

    # ------------------------------------------------------------------ Việc 1 (phần tồn tại của tệp)
    def _check_order(self, order: TextEvalOrder) -> None:
        if not self._files.is_file(order.sentences_path):
            raise EvalNotFound("sentences file not found", "sentences_path")
        for archive in order.pack_archives:
            if not self._files.is_file(archive):
                raise EvalNotFound("pack archive not found", os.path.basename(archive))

    # ------------------------------------------------------------------ Việc 2
    def _short(self, text: str) -> str:
        return text[:self._c.details_max_chars]

    def _parse_sentences(self, raw: bytes | None) -> list[Sentence]:
        c = self._c
        if raw is None:
            raise SentencesInvalid("sentences file cannot be read", c.code_file_unreadable)
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise SentencesInvalid("sentences file is not UTF-8", c.code_file_unreadable) from None
        sentences: list[Sentence] = []
        seen: set[str] = set()
        for number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            where = f"line {number}"
            try:
                row = json.loads(line)
            except ValueError:
                raise SentencesInvalid("sentence line is not valid", f"{c.code_line_shape} {where}") from None
            if not isinstance(row, dict) or set(row) != set(c.sentence_keys):
                raise SentencesInvalid("sentence line is not valid", f"{c.code_line_shape} {where}")
            sentence_id, language, body = row["sentence_id"], row["language"], row["text"]
            reference, target = row["reference_translation"], row["translation_target_lang"]
            if not isinstance(sentence_id, str) or not self._id_re.match(sentence_id):
                raise SentencesInvalid("sentence line is not valid", f"{c.code_id_format} {where}")
            if sentence_id in seen:
                raise SentencesInvalid("sentence line is not valid", self._short(f"{c.code_duplicate_id} {sentence_id}"))
            seen.add(sentence_id)
            if not isinstance(language, str) or not self._language_re.match(language):
                raise SentencesInvalid("sentence line is not valid", f"{c.code_language_format} {where}")
            if not isinstance(body, str) or not body.strip():
                raise SentencesInvalid("sentence line is not valid", f"{c.code_text_empty} {where}")
            if reference is not None and (not isinstance(reference, str) or not reference.strip()):
                raise SentencesInvalid("sentence line is not valid", f"{c.code_reference_shape} {where}")
            if target is not None and (not isinstance(target, str) or not self._language_re.match(target)):
                raise SentencesInvalid("sentence line is not valid", f"{c.code_language_format} {where}")
            if (reference is None) != (target is None):
                raise SentencesInvalid("sentence line is not valid", f"{c.code_reference_shape} {where}")
            sentences.append(Sentence(sentence_id, language, body, reference, target))
        return sentences

    def _select(self, sentences: list[Sentence], order: TextEvalOrder) -> list[Sentence]:
        """Chỉ câu có language bằng ngôn ngữ nguồn, giữ thứ tự tệp; tham chiếu phải cùng ngôn ngữ đích của direction."""
        selected = [s for s in sentences if s.language == order.direction.source_lang]
        for sentence in selected:
            if sentence.translation_target_lang is not None \
                    and sentence.translation_target_lang != order.direction.target_lang:
                raise SentencesInvalid("sentence reference is for another target language",
                                       self._short(f"{self._c.code_target_mismatch} {sentence.sentence_id}"))
        if not selected:
            raise SentencesInvalid("no sentence is in the source language of the direction", self._c.code_no_sentence)
        return selected

    # ------------------------------------------------------------------ Việc 3-6
    def _run_in(self, order: TextEvalOrder, sentences: list[Sentence], run_id: str, run_dir: str) -> TextEvalManifest:
        c = self._c
        sentences_copy = os.path.join(run_dir, c.sentences_copy_name)
        result_path = os.path.join(run_dir, c.result_name)
        self._files.copy_file(order.sentences_path, sentences_copy)
        for archive in order.pack_archives:
            self._import_pack(order.engine_data_root, archive)
        engine_order_path = os.path.join(run_dir, c.engine_order_name)
        engine_order = {
            "direction": asdict(order.direction), "mt_threads": order.mt_threads,
            "sentences": [s.text for s in sentences], "output_path": result_path,
        }
        assert tuple(engine_order) == ENGINE_ORDER_KEYS
        self._files.write_text(engine_order_path, json.dumps(engine_order, ensure_ascii=False))
        started_wall_ms = self._clock.wall_ms()
        summary = self._translate(order, engine_order_path, result_path, len(sentences))
        self._check_result(result_path, len(sentences))
        manifest = TextEvalManifest(
            run_id=run_id, label=order.label, direction=order.direction, sentences_path=sentences_copy,
            sentence_ids=tuple(s.sentence_id for s in sentences), result_path=result_path,
            engine_version=summary.engine_version, pack_ids=summary.pack_ids, load_ms=summary.load_ms,
            started_wall_ms=started_wall_ms,
        )
        self._files.write_text(os.path.join(run_dir, c.environment_name),
                               json.dumps(self._environment(summary.engine_version), ensure_ascii=False, indent=2) + "\n")
        self._files.write_text(os.path.join(run_dir, c.manifest_name),
                               json.dumps(manifest_dict(manifest), ensure_ascii=False, indent=2) + "\n")
        return manifest

    def _failure_code(self, result: EngineResult) -> str:
        for line in reversed(result.stdout.splitlines()):
            if line.strip():
                try:
                    body = json.loads(line)
                except ValueError:
                    break
                if isinstance(body, dict) and isinstance(body.get("code"), str):
                    return body["code"]
                break
        return "cannot_start" if result.returncode is None else f"exit_{result.returncode}"

    def _import_pack(self, data_root: str, archive: str) -> None:
        c = self._c
        arguments = ["--mode", c.engine_mode, "--data-root", data_root, c.import_command, "--archive_path", archive]
        result = self._engine.run_to_completion(arguments, c.import_timeout_s)
        name = os.path.basename(archive)
        if result.timed_out:
            raise EngineFailed("engine import-pack timed out", self._short(f"timeout {name}"))
        if result.returncode != 0:
            raise EngineFailed("engine import-pack failed", self._short(f"{self._failure_code(result)} {name}"))

    def _translate(self, order: TextEvalOrder, engine_order_path: str, result_path: str, count: int) -> EngineSummary:
        c = self._c
        arguments = ["--mode", c.engine_mode, "--data-root", order.engine_data_root, c.translate_command,
                     "--input", engine_order_path]
        timeout_s = c.translate_base_timeout_s + count * c.translate_per_sentence_timeout_s
        result = self._engine.run_to_completion(arguments, timeout_s)
        if result.timed_out:
            raise EngineFailed("engine translate-text timed out", f"timeout {int(timeout_s)} s")
        if result.returncode != 0:
            code = self._failure_code(result)
            if result.stderr_tail:
                self._notify.note("engine stderr: " + result.stderr_tail)
            hint = (" (translate-text needs the VAD and ASR packs of the source language plus the translation pack)"
                    if code == "ERR_NOT_FOUND" else "")
            raise EngineFailed("engine translate-text failed" + hint, self._short(code))
        return self._summary(result, result_path, count)

    def _summary(self, result: EngineResult, result_path: str, count: int) -> EngineSummary:
        c = self._c
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        body = None
        if len(lines) == 1:
            try:
                body = json.loads(lines[0])
            except ValueError:
                body = None
        bad = EngineFailed("engine translate-text returned no text_translation_summary", "bad_summary")
        if not isinstance(body, dict) or set(body) != set(c.summary_keys):
            raise bad
        if not isinstance(body["output_path"], str) or not isinstance(body["engine_version"], str) \
                or not is_int(body["sentence_count"]) or not is_int(body["load_ms"]) \
                or not isinstance(body["pack_ids"], list) or not all(isinstance(x, str) for x in body["pack_ids"]):
            raise bad
        same_path = os.path.normcase(os.path.normpath(body["output_path"])) \
            == os.path.normcase(os.path.normpath(result_path))
        if body["sentence_count"] != count or not same_path:
            raise EngineFailed("engine translate-text summary does not match the order", "summary_mismatch")
        return EngineSummary(body["output_path"], body["sentence_count"], body["engine_version"],
                             tuple(body["pack_ids"]), body["load_ms"])

    def _check_result(self, result_path: str, count: int) -> None:
        c = self._c
        raw = self._files.read_bytes(result_path)
        if raw is None:
            raise EngineFailed("engine wrote no result file", "result_missing")
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            raise EngineFailed("result file is not valid", "result_shape") from None
        items = data.get("items") if isinstance(data, dict) and set(data) == set(c.result_keys) else None
        if not isinstance(items, list) or len(items) != count:
            raise EngineFailed("result file does not have one item per sentence", "result_count")
        for position, item in enumerate(items):
            if not isinstance(item, dict) or set(item) != set(c.item_keys) or not is_int(item["index"]) \
                    or item["index"] != position or not isinstance(item["translation"], str):
                raise EngineFailed("result file has a wrong item", self._short(f"result_item {position}"))

    # ------------------------------------------------------------------ Việc 6: environment.json (tệp phụ)
    def _environment(self, engine_version: str) -> dict:
        p = self._probe
        return {
            "cpu": p.cpu_name(), "logical_cores": p.logical_cores(), "physical_cores": p.physical_cores(),
            "ram_mb": p.ram_mb(), "os": p.os_description(), "python": p.python_version(),
            "libraries": {name: p.library_version(name) for name in self._c.environment_libraries},
            "engine_version": engine_version,
        }
