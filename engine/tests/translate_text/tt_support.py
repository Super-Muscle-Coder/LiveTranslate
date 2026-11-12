"""Bản giả và dụng cụ chung cho test translate_text: không cần mô hình thật.

Ngôn ngữ trong test chỉ là dữ liệu mẫu; workflow không biết ngôn ngữ nào.
"""
from __future__ import annotations

import json
import tomllib
from pathlib import Path

from workflows.translate_text.adapters import read_workflow_configs
from workflows.translate_text.entities import TranslateTextConfig
from workflows.translate_text.routers import TranslateTextRouter

ENGINE_DIR = Path(__file__).resolve().parents[2]
SESSION_ID = "s20261020T095300-a1b2"
OTHER_SESSION_ID = "s20261020T095301-c3d4"
VI_EN = {"source_lang": "vi", "target_lang": "en"}
EN_VI = {"source_lang": "en", "target_lang": "vi"}
EN_DE = {"source_lang": "en", "target_lang": "de"}
OPTIONS = {"source_prefix_template": "{source_lang}: ",
           "strip_output_prefix_templates": ["{source_lang}: ", "{target_lang}: "]}
REQUIRED = ["model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"]
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True,
          "partial_interval_min_ms": 300, "partial_interval_max_ms": 800}


def shared_toml() -> dict:
    with open(ENGINE_DIR / "configs" / "shared_values.toml", "rb") as f:
        return tomllib.load(f)


# Bản giả mặc định chỉ đổi chữ hoa/thường, mà so sánh "chưa dịch" dùng casefold: các test cũ (viết trước E-020) tắt lần thử lại
# bằng ngưỡng từ cao vô hạn; test của E-020 đặt lại retry_min_words = cấu hình thật.
NO_RETRY_MIN_WORDS = 10 ** 9


def make_config(**overrides) -> TranslateTextConfig:
    return TranslateTextConfig.from_values(
        shared_toml()["pack_file_layouts"], {**read_workflow_configs(), "retry_min_words": NO_RETRY_MIN_WORDS, **overrides})


def real_retry_min_words() -> int:
    return read_workflow_configs()["retry_min_words"]


class FakeClock:
    def __init__(self):
        self.t = 100.0

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class FakeEventLog:
    def __init__(self, fail: bool = False):
        self.events: list[dict] = []
        self.fail = fail

    def emit(self, stage, event, **fields):
        if self.fail:
            raise OSError("log disk gone")
        self.events.append({"stage": stage, "event": event, **fields})

    def of(self, event: str) -> list[dict]:
        return [e for e in self.events if e["event"] == event]


class FakeModel:
    """Bộ dịch giả: token là từ tách theo khoảng trắng; ghi lại mọi chuỗi token nhận được.

    translate_fn(tokens_without_eos) -> list[str]; mặc định trả lại chính các token đó đổi sang chữ hoa
    (ký hiệu giữ chỗ dạng TERM1 không đổi), kèm tiền tố đầu ra nếu có.
    """

    def __init__(self, translate_fn=None, output_prefix: list[str] | None = None, delay=None):
        self.calls: list[list[str]] = []
        self.beams: list = []
        self.output_prefix = output_prefix or []
        self.translate_fn = translate_fn
        self.delay = delay

    def encode(self, text: str) -> list[str]:
        return text.split(" ")

    def decode(self, tokens: list[str]) -> str:
        return " ".join(tokens)

    def translate_tokens(self, tokens: list[str], beam_size: int | None = None) -> list[str]:
        self.calls.append(list(tokens))
        self.beams.append(beam_size)
        body = tokens[:-1]
        if self.delay:
            self.delay()
        if self.translate_fn is not None:
            return self.translate_fn(body)
        if body and body[0].endswith(":"):  # bỏ tiền tố nguồn như mô hình thật
            body = body[1:]
        return self.output_prefix + [t if t.startswith("TERM") else t.upper() for t in body]


def make_pack_dir(root: Path, name: str, *, options=OPTIONS, omit=(), glossary=None, glossary_name="glossary.json",
                  raw_options: str | None = None) -> Path:
    directory = root / name
    directory.mkdir(parents=True, exist_ok=True)
    for file_name in REQUIRED:
        if file_name in omit:
            continue
        if file_name == "ct2_options.json":
            (directory / file_name).write_text(raw_options if raw_options is not None else json.dumps(options),
                                               encoding="utf-8")
        else:
            (directory / file_name).write_bytes(b"x")
    if glossary is not None:
        (directory / glossary_name).write_text(json.dumps(glossary), encoding="utf-8")
    return directory


