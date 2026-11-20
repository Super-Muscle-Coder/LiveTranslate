# ===WCA-CHECKPOINT-START===
# workflow: score_text_eval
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
#       Test của score_text_eval xanh (adapters, lỗi, luồng chấm). Không gồm test COMET thật và e2e (cờ tắt).
#     how: >
#       bench\.venv\Scripts\python -m pytest bench\tests\score_text_eval -q  (Python 3.11.9, Windows, một lần chạy).
#     result: >
#       104 passed in 10.74s.
#     recorded_at: 2026-11-20T11:30:00+07:00
#
# NOTES:
#   - content: >
#       B-009 làm đúng plan (Việc 1-6). Chỗ plan để mở, đã chọn: (a) chrF++ chấm trên bản dịch và tham chiếu đã NFC (score_run
#       không chuẩn hóa chữ cho chrF; với chữ đã NFC kết quả y hệt); thang 0-100 như score_run, COMET thang [0, 1].
#       (b) comet_model = "Unbabel/wmt22-comet-da@<commit>", commit đọc dòng đầu tệp siêu dữ liệu tải về của mô hình (không
#       đọc được thì chỉ tên); score_run không ghi nhãn mô hình ra ranh giới nên không có tiền lệ. (c) Con COMET lỗi: RuntimeError
#       đi thẳng lên Main (500, như score_run). COMET thiếu thư mục mô hình: 404 (comet_model_dir), chỉ khi có câu cần chấm.
#       (d) Câu có reference_translation (trong bản chép tệp câu của lần chạy) là câu có chrF++/COMET; không kiểm lại
#       translation_target_lang (run_text_eval đã bảo đảm). (e) Dòng meta của câu không thuộc lần chạy: bỏ qua nhưng vẫn kiểm
#       hình dạng, trùng sentence_id (kể cả khác chiều) là 422; có bao nhiêu dòng bỏ qua thì một dòng cảnh báo ra stderr.
#       (f) translate_ms_without_first khi tập con không còn câu nào (chỉ có câu index 0) là percentile_pair rỗng
#       (median 0, p95 0, sample_count 0), như percentile_pair của score_run với n = 0. (g) Tệp text_score.json ghi tạm
#       cạnh đích rồi os.replace, ghi đè được.
#     written_at: 2026-11-10
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
import unicodedata

from .adapters import ChrfScorer, CometScorer, ManifestSource, Notifier, ScoreFiles
from .entities import (
    InputInvalid,
    MetaRow,
    NotFound,
    ResultItem,
    RunInfo,
    ScoreTextConfig,
    SentenceRow,
    SentenceScore,
    TermRef,
    TextScore,
    is_int,
    stats_of,
    text_score_dict,
    terms_correct,
)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


