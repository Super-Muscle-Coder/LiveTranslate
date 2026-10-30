"""Dụng cụ chung của test score_run/summarize_runs.

Mọi thư mục lần chạy ở đây là DỤNG CỤ TEST do mã dựng (`synthetic_run_*`, nhật ký nhỏ có số biết trước để kiểm công thức), nằm
trong thư mục tạm của pytest. Chúng KHÔNG phải số đo, không bao giờ được ghi vào results/ hay trình bày như kết quả chạy thật.
"""
from __future__ import annotations

import json
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BENCH_DIR / "tests" / "run_replay"))

from rr_support import make_stack as make_run_replay_stack  # noqa: E402

from workflows.score_run.adapters import ChrfScorer, CometScorer, DatasetFiles, ErrorCounter, RunLogFiles, RunSource  # noqa: E402
from workflows.score_run.entities import ScoreRunConfig  # noqa: E402
from workflows.score_run.routers import ScoreRunRouter  # noqa: E402
from workflows.score_run.services import ScoreRunService  # noqa: E402

LOG_KEYS = ("v", "wall_ms", "mono_ms", "session_id", "segment_id", "stage", "event", "stream_ms", "value_ms", "count",
            "text", "detail", "peer_wall_ms", "clock_offset_ms", "client_id")
SESSION_ID = "s20261023T000000-abcd"
LEAD_MS, GAP_MS = 1000, 2000


def load_config(**overrides) -> ScoreRunConfig:
    import dataclasses

    base = BENCH_DIR / "workflows" / "score_run"
    with open(base / "configs.toml", "rb") as handle:
        raw = tomllib.load(handle)
    words = {}
    for path in (base / "number_words").glob("*.toml"):
        with open(path, "rb") as handle:
            words[path.stem] = tomllib.load(handle)
    return dataclasses.replace(ScoreRunConfig.from_toml(raw, words), **overrides)


class FakeComet(CometScorer):
    """Bộ chấm COMET giả của test: điểm = 0.9 nếu bản dịch bằng đáp án, ngược lại 0.3. Nhớ các mục đã nhận."""

    def __init__(self) -> None:
        super().__init__("unused", "unused", "unused", 1, 0, 1)
        self.calls: list[list[dict]] = []

    def scores(self, items: list[dict]) -> list[float]:
        self.calls.append(items)
        return [0.9 if item["mt"] == item["ref"] else 0.3 for item in items]


class ListNotifier:
    def __init__(self) -> None:
        self.notes: list[str] = []

    def note(self, message: str) -> None:
        self.notes.append(message)


@dataclass
class ScoreStack:
    router: ScoreRunRouter
    service: ScoreRunService
    comet: FakeComet
    notifier: ListNotifier
    config: ScoreRunConfig


def make_score_stack(tmp: Path, **config_overrides) -> ScoreStack:
    config = load_config(**config_overrides)
    run_replay = make_run_replay_stack(tmp)          # chỉ dùng read_run_manifest thật của run_replay
    comet, notifier = FakeComet(), ListNotifier()
    service = ScoreRunService(config, RunSource(run_replay.router.read_run), DatasetFiles(config), RunLogFiles(config),
                              ErrorCounter(), ChrfScorer(config.chrf_word_order), comet, notifier)
    return ScoreStack(ScoreRunRouter(service), service, comet, notifier, config)


# ---------------------------------------------------------------------------------------------------- dữ liệu
def clip_entry(clip_id: str, speaker: str = "speaker-a", **over) -> dict:
    entry = {
        "clip_id": clip_id, "speaker_id": speaker, "split": "selection", "language": "vi",
        "audio_file": f"audio/{clip_id}.wav", "duration_ms": 2000, "reference_text": None, "reference_translation": None,
        "translation_target_lang": None, "terms": [], "expect_silence": False, "mic_label": None,
    }
    entry.update(over)
    return entry


