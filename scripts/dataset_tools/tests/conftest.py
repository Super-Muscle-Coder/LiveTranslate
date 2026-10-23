import sys
from pathlib import Path

import numpy as np
import pytest

TOOL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_DIR))

import dt  # noqa: E402


class FakeConsole:
    """Trả lời lần lượt các câu hỏi đã định sẵn; ghi lại mọi dòng in ra."""

    def __init__(self, answers=()):
        self.answers = list(answers)
        self.lines = []
        self.prompts = []
        self.ansi = False

    def say(self, text=""):
        self.lines.append(text)

    def ask(self, prompt):
        self.prompts.append(prompt)
        if not self.answers:
            raise AssertionError(f"Hết câu trả lời cho: {prompt}")
        return self.answers.pop(0)

    def bold(self, text):
        return f"**{text}**"

    @property
    def text(self):
        return "\n".join(self.lines)


class FakeRecorder:
    """Thiết bị giả: mỗi lần start/stop trả mảng kế tiếp (chỉ dùng trong test, không phải dữ liệu giọng nói)."""

    def __init__(self, takes, rate=48000, name="Mic giả"):
        self.takes = list(takes)
        self.sample_rate_hz = rate
        self.device_name = name
        self.overflowed = False
        self.started = 0

    def start(self):
        self.started += 1

    def stop(self):
        return self.takes.pop(0) if self.takes else np.zeros(0, dtype="<i2")


def tone(seconds=0.2, rate=48000, amp=8000):
    t = np.arange(int(seconds * rate)) / rate
    return (amp * np.sin(2 * np.pi * 440 * t)).astype("<i2")


@pytest.fixture
def cfg():
    return dt.Config(tail_seconds=0.0, countdown_seconds=0, precheck_seconds=0.01)


@pytest.fixture
def example_script():
    return TOOL_DIR / "examples" / "script_example.jsonl"


@pytest.fixture
def stress_script():
    return TOOL_DIR / "examples" / "script_stress_example.jsonl"


@pytest.fixture
def data_root(tmp_path):
    root = tmp_path / "dữ liệu thử"  # tên có dấu tiếng Việt và khoảng trắng
    (root / "consent").mkdir(parents=True)
    return root


def write_consent(root, rows):
    lines = ["speaker_id,consent_ref,signed_date,calibration_ok,withdrawn"]
    lines += [",".join(r) for r in rows]
    (root / "consent" / "consent_register.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