class ScoreTextEvalService:
    """B-009: đọc lần chạy `bench text-eval`, chấm từng câu, tổng hợp, ghi text_score.json. Không gọi mạng."""

    def __init__(self, config: ScoreTextConfig, manifests: ManifestSource, files: ScoreFiles, chrf: ChrfScorer,
                 comet: CometScorer, notifier: Notifier) -> None:
        self._c = config
        self._manifests = manifests
        self._files = files
        self._chrf = chrf
        self._comet = comet
        self._notify = notifier

    # ------------------------------------------------------------------ điểm vào
    def score(self, run_dir: str, meta_path: str) -> TextScore:
        run = self._manifests.read(run_dir)
        if not self._files.is_file(meta_path):
            raise NotFound("meta file not found", "meta_path")
        sentences = self._read_sentences(run)
        items = self._read_result(run)
        meta = self._read_meta(meta_path, run)
        rows = self._score_rows(run, sentences, items, meta)
        owner_rows = [r for r in rows if r.owner_reference]
        result = TextScore(
            run_id=run.run_id, label=run.label, source_lang=run.source_lang, target_lang=run.target_lang,
            comet_model=self._comet.model_label(), rows=tuple(rows), overall=stats_of(rows, self._c),
            owner_rewritten=stats_of(owner_rows, self._c) if owner_rows else None,
        )
        self._files.write_json_replacing(os.path.join(run_dir, self._c.output_name), text_score_dict(result))
        return result

    # ------------------------------------------------------------------ đọc đầu vào (422)
    def _short(self, text: str) -> str:
        return text[:self._c.details_max_chars]

    def _lines(self, raw: bytes, unreadable_code: str) -> list[tuple[int, str]]:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise InputInvalid("input file is not UTF-8", unreadable_code) from None
        return [(number, line) for number, line in enumerate(text.splitlines(), 1) if line.strip()]

    def _read_sentences(self, run: RunInfo) -> dict[str, SentenceRow]:
        c, codes = self._c, self._c.codes
        raw = self._files.read_bytes(run.sentences_path)
        if raw is None:
            raise InputInvalid("sentences file cannot be read", codes["sentences_unreadable"])
        sentences: dict[str, SentenceRow] = {}
        for number, line in self._lines(raw, codes["sentences_unreadable"]):
            where = f"{codes['sentence_shape']} line {number}"
            try:
                row = json.loads(line)
            except ValueError:
                raise InputInvalid("sentence line is not valid", where) from None
            if not isinstance(row, dict) or set(row) != set(c.sentence_keys) \
                    or not all(isinstance(row[k], str) for k in ("sentence_id", "language", "text")) \
                    or not all(row[k] is None or isinstance(row[k], str)
                               for k in ("reference_translation", "translation_target_lang")) \
                    or row["sentence_id"] in sentences:
                raise InputInvalid("sentence line is not valid", where)
            sentences[row["sentence_id"]] = SentenceRow(row["sentence_id"], row["text"], row["reference_translation"])
        for sentence_id in run.sentence_ids:
            if sentence_id not in sentences:
                raise InputInvalid("a sentence of the run is not in the sentences file",
                                   self._short(f"{codes['sentence_missing']} {sentence_id}"))
        return sentences

    def _read_result(self, run: RunInfo) -> list[ResultItem]:
        c, codes = self._c, self._c.codes
        raw = self._files.read_bytes(run.result_path)
        if raw is None:
            raise InputInvalid("result file cannot be read", codes["result_unreadable"])
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            raise InputInvalid("result file is not valid", codes["result_unreadable"]) from None
        if not isinstance(data, dict) or set(data) != set(c.result_keys) or not isinstance(data["items"], list):
            raise InputInvalid("result file is not valid", codes["result_shape"])
        if len(data["items"]) != len(run.sentence_ids):
            raise InputInvalid("result file does not have one item per sentence", codes["result_count"])
        items = []
        for position, item in enumerate(data["items"]):
            if not isinstance(item, dict) or set(item) != set(c.item_keys) or not is_int(item["index"]) \
                    or item["index"] != position or not isinstance(item["source"], str) \
                    or not isinstance(item["translation"], str) or not is_int(item["translate_ms"]):
                raise InputInvalid("result file has a wrong item", f"{codes['result_shape']} item {position}")
            items.append(ResultItem(position, item["translation"], item["translate_ms"]))
        return items

    def _read_meta(self, meta_path: str, run: RunInfo) -> dict[str, MetaRow]:
        c, codes = self._c, self._c.codes
        raw = self._files.read_bytes(meta_path)
        if raw is None:
            raise NotFound("meta file not found", "meta_path")
        meta: dict[str, MetaRow] = {}
        for number, line in self._lines(raw, codes["meta_unreadable"]):
            where = f"{codes['meta_shape']} line {number}"
            try:
                row = json.loads(line)
            except ValueError:
                raise InputInvalid("meta line is not valid", where) from None
            if not isinstance(row, dict) or set(row) != set(c.meta_keys) or not isinstance(row["sentence_id"], str) \
                    or not isinstance(row["owner_reference"], bool) or not isinstance(row["terms"], list):
                raise InputInvalid("meta line is not valid", where)
            if row["sentence_id"] in meta:
                raise InputInvalid("meta has the same sentence_id twice",
                                   self._short(f"{codes['meta_duplicate']} {row['sentence_id']}"))
            terms = []
            for term in row["terms"]:
                if not isinstance(term, dict) or set(term) != set(c.term_keys) or not isinstance(term["term"], str) \
                        or not isinstance(term["acceptable_translations"], list) \
                        or not all(isinstance(x, str) for x in term["acceptable_translations"]):
                    raise InputInvalid("meta line is not valid", where)
                terms.append(TermRef(term["term"], tuple(term["acceptable_translations"])))
            meta[row["sentence_id"]] = MetaRow(row["sentence_id"], row["owner_reference"], tuple(terms))
        for sentence_id in run.sentence_ids:
            if sentence_id not in meta:
                raise InputInvalid("a sentence of the run has no meta row",
                                   self._short(f"{codes['meta_missing']} {sentence_id}"))
        ignored = len(meta) - len(set(run.sentence_ids))
        if ignored:
            self._notify.note(f"note: {ignored} meta row(s) are not sentences of this run and are ignored")
        return meta

    # ------------------------------------------------------------------ chấm từng câu, theo thứ tự index
    def _score_rows(self, run: RunInfo, sentences: dict[str, SentenceRow], items: list[ResultItem],
                    meta: dict[str, MetaRow]) -> list[SentenceScore]:
        chrf: list[float | None] = []
        comet_items: list[dict] = []
        comet_rows: list[int] = []
        for item in items:
            sentence = sentences[run.sentence_ids[item.index]]
            if sentence.reference_translation is None:
                chrf.append(None)
                continue
            reference = nfc(sentence.reference_translation)
            chrf.append(self._chrf.sentence(nfc(item.translation), reference))
            comet_items.append({"src": sentence.text, "mt": item.translation, "ref": sentence.reference_translation})
            comet_rows.append(item.index)
        comet: list[float | None] = [None] * len(items)
        if comet_items:
            for index, score in zip(comet_rows, self._comet.scores(comet_items)):
                comet[index] = score
        rows = []
        for item in items:
            sentence_id = run.sentence_ids[item.index]
            row_meta = meta[sentence_id]
            rows.append(SentenceScore(
                index=item.index, sentence_id=sentence_id, owner_reference=row_meta.owner_reference,
                chrf_plus_plus=chrf[item.index], comet=comet[item.index], translate_ms=item.translate_ms,
                terms_total=len(row_meta.terms), terms_correct=terms_correct(row_meta.terms, item.translation),
            ))
        return rows
