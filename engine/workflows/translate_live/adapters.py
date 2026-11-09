from __future__ import annotations

import json
import os
import secrets
import sys
import tempfile
import time
import tomllib
import wave
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .entities import CAPTURE_REPORT_KEYS, SUBSCRIBER_INFO_KEYS, TRANSLATED_SEGMENT_KEYS, ClipInvalid, ClipMissing

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
LABEL_OK = 200
SESSION_ID_RANDOM_BYTES = 2  # 4 ký tự hex (formats.id)


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    """Đồng hồ hệ thống cho mã phiên; đồng hồ đơn điệu cho khoảng thời gian (quy ước 7)."""

    def utc_stamp(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")

    def monotonic(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def process_cpu(self) -> float:
        """Giây CPU của cả tiến trình (mọi luồng); chỉ để đo hiệu chuẩn."""
        return time.process_time()


MS_PER_SECOND = 1000
PCM_SAMPLE_WIDTH_BYTES = 2  # sample_format int16_le của audio_pcm_format


class CalibrationClips:
    """Đoạn hiệu chuẩn đi kèm bộ cài (C2). Chỉ đọc; không tạo âm thanh."""

    def __init__(self, directory: str, max_channels: int) -> None:
        self._dir = directory
        self._max_channels = max_channels

    def path_of(self, file_name: str) -> str:
        path = os.path.join(self._dir, file_name)
        if not os.path.isfile(path):
            raise ClipMissing(file_name)
        return path

    def duration_ms(self, path: str) -> int:
        try:
            with wave.open(path, "rb") as clip:
                rate, channels, width = clip.getframerate(), clip.getnchannels(), clip.getsampwidth()
                frames = clip.getnframes()
        except (wave.Error, EOFError, OSError) as exc:
            raise ClipInvalid(f"{os.path.basename(path)}: {type(exc).__name__}") from exc
        # Mọi tần số: capture_audio (nguồn tệp) tự đổi về 16 kHz mono bằng soxr và lấy trung bình hai kênh khi phát đoạn.
        if rate < 1 or not 1 <= channels <= self._max_channels or width != PCM_SAMPLE_WIDTH_BYTES:
            raise ClipInvalid(f"{os.path.basename(path)}: expected 16-bit PCM WAV with 1 to {self._max_channels} channels")
        return int(frames * MS_PER_SECOND / rate)


class SessionIdSource:
    """Mã phiên theo formats.id: 's' + yyyymmddThhmmss (UTC) + '-' + 4 hex thường."""

    def __init__(self, clock: SystemClock) -> None:
        self._clock = clock

    def new(self) -> str:
        return f"s{self._clock.utc_stamp()}-{secrets.token_hex(SESSION_ID_RANDOM_BYTES)}"


class PortFailure(Exception):
    """Một lối vào của workflow khác trả nhãn khác 200; body là error_body của nó."""

    def __init__(self, label: int, body: dict | None) -> None:
        super().__init__(f"port returned {label}")
        self.label = label
        self.body = body if isinstance(body, dict) else {"code": "ERR_INTERNAL", "message": "port failed", "details": None}


@dataclass
class PipelinePorts:
    """Các lối vào Routers của workflow khác do Main trao (L1). Mỗi callable nhận dict và trả (nhãn, thân)."""

    resolve_route: Callable
    start_capture: Callable
    stop_capture: Callable
    begin_recognition: Callable
    end_recognition: Callable
    set_lane_gate: Callable
    begin_translation: Callable
    translate_sentence: Callable
    end_translation: Callable
    publish_item: Callable
    publish_notice: Callable
    wait_for_subscriber: Callable | None = None  # chỉ engine replay-web cần (publish_subtitles.wait_for_subscriber)


class Pipeline:
    """Mọi lời gọi sang workflow khác đi qua đây: nhãn khác 200 thành PortFailure, thân trả về chỉ giữ khóa của hợp đồng."""

    def __init__(self, ports) -> None:
        self._ports = ports
        self._warned: set[str] = set()

    def _call(self, name: str, payload: dict):
        label, body = getattr(self._ports, name)(payload)
        if label != LABEL_OK:
            raise PortFailure(label, body)
        return body

    def resolve_route(self, direction: dict):
        return self._call("resolve_route", direction)

    def start_capture(self, request: dict) -> None:
        self._call("start_capture", request)

    def stop_capture(self, request: dict) -> dict:
        body = self._call("stop_capture", request)
        if not isinstance(body, dict) or not set(CAPTURE_REPORT_KEYS) <= set(body):
            raise PortFailure(500, None)
        return {k: body[k] for k in CAPTURE_REPORT_KEYS}

    def begin_recognition(self, request: dict) -> None:
        self._call("begin_recognition", request)

    def end_recognition(self, request: dict) -> None:
        self._call("end_recognition", request)

    def begin_translation(self, request: dict) -> None:
        self._call("begin_translation", request)

    def set_lane_gate(self, request: dict) -> None:
        self._call("set_lane_gate", request)

    def translate_sentence(self, request: dict) -> list[dict]:
        """Một bản dịch cho mỗi đích của làn (list[translated_segment]); phần tử hỏng hình dạng là PortFailure(500)."""
        body = self._call("translate_sentence", request)
        if not isinstance(body, list):
            raise PortFailure(500, None)
        items = []
        for item in body:
            if not isinstance(item, dict) or not set(TRANSLATED_SEGMENT_KEYS) <= set(item):
                raise PortFailure(500, None)
            items.append({k: item[k] for k in TRANSLATED_SEGMENT_KEYS})
        return items

    def end_translation(self, request: dict) -> None:
        self._call("end_translation", request)

    def wait_for_subscriber(self, timeout_ms: int) -> dict:
        """Chờ một giao diện đã mở luồng phụ đề và hỏi giờ; 503 (hết hạn) thành PortFailure(503)."""
        if self._ports.wait_for_subscriber is None:
            raise PortFailure(500, None)
        body = self._call("wait_for_subscriber", {"timeout_ms": timeout_ms})
        if not isinstance(body, dict) or not set(SUBSCRIBER_INFO_KEYS) <= set(body):
            raise PortFailure(500, None)
        return {k: body[k] for k in SUBSCRIBER_INFO_KEYS}

    def publish_item(self, item: dict) -> None:
        self._publish("publish_item", item)

    def publish_notice(self, notice: dict) -> None:
        self._publish("publish_notice", notice)

    def _publish(self, name: str, payload: dict) -> None:
        # Phát bản tin hỏng không được làm sập chuỗi xử lý: cảnh báo một lần.
        try:
            getattr(self._ports, name)(payload)
        except Exception as exc:
            if name not in self._warned:
                self._warned.add(name)
                print(f"translate_live: {name} failed ({type(exc).__name__}); further failures are silent", file=sys.stderr)


TEMP_PREFIX = ".text_translation_"
TEMP_SUFFIX = ".tmp"
FILE_ENCODING = "utf-8"  # không BOM


class ResultFile:
    """Tệp kết quả của engine translate-text: kiểm đích và ghi nguyên tử (tệp tạm cùng thư mục rồi os.replace)."""

    @staticmethod
    def problem_with(path) -> str | None:
        if not isinstance(path, str) or not path.strip():
            return "output_path must be a non-empty string"
        if not os.path.isabs(path):
            return "output_path must be an absolute path"
        if not os.path.isdir(os.path.dirname(path)):
            return "the folder of output_path does not exist"
        if os.path.isdir(path):
            return "output_path is a folder"
        return None

    @staticmethod
    def write_json(path: str, value: dict) -> None:
        handle, temp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=TEMP_PREFIX, suffix=TEMP_SUFFIX)
        try:
            with os.fdopen(handle, "w", encoding=FILE_ENCODING, newline="\n") as out:
                json.dump(value, out, ensure_ascii=False)
                out.flush()
                os.fsync(out.fileno())
            os.replace(temp, path)
        except BaseException:
            try:
                os.remove(temp)
            except OSError:
                pass
            raise
