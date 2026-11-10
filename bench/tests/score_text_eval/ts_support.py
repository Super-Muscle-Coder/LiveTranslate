"""Dụng cụ chung của test score_text_eval: lần chạy `text-eval` TỔNG HỢP dựng tay, COMET giả, dựng Services.

Mọi câu, bản dịch và thời gian ở đây là dữ liệu TEST tổng hợp chỉ để kiểm mã (ghép, thống kê, lỗi); không phải số đo.
"""
from __future__ import annotations

import dataclasses
import json
import tomllib
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[2]

from workflows.score_text_eval.adapters import ChrfScorer, ManifestSource, ScoreFiles  # noqa: E402
from workflows.score_text_eval.entities import ScoreTextConfig  # noqa: E402
from workflows.score_text_eval.routers import ScoreTextEvalRouter  # noqa: E402
from workflows.score_text_eval.services import ScoreTextEvalService  # noqa: E402

LABEL_OK, LABEL_NOT_FOUND = 200, 404

# (sentence_id, language, text, reference_translation, translation_target_lang); chỉ câu `vi` thuộc lần chạy vi->en.
SENTENCES = [
    ("t1-1", "vi", "nguon mot", "abc", "en"),
    ("t1-2", "en", "source two", "xyz", "vi"),            # khác ngôn ngữ nguồn: không thuộc lần chạy
    ("t1-3", "vi", "nguon ba", "ab", "en"),
    ("t1-4", "vi", "nguon bon", None, None),              # không có tham chiếu
    ("t1-5", "vi", "nguon nam", "hello world", "en"),
]
# bản dịch và thời gian theo thứ tự index của lần chạy (câu t1-1, t1-3, t1-4, t1-5).
TRANSLATIONS = ["abd", "abc", "any text", "hello world"]
TRANSLATE_MS = [900, 100, 120, 110]


def sentence_line(row) -> str:
    sid, language, text, ref, target = row
    return json.dumps({"sentence_id": sid, "language": language, "text": text, "reference_translation": ref,
                       "translation_target_lang": target}, ensure_ascii=False)


def meta_line(sid, owner=False, terms=()) -> str:
    return json.dumps({"sentence_id": sid, "owner_reference": owner,
                       "terms": [{"term": t, "acceptable_translations": list(a)} for t, a in terms]}, ensure_ascii=False)


DEFAULT_META = {
    "t1-1": (False, [("alpha", ["abd", "ABD"])]),                  # 1 thuật ngữ, đúng
    "t1-2": (True, []),                                            # câu của chiều khác: bị bỏ qua
    "t1-3": (True, [("beta", ["zzz"]), ("gamma", ["abc"])]),       # owner; 2 thuật ngữ, 1 đúng
    "t1-4": (False, []),
    "t1-5": (True, [("hello", ["HELLO"])]),                        # owner; casefold đúng
}


def write_meta(path: Path, meta=None) -> Path:
    meta = DEFAULT_META if meta is None else meta
    path.write_text("\n".join(meta_line(sid, owner, terms) for sid, (owner, terms) in meta.items()) + "\n",
                    encoding="utf-8")
    return path


def make_run(root: Path, sentences=SENTENCES, translations=TRANSLATIONS, translate_ms=TRANSLATE_MS, source="vi",
             target="en", sentence_ids=None, manifest_extra=None, name="run-1") -> Path:
    """Dựng thư mục lần chạy như `bench text-eval` để lại: sentences.jsonl (bản chép), kết quả, manifest."""
    run_dir = root / name
    run_dir.mkdir(parents=True)
    (run_dir / "sentences.jsonl").write_text("\n".join(sentence_line(r) for r in sentences) + "\n", encoding="utf-8")
    ids = sentence_ids if sentence_ids is not None else [r[0] for r in sentences if r[1] == source]
    items = [{"index": i, "source": "src", "translation": t, "translate_ms": ms}
             for i, (t, ms) in enumerate(zip(translations, translate_ms))]
    (run_dir / "text_translation_result.json").write_text(json.dumps(
        {"items": items, "engine_version": "9.9.9", "pack_ids": ["mt-test-1.0.0"], "load_ms": 1234}), encoding="utf-8")
    manifest = {
        "run_id": f"{name}-r0-20261110t000000", "label": name, "direction": {"source_lang": source, "target_lang": target},
        "sentences_path": str(run_dir / "sentences.jsonl"), "sentence_ids": ids,
        "result_path": str(run_dir / "text_translation_result.json"), "engine_version": "9.9.9",
        "pack_ids": ["mt-test-1.0.0"], "load_ms": 1234, "started_wall_ms": 1_700_000_000_000,
    }
    manifest.update(manifest_extra or {})
    (run_dir / "text_eval_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run_dir


def fake_read_manifest(query):
    """Thay `read_text_eval_manifest` của run_text_eval: đọc tệp manifest thô, như router thật nhưng không kiểm kiểu."""
    path = Path(query["run_dir"]) / "text_eval_manifest.json"
    if not path.is_file():
        return LABEL_NOT_FOUND, {"code": "ERR_NOT_FOUND", "message": "text eval manifest not found", "details": None}
    return LABEL_OK, json.loads(path.read_text(encoding="utf-8"))


class FakeComet:
    """KHÔNG phải COMET: điểm = (độ dài mt + độ dài ref) / 1000. Ghi lại mọi lô được hỏi."""

    def __init__(self, label: str = "fake-comet@test", missing: bool = False) -> None:
        self.batches: list[list[dict]] = []
        self._label = label
        self._missing = missing

    def model_label(self) -> str:
        return self._label

    def scores(self, items: list[dict]) -> list[float]:
        if not items:
            return []
        if self._missing:
            from workflows.score_text_eval.entities import NotFound

            raise NotFound("COMET model directory not found", "comet_model_dir")
        self.batches.append(list(items))
        return [(len(i["mt"]) + len(i["ref"])) / 1000 for i in items]


class ListNotifier:
    def __init__(self) -> None:
        self.notes: list[str] = []

    def note(self, message: str) -> None:
        self.notes.append(message)


def load_config(**overrides) -> ScoreTextConfig:
    with open(BENCH_DIR / "workflows" / "score_text_eval" / "configs.toml", "rb") as handle:
        return dataclasses.replace(ScoreTextConfig.from_toml(tomllib.load(handle)), **overrides)


class Stack:
    def __init__(self, service, router, comet, notifier, config, root: Path) -> None:
        self.service, self.router, self.comet, self.notifier, self.config, self.root = service, router, comet, notifier, config, root

    def order(self, run_dir: Path, meta_path: Path | None = None) -> dict:
        return {"run_dir": str(run_dir), "meta_path": str(meta_path or self.root / "meta.jsonl")}


def make_stack(root: Path, comet=None, write_meta_file: bool = True, **config_overrides) -> Stack:
    config = load_config(**config_overrides)
    comet = comet or FakeComet()
    notifier = ListNotifier()
    service = ScoreTextEvalService(config, ManifestSource(config, fake_read_manifest), ScoreFiles(),
                                   ChrfScorer(config.chrf_word_order), comet, notifier)
    if write_meta_file:
        write_meta(root / "meta.jsonl")
    return Stack(service, ScoreTextEvalRouter(service), comet, notifier, config, root)
