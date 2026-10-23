"""Dụng cụ chung của test summarize_runs. Mọi thư mục lần chạy là DỤNG CỤ TEST (`synthetic_run_*`), xem sr_support."""
from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

from sr_support import (
    BENCH_DIR,
    ScoreStack,
    Seg,
    clip_entry,
    make_score_stack,
    write_dataset,
    write_run,
)

from workflows.summarize_runs.adapters import Clock, ReportFiles, RunMetaFiles, ScoreCaller
from workflows.summarize_runs.entities import SummarizeConfig
from workflows.summarize_runs.routers import SummarizeRunsRouter
from workflows.summarize_runs.services import SummarizeRunsService

DETAIL = "engine_version=0.0.0-test;asr={asr};mt={mt};asr_threads={at};mt_threads={mt_threads};partials={partials}"


def detail(asr="asr-a@1", mt="mt-a@1", at=1, mt_threads=1, partials="true") -> str:
    return DETAIL.format(asr=asr, mt=mt, at=at, mt_threads=mt_threads, partials=partials)


def load_summarize_config(**overrides) -> SummarizeConfig:
    import dataclasses

    with open(BENCH_DIR / "workflows" / "summarize_runs" / "configs.toml", "rb") as handle:
        return dataclasses.replace(SummarizeConfig.from_toml(tomllib.load(handle)), **overrides)


class FixedClock(Clock):
    def __init__(self, stamp: str = "20261023T120000") -> None:
        self._stamp = stamp

    def utc_stamp(self, fmt: str) -> str:
        return self._stamp


@dataclass
class SummarizeStack:
    router: SummarizeRunsRouter
    service: SummarizeRunsService
    score: ScoreStack
    config: SummarizeConfig
    root: Path

    def order(self, dataset: Path, runs: list[Path], baseline: list[Path] | None = None, rounds: int = 1000, **over) -> dict:
        order = {"run_dirs": [str(r) for r in runs], "dataset_dir": str(dataset),
                 "baseline_run_dirs": [str(r) for r in baseline or []], "bootstrap_rounds": rounds,
                 "output_dir": str(self.root / "report_out")}
        order.update(over)
        return order

    def run(self, order: dict) -> tuple[int, dict]:
        return self.router.summarize_cli(order)

    def report_text(self, body: dict) -> str:
        return Path(body["report_path"]).read_text(encoding="utf-8")


def make_summarize_stack(root: Path, **config_overrides) -> SummarizeStack:
    score = make_score_stack(root)
    config = load_summarize_config(**config_overrides)
    service = SummarizeRunsService(config, ScoreCaller(score.router.score_in_process), RunMetaFiles(config), ReportFiles(),
                                   FixedClock())
    return SummarizeStack(SummarizeRunsRouter(service), service, score, config, root)


# ---------------------------------------------------------------------------------------------------- bộ dữ liệu lớn
SPEAKERS = ("speaker-a", "speaker-b")


def reference_of(index: int) -> str:
    """Câu đáp án tổng hợp 10 từ (chung cho mọi đoạn; chỉ số để dễ mở rộng)."""
    return "một hai ba bốn năm sáu bảy tám chín mười"


def bulk_dataset(root: Path, count: int, speakers: tuple[str, ...] = SPEAKERS, dataset_id: str = "synthetic-set") -> Path:
    clips = []
    for i in range(count):
        clips.append(clip_entry(f"k{i:03d}", speakers[i % len(speakers)], reference_text=reference_of(i),
                                reference_translation=f"reference translation {i}", translation_target_lang="en"))
    return write_dataset(root, clips, dataset_id=dataset_id)


def bulk_offsets(count: int) -> list[tuple[str, int, int]]:
    return [(f"k{i:03d}", 1000 + i * 5000, 3000 + i * 5000) for i in range(count)]


def bulk_run(root: Path, name: str, dataset: Path, count: int, *, label: str, wrong_words: dict[int, int] | None = None,
             wrong_translation: set[int] | None = None, finalize_ms: float = 100.0, translate_ms: float = 40.0,
             sent_delay_ms: float = 20.0, session_detail: str | None = None, samples: list[tuple[float, float]] | None = None,
             cpu_core_limit: int | None = None, repeat_index: int = 0, dataset_id: str = "synthetic-set",
             direction=("vi", "en")) -> Path:
    """`wrong_words`: {chỉ số đoạn: số từ bị thay} cho chữ nhận dạng; `wrong_translation`: chỉ số đoạn dịch sai (COMET giả 0,3)."""
    wrong_words = wrong_words or {}
    wrong_translation = wrong_translation or set()
    segs = []
    for i in range(count):
        words = reference_of(i).split()
        for k in range(wrong_words.get(i, 0)):
            words[k] = "sai"
        start, end = 1000 + i * 5000, 3000 + i * 5000
        translation = "bad translation" if i in wrong_translation else f"reference translation {i}"
        segs.append(Seg(i + 1, start + 100, end + 50, final=" ".join(words), partials=[(1, words[0], 300.0)],
                        finalize_ms=finalize_ms, decode_ms=50.0, speech_len_ms=2000.0, translation=translation,
                        translate_ms=translate_ms, sent_delay_ms=sent_delay_ms))
    kwargs = {} if session_detail is None else {"session_detail": session_detail}
    return write_run(root, name, dataset, bulk_offsets(count), segs, label=label, samples=samples or [(10.0, 500.0)],
                     cpu_core_limit=cpu_core_limit, repeat_index=repeat_index, dataset_id=dataset_id, direction=direction,
                     **kwargs)
