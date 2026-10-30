"""Dụng cụ cho test export_diagnostics: thư mục nhật ký và exports thật (tmp_path), cài đặt từ manage_settings thật."""
from __future__ import annotations

import json
import os
import zipfile
import tomllib
from pathlib import Path

from workflows.export_diagnostics.adapters import read_workflow_configs
from workflows.export_diagnostics.entities import ExportDiagnosticsConfig
from workflows.export_diagnostics.routers import ExportDiagnosticsRouter
from workflows.manage_settings import adapters as settings_adapters
from workflows.manage_settings.entities import ManageSettingsConfig
from workflows.manage_settings.routers import ManageSettingsRouter

# Dải cỡ chữ lấy từ shared_values (nguồn duy nhất), như Main.
with open(Path(__file__).resolve().parents[2] / "configs" / "shared_values.toml", "rb") as _f:
    FONT_SCALE_RANGE = tomllib.load(_f)["subtitle_font_scale_range"]

SECRET_WORDS = "lời bí mật của người nói"


def make_config(log_dir, exports_dir, accept_target_path=False, **overrides) -> ExportDiagnosticsConfig:
    return ExportDiagnosticsConfig.from_values(
        str(log_dir), str(exports_dir), accept_target_path, {**read_workflow_configs(), **overrides},
    )


class StepNames:
    """Tên gói tăng dần (cùng mẫu bundle_name_pattern) để test thứ tự giữ/xóa không phụ thuộc đồng hồ."""

    def __init__(self, start: int = 0):
        self.n = start

    def new(self) -> str:
        self.n += 1
        return f"diagnostics-20261025T1000{self.n:02d}-{self.n:04x}.zip"


class FakeEvents:
    """event_log giả: ghi lại mọi emit; fail=True thì ném OSError như đĩa nhật ký hỏng."""

    def __init__(self, fail: bool = False):
        self.fail = fail
        self.records: list[dict] = []

    def emit(self, stage, event, **fields):
        if self.fail:
            raise OSError("log disk gone")
        self.records.append({"stage": stage, "event": event, **fields})


class Rig:
    def __init__(self, tmp_path: Path, accept_target_path=False, names=None, event_log=None, **overrides):
        self.events = event_log if event_log is not None else FakeEvents()
        self.tmp = tmp_path
        self.log_dir = tmp_path / "logs"
        self.exports_dir = tmp_path / "exports"
        self.log_dir.mkdir()
        settings_config = ManageSettingsConfig.from_values(
            str(tmp_path / "settings.json"), FONT_SCALE_RANGE, settings_adapters.read_workflow_configs(),
        )
        self.settings = ManageSettingsRouter(settings_config)
        self.config = make_config(self.log_dir, self.exports_dir, accept_target_path, **overrides)
        self.router = ExportDiagnosticsRouter(self.config, self.settings.get_settings_local, self.events, names=names or StepNames())

    def write_log(self, name: str, lines, mtime: float | None = None, trailing_newline: bool = True) -> Path:
        path = self.log_dir / name
        text = "\n".join(lines) + ("\n" if trailing_newline else "")
        path.write_bytes(text.encode("utf-8"))
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def export(self, target_path=None):
        return self.router.export_bundle({"target_path": target_path})

    def export_ok(self, target_path=None) -> dict:
        label, body = self.export(target_path)
        assert label == 200, body
        return body

    def bundles(self) -> list[str]:
        return sorted(p.name for p in self.exports_dir.iterdir()) if self.exports_dir.exists() else []


def event(**fields) -> dict:
    base = {
        "v": 1, "wall_ms": 1_700_000_000_000, "mono_ms": 5, "session_id": "s20261025T100000-ab12", "segment_id": None,
        "stage": "asr", "event": "final_emitted", "stream_ms": None, "value_ms": None, "count": None, "text": None,
        "detail": None, "peer_wall_ms": None, "clock_offset_ms": None, "client_id": None,
    }
    return {**base, **fields}


def line(**fields) -> str:
    return json.dumps(event(**fields), ensure_ascii=False, separators=(",", ":"))


def open_zip(path: str) -> zipfile.ZipFile:
    return zipfile.ZipFile(path)


def zip_lines(path: str, name: str) -> list[dict]:
    with zipfile.ZipFile(path) as bundle:
        return [json.loads(row) for row in bundle.read(name).decode("utf-8").splitlines()]