def pack_payload(files_dir: Path, *, pack_id="mt-fake", directions=(VI_EN, EN_VI), kind="mt",
                 engine_type="ct2_seq2seq", glossary_file=None, version="1.0.0") -> dict:
    languages = sorted({d["source_lang"] for d in directions} | {d["target_lang"] for d in directions})
    return {
        "pack_id": pack_id, "version": version, "kind": kind, "engine_type": engine_type,
        "directions": [dict(d) for d in directions], "languages": languages, "commit_mode": None,
        "needs_punctuation": False, "recommended_threads": 2, "files_dir": str(files_dir), "glossary_file": glossary_file,
    }


def hop(direction: dict, pack: dict) -> dict:
    return {"hop_direction": dict(direction), "pack": pack}


def table(direction: dict, *pairs: tuple[str, str]) -> dict:
    return {"direction": dict(direction), "entries": [{"source_term": s, "target_term": t} for s, t in pairs]}


def target(hops: list[dict], target_lang: str | None = None) -> dict:
    """Một translation_target (2.0.0); target_lang mặc định lấy từ chặng cuối."""
    if target_lang is None:
        last = hops[-1].get("hop_direction") if hops and isinstance(hops[-1], dict) else None
        target_lang = last["target_lang"] if isinstance(last, dict) and "target_lang" in last else "en"
    return {"target_lang": target_lang, "hops": hops}


def begin_payload(hops: list[dict], *, session_id=SESSION_ID, log_text=False, mt_threads=2, lane_id=1, targets=None) -> dict:
    """Mặc định một làn một đích (đường `hops`); `targets` cho nhiều đích."""
    return {"session_id": session_id, "lane_id": lane_id, "targets": targets if targets is not None else [target(hops)],
            "tuning": {**TUNING, "mt_threads": mt_threads}, "log_text": log_text}


def request_payload(text: str, segment_id: int = 1, session_id: str = SESSION_ID, lane_id: int = 1) -> dict:
    return {"session_id": session_id, "lane_id": lane_id, "segment_id": segment_id, "text": text}


def unwrap(result):
    """Phiên bản một đích của kết quả translate_sentence: (200, [một phần tử]) -> (200, phần tử). Nhãn khác hoặc nhiều đích giữ nguyên."""
    code, body = result
    if code == 200 and isinstance(body, list) and len(body) == 1:
        return code, body[0]
    return code, body


class Harness:
    """Router + bản giả. glossary: dict {(source, target): [(từ nguồn, từ đích)...]} cho bộ của người dùng."""

    def __init__(self, tmp_path: Path, *, models: dict | None = None, user_glossary: dict | None = None,
                 lookup=None, config: dict | None = None, log_fail: bool = False, glossary_enabled=True, settings_lookup=None):
        self.tmp_path = tmp_path
        self.log = FakeEventLog(fail=log_fail)
        self.clock = FakeClock()
        self.models = models if models is not None else {}
        self.loads: list[tuple] = []
        self.lookups: list[dict] = []
        self.user_glossary = user_glossary or {}
        self._lookup = lookup
        self.glossary_enabled = glossary_enabled
        self.settings_reads = 0
        self._settings_lookup = settings_lookup
        self.router = TranslateTextRouter(
            make_config(**(config or {})), self.log, self.glossary_lookup, self.settings_lookup,
            model_factory=self.model_factory, clock=self.clock,
        )

    def model_factory(self, pack, required_files, threads, config):
        self.loads.append((pack.pack_id, pack.version, threads))
        return self.models.setdefault(pack.pack_id, FakeModel())

    def settings_lookup(self):
        self.settings_reads += 1
        if self._settings_lookup is not None:
            return self._settings_lookup()
        return 200, {"glossary_enabled": self.glossary_enabled}

    def glossary_lookup(self, direction: dict):
        self.lookups.append(dict(direction))
        if self._lookup is not None:
            return self._lookup(direction)
        pairs = self.user_glossary.get((direction["source_lang"], direction["target_lang"]), [])
        return 200, table(direction, *pairs)

    def pack(self, name="pack", **kwargs) -> dict:
        omit = kwargs.pop("omit", ())
        options = kwargs.pop("options", OPTIONS)
        glossary = kwargs.pop("glossary", None)
        glossary_file = "glossary.json" if glossary is not None else kwargs.pop("glossary_file", None)
        files_dir = make_pack_dir(self.tmp_path, name, options=options, omit=omit, glossary=glossary)
        return pack_payload(files_dir, pack_id=kwargs.pop("pack_id", f"mt-{name}"), glossary_file=glossary_file, **kwargs)

    def begin(self, hops, **kwargs):
        return self.router.begin_translation(begin_payload(hops, **kwargs))

    def say(self, text, segment_id=1, session_id=SESSION_ID, lane_id=1):
        return unwrap(self.say_all(text, segment_id, session_id, lane_id))

    def say_all(self, text, segment_id=1, session_id=SESSION_ID, lane_id=1):
        return self.router.translate_sentence(request_payload(text, segment_id, session_id, lane_id))

    def end(self, session_id=SESSION_ID, lane_id=1):
        return self.router.end_translation({"session_id": session_id, "lane_id": lane_id})
