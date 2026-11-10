"""Dụng cụ chung của test run_text_eval: tệp câu tổng hợp, engine giả, dựng Services."""
from __future__ import annotations

import dataclasses
import json
import sys
import tomllib
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[2]
FAKE_ENGINE = Path(__file__).resolve().parent / "fakes" / "fake_engine.py"

from workflows.run_text_eval.adapters import Clock, EngineRunner, EnvironmentProbe, EvalFiles  # noqa: E402
from workflows.run_text_eval.entities import TextEvalConfig  # noqa: E402
from workflows.run_text_eval.routers import RunTextEvalRouter  # noqa: E402
from workflows.run_text_eval.services import RunTextEvalService  # noqa: E402

DIRECTION = {"source_lang": "vi", "target_lang": "en"}
# Câu TỔNG HỢP chỉ để kiểm mã (chọn lọc, thứ tự, chép tệp); không phải dữ liệu thử thật.
ROWS = [
    ("s-001", "vi", "synthetic vi one", "synthetic en one", "en"),
    ("s-002", "en", "synthetic en two", "synthetic vi two", "vi"),
    ("s-003", "vi", "synthetic vi three", None, None),
    ("s-004", "vi", "synthetic vi four", "synthetic en four", "en"),
    ("s-005", "en", "synthetic en five", None, None),
]


def sentence_row(sentence_id, language, text, reference, target) -> dict:
    return {"sentence_id": sentence_id, "language": language, "text": text, "reference_translation": reference,
            "translation_target_lang": target}


def write_sentences(path: Path, rows=None, raw_lines: list[str] | None = None) -> Path:
    lines = raw_lines if raw_lines is not None else [json.dumps(sentence_row(*r), ensure_ascii=False) for r in (rows or ROWS)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def load_config(**overrides) -> TextEvalConfig:
    with open(BENCH_DIR / "workflows" / "run_text_eval" / "configs.toml", "rb") as handle:
        return dataclasses.replace(TextEvalConfig.from_toml(tomllib.load(handle)), **overrides)


class ListNotifier:
    def __init__(self) -> None:
        self.notes: list[str] = []

    def note(self, message: str) -> None:
        self.notes.append(message)


class Stack:
    def __init__(self, service, router, notifier, config, root: Path) -> None:
        self.service, self.router, self.notifier, self.config, self.root = service, router, notifier, config, root

    def order(self, **overrides) -> dict:
        order = {
            "label": "synthetic-cfg", "sentences_path": str(self.root / "sentences.jsonl"), "direction": dict(DIRECTION),
            "mt_threads": 2, "engine_data_root": str(self.root / "engine_data"), "pack_archives": [],
            "out_dir": str(self.root / "out"),
        }
        order.update(overrides)
        return order


def make_stack(root: Path, command: list[str] | None = None, write: bool = True, **config_overrides) -> Stack:
    config = load_config(**config_overrides)
    runner = EngineRunner(command or [sys.executable, str(FAKE_ENGINE)])
    notifier = ListNotifier()
    service = RunTextEvalService(config, EvalFiles(), runner, Clock(), notifier, EnvironmentProbe())
    if write:
        write_sentences(root / "sentences.jsonl")
    return Stack(service, RunTextEvalRouter(service, config), notifier, config, root)


def read_calls(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def argument_after(argv: list[str], flag: str) -> str:
    return argv[argv.index(flag) + 1]