def write_dataset(root: Path, clips: list[dict], dataset_id: str = "synthetic-set") -> Path:
    directory = root / "dataset"
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {"dataset_id": dataset_id, "kind": "scripted_speech", "consent_ref": "synthetic-consent", "clips": clips}
    (directory / "dataset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return directory


def event(name: str, stage: str, mono_ms: float, **fields) -> dict:
    row = {"v": 1, "wall_ms": 1_700_000_000_000 + int(mono_ms), "mono_ms": mono_ms, "session_id": SESSION_ID,
           "segment_id": None, "stage": stage, "event": name, "stream_ms": None, "value_ms": None, "count": None,
           "text": None, "detail": None, "peer_wall_ms": None, "clock_offset_ms": None, "client_id": None}
    row.update(fields)
    assert tuple(row) == LOG_KEYS
    return row


@dataclass
class Seg:
    """Một câu của nhật ký tổng hợp. Mọi số do test đặt để công thức có đáp án biết trước."""

    segment_id: int
    start: int | None                    # stream_ms bắt đầu (speech_start, chữ tạm)
    end: int                             # stream_ms dứt câu (speech_end, câu chốt)
    final: str | None = "x"
    partials: list[tuple[int, str, float]] = field(default_factory=list)      # (count, text, value_ms)
    finalize_ms: float = 100.0
    decode_ms: float | None = 50.0
    speech_len_ms: float = 1000.0
    translation: str | None = None
    translate_ms: float = 40.0
    sent_delay_ms: float | None = 10.0   # mono(message_sent) - mono(final_emitted); None = không có bản tin bản dịch
    mono_base: float = 0.0


def segment_events(seg: Seg) -> list[dict]:
    mono = seg.mono_base if seg.mono_base else 100_000.0 + seg.segment_id * 1000
    rows = []
    sid = seg.segment_id
    if seg.start is not None:
        rows.append(event("speech_start", "vad", mono, segment_id=sid, stream_ms=seg.start))
    for count, text, value in seg.partials:
        rows.append(event("partial_emitted", "asr", mono + 1, segment_id=sid, stream_ms=seg.start, value_ms=value,
                          count=count, text=text))
    rows.append(event("speech_end", "vad", mono + 2, segment_id=sid, stream_ms=seg.end, value_ms=seg.speech_len_ms))
    if seg.final is not None:
        detail = None if seg.decode_ms is None else f"decode_ms={seg.decode_ms}"
        rows.append(event("final_emitted", "asr", mono + 3, segment_id=sid, stream_ms=seg.end, value_ms=seg.finalize_ms,
                          text=seg.final, detail=detail))
    if seg.translation is not None:
        rows.append(event("translate_done", "mt", mono + 4, segment_id=sid, stream_ms=seg.end, value_ms=seg.translate_ms,
                          count=1, text=seg.translation))
    if seg.sent_delay_ms is not None and seg.final is not None:
        rows.append(event("message_sent", "publish", mono + 3 + seg.sent_delay_ms, segment_id=sid, stream_ms=seg.end,
                          count=sid, detail="translation", text=seg.translation))
    return rows


def write_run(root: Path, name: str, dataset_dir: Path, clip_offsets: list[tuple[str, int, int]], segs: list[Seg],
              *, label: str = "synthetic-cfg", dataset_id: str = "synthetic-set", direction=("vi", "en"),
              samples: list[tuple[float, float]] | None = None, extra_events: list[dict] | None = None,
              session_detail: str = "engine_version=0.0.0-test;asr=asr-a@1;mt=mt-a@1;asr_threads=1;mt_threads=1;partials=true",
              cpu_core_limit: int | None = None, chunks_dropped: int = 0, repeat_index: int = 0,
              ui_client_id: str | None = None, ui_browser: str | None = None,
              process_events: list[dict] | None = None) -> Path:
    """Dựng thư mục `synthetic_run_<name>` đủ run_manifest.json, log_events.jsonl, resource_samples.jsonl."""
    run_dir = root / "runs" / f"synthetic_run_{name}"
    run_dir.mkdir(parents=True)
    rows = [event("session_start", "session", 90_000.0, detail=session_detail)]
    for seg in segs:
        rows += segment_events(seg)
    rows += extra_events or []
    rows.append(event("session_end", "session", 200_000.0))
    (run_dir / "log_events.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    if process_events is not None:        # B-004: nhật ký tiến trình `engine-*.jsonl` do `bench run-ui` chép vào thư mục lần chạy
        (run_dir / "engine-20261023t000000.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in process_events), encoding="utf-8")
    sample_rows = samples or []
    (run_dir / "resource_samples.jsonl").write_text(
        "".join(json.dumps({"wall_ms": 1_700_000_000_000 + i * 1000, "cpu_percent": cpu, "rss_mb": rss}) + "\n"
                for i, (cpu, rss) in enumerate(sample_rows)), encoding="utf-8")
    manifest = {
        "run_id": f"{label}-r{repeat_index}-20261023t000000", "label": label, "dataset_id": dataset_id,
        "direction": {"source_lang": direction[0], "target_lang": direction[1]}, "repeat_index": repeat_index,
        "cpu_core_limit": cpu_core_limit,
        "tuning": {"asr_threads": 1, "mt_threads": 1, "partials_enabled": True, "partial_interval_min_ms": 300,
                   "partial_interval_max_ms": 1500},
        "engine_version": "0.0.0-test", "started_wall_ms": 1_700_000_000_000,
        "clip_offsets": [{"clip_id": c, "start_stream_ms": s, "end_stream_ms": e} for c, s, e in clip_offsets],
        "log_events_path": "log_events.jsonl", "resource_samples_path": "resource_samples.jsonl",
        "session": {"session_id": SESSION_ID, "ended_reason": "source_ended", "error_code": None, "audio_duration_ms": 25000,
                    "final_segment_count": len(segs), "translated_segment_count": len(segs), "chunks_dropped": chunks_dropped,
                    "log_path": "log_events.jsonl"},
        "ui_client_id": ui_client_id, "ui_browser": ui_browser,
    }
    (run_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return run_dir


def standard_clips() -> list[dict]:
    """Bốn đoạn có lời của hai người nói và một đoạn im lặng. Dịch vi -> en."""
    return [
        clip_entry("c1", "speaker-a", reference_text="Hòa bình là mục tiêu của chúng ta", reference_translation="Peace is our goal",
                   translation_target_lang="en", terms=[{"term": "hòa bình", "acceptable_translations": ["peace", "harmony"]}]),
        clip_entry("c2", "speaker-a", reference_text="tôi đi học lúc 7 giờ", reference_translation="I go to school at seven",
                   translation_target_lang="en"),
        clip_entry("c3", "speaker-b", reference_text="hôm nay trời đẹp", reference_translation="The weather is nice today",
                   translation_target_lang="en", terms=[{"term": "trời", "acceptable_translations": ["weather", "sky"]}]),
        clip_entry("c4", "speaker-b", reference_text="chúng ta bắt đầu", reference_translation="We begin",
                   translation_target_lang="en"),
        clip_entry("c5", "speaker-b", reference_text=None, expect_silence=True),
    ]


STANDARD_OFFSETS = [("c1", 1000, 3000), ("c2", 5000, 8000), ("c3", 10000, 12500), ("c4", 14500, 17000), ("c5", 19000, 23000)]


REFERENCE_TEXT = {
    "c1": "Hòa bình là mục tiêu của chúng ta", "c2": "tôi đi học lúc 7 giờ", "c3": "hôm nay trời đẹp", "c4": "chúng ta bắt đầu",
}
REFERENCE_TRANSLATION = {
    "c1": "Peace is our goal", "c2": "I go to school at seven", "c3": "The weather is nice today", "c4": "We begin",
}


def perfect_texts() -> dict[str, tuple[str, str]]:
    """Kết quả nhận dạng và dịch trùng đáp án (chữ nhận dạng có số viết bằng chữ như bản chuẩn hóa của đáp án)."""
    texts = {clip: (REFERENCE_TEXT[clip], REFERENCE_TRANSLATION[clip]) for clip in REFERENCE_TEXT}
    return texts


def build_standard_run(root: Path, name: str, dataset_dir: Path, *, label: str = "synthetic-cfg",
                       texts: dict[str, tuple[str, str]] | None = None, finalize_ms: float = 100.0, first_text_ms: float = 300.0,
                       translate_ms: float = 40.0, sent_delay_ms: float = 20.0, decode_ms: float = 50.0,
                       samples: list[tuple[float, float]] | None = None, session_detail: str | None = None,
                       cpu_core_limit: int | None = None, repeat_index: int = 0, hallucinate_in_silence: bool = False,
                       skip_clips: tuple[str, ...] = ()) -> Path:
    """Một lần chạy tổng hợp: mỗi đoạn có lời có đúng một câu với (chữ nhận dạng, bản dịch) trong `texts`."""
    texts = texts or perfect_texts()
    segs = []
    for number, (clip_id, start, end) in enumerate(STANDARD_OFFSETS[:4], 1):
        if clip_id in skip_clips:
            continue
        source, translation = texts[clip_id]
        segs.append(Seg(number, start + 100, end + 50, final=source, partials=[(1, source.split()[0], first_text_ms)],
                        finalize_ms=finalize_ms, decode_ms=decode_ms, speech_len_ms=float(end - start),
                        translation=translation, translate_ms=translate_ms, sent_delay_ms=sent_delay_ms))
    if hallucinate_in_silence:
        segs.append(Seg(9, 19500, 20000, final="ừ", partials=[(1, "ừ", first_text_ms)], finalize_ms=finalize_ms,
                        decode_ms=decode_ms, speech_len_ms=500.0, translation=None, sent_delay_ms=None))
    kwargs = {} if session_detail is None else {"session_detail": session_detail}
    return write_run(root, name, dataset_dir, STANDARD_OFFSETS, segs, label=label, samples=samples,
                     cpu_core_limit=cpu_core_limit, repeat_index=repeat_index, **kwargs)


def score_of(stack: "ScoreStack", run_dir: Path, dataset_dir: Path) -> dict:
    label, body = stack.router.score_in_process({"run_dir": str(run_dir), "dataset_dir": str(dataset_dir)})
    assert label == 200, body
    return body
