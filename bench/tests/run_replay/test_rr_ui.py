"""`bench run-ui` (B-004) với engine giả (`replay-web`) và trình duyệt giả: tệp sẵn sàng, token, thứ tự đóng, ghim nhân, lỗi 502.

Engine giả và trình duyệt giả là DỤNG CỤ TEST; thư mục lần chạy là dụng cụ do mã dựng, không phải số đo.
"""
from __future__ import annotations

import dataclasses
import glob
import json
import os
import tempfile
from pathlib import Path

import psutil
import pytest
from rr_support import argument_after, load_config, make_dataset, make_stack, read_calls

from workflows.run_replay.entities import BrowserUnavailable, RUN_MANIFEST_KEYS

SECRET = "SECRETTOKEN123"
FAKE_CLIENT = "ui-fake-0001"


class FakeBrowser:
    """Trình duyệt giả: ghi lại URL đã mở và thứ tự launch/pin/open/close vào `events` dùng chung."""

    version = "0.0.0-fake"

    def __init__(self, events: list, calls_path: str, marker: str, pinned: int, fail_launch: bool, fail_open: bool) -> None:
        self._events, self._calls_path, self._marker = events, calls_path, marker
        self._pinned, self._fail_launch, self._fail_open = pinned, fail_launch, fail_open

    @property
    def pinned_count(self) -> int:
        return self._pinned

    def _engine_alive(self, grace_s: float = 0.5) -> bool:
        """Còn tiến trình engine giả nào sau `grace_s` không (TerminateProcess xong hơi trễ sau khi bench thấy tiến trình gốc thoát)."""
        import time

        pids = {c["pid"] for c in read_calls(Path(self._calls_path)) if "pid" in c}
        deadline = time.monotonic() + grace_s
        while time.monotonic() < deadline:
            if not any(psutil.pid_exists(pid) for pid in pids):
                return False
            time.sleep(0.02)
        return any(psutil.pid_exists(pid) for pid in pids)

    def launch(self) -> None:
        self._events.append(("launch",))
        if self._fail_launch:
            raise BrowserUnavailable("FakeLaunchError")

    def pin(self, cpus, settle_ms, poll_ms) -> None:
        self._events.append(("pin", tuple(cpus)))

    def repin(self, cpus) -> None:
        self._events.append(("repin", tuple(cpus)))

    def open_page(self, url: str) -> None:
        ready_files = glob.glob(os.path.join(tempfile.gettempdir(), "lt-bench-ready-*", "ready.json"))
        self._events.append(("open_page", url, bool(ready_files)))
        if self._fail_open:
            raise BrowserUnavailable("FakeOpenError")

    def close(self) -> None:
        self._events.append(("close", os.path.exists(self._marker), self._engine_alive()))


class FakeBrowsers:
    def __init__(self, calls_path: str, marker: str, pinned: int = 0, fail_launch: bool = False,
                 fail_open: bool = False) -> None:
        self.events: list = []
        self.created = 0
        self._args = (calls_path, marker, pinned, fail_launch, fail_open)

    def new(self) -> FakeBrowser:
        self.created += 1
        return FakeBrowser(self.events, *self._args)


def web_stack(root: Path, fake_env, pinned: int = 0, fail_launch: bool = False, fail_open: bool = False, **web):
    marker = str(root / "engine_exit_marker")
    fake_env.set("FAKE_WEB_EXIT_MARKER", marker)
    browsers = FakeBrowsers(str(fake_env.calls), marker, pinned, fail_launch, fail_open)
    base = load_config()
    stack = make_stack(root, browsers=browsers, web=dataclasses.replace(base.web, **{"ui_linger_ms": 200, **web}))
    return stack, browsers


def engine_is_dead(fake_env, timeout_s: float = 5.0) -> bool:
    """Mọi tiến trình engine giả đã ghi lại không còn (TerminateProcess xong hơi trễ sau khi bench thấy tiến trình gốc thoát)."""
    import time

    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not any(psutil.pid_exists(c["pid"]) for c in read_calls(fake_env.calls)):
            return True
        time.sleep(0.05)
    return False


def run_ui(stack, order):
    return stack.router.run_ui_cli(order)


def run_ui_ok(stack, order):
    label, body = run_ui(stack, order)
    assert label == 200, body
    return body


def kinds(browsers: FakeBrowsers) -> list[str]:
    return [e[0] for e in browsers.events]


# ---------------------------------------------------------------- kết quả và hình dạng
def test_run_ui_records_the_ui_client_and_the_browser_in_the_manifest(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env)
    manifest = run_ui_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    assert tuple(manifest) == RUN_MANIFEST_KEYS
    assert manifest["ui_client_id"] == FAKE_CLIENT
    assert manifest["ui_browser"] == "msedge 0.0.0-fake headless"
    saved = json.loads((tmp_path / "out" / manifest["run_id"] / "run_manifest.json").read_text(encoding="utf-8"))
    assert saved == manifest
    assert stack.service.read_run_manifest(str(tmp_path / "out" / manifest["run_id"])).ui_client_id == FAKE_CLIENT


def test_bench_run_writes_both_new_manifest_keys_as_null(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env)
    label, body = stack.router.run_cli(stack.order(make_dataset(tmp_path)))
    assert label == 200 and body[0]["ui_client_id"] is None and body[0]["ui_browser"] is None
    run_dir = tmp_path / "out" / body[0]["run_id"]
    assert not list(run_dir.glob("engine-*.jsonl"))                      # nhật ký tiến trình chỉ chép ở run-ui


def test_a_manifest_without_the_1_2_0_keys_is_rejected_by_read_run(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env)
    manifest = run_ui_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    run_dir = tmp_path / "out" / manifest["run_id"]
    old = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    del old["ui_client_id"], old["ui_browser"]
    (run_dir / "run_manifest.json").write_text(json.dumps(old), encoding="utf-8")
    with pytest.raises(ValueError):
        stack.service.read_run_manifest(str(run_dir))


def test_engine_gets_replay_web_with_the_web_order_and_a_ready_file(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env)
    run_ui_ok(stack, stack.order(make_dataset(tmp_path), cpu_core_limit=None))
    call = [c for c in read_calls(fake_env.calls) if c["request"] is not None][0]
    argv = call["argv"]
    assert argv[:4] == ["--mode", "cli", "--data-root", argv[3]] and argv[4] == "replay-web"
    order = call["request"]["web_order"]
    assert set(order) == {"session", "ui_wait_ms", "ui_linger_ms"}
    assert order["ui_wait_ms"] == stack.config.web.ui_wait_ms == 60000
    assert order["session"]["source"]["kind"] == "file" and order["session"]["log_text"] is True
    assert order["session"]["direction"] == {"source_lang": "vi", "target_lang": "en"}
    assert os.path.isabs(argument_after(argv, "--ready-file"))


def test_the_web_order_session_is_exactly_the_file_session_request_of_bench_run(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env)
    dataset = make_dataset(tmp_path)
    stack.router.run_cli(stack.order(dataset, label="plain"))
    run_ui_ok(stack, stack.order(dataset, label="webby"))
    calls = [c for c in read_calls(fake_env.calls) if c["request"] is not None]
    plain, web = calls[0]["request"], calls[1]["request"]["web_order"]["session"]
    plain["source"]["file_path"] = web["source"]["file_path"] = "<wav>"
    assert plain == web


def test_process_logs_are_copied_next_to_the_session_log(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env)
    manifest = run_ui_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    run_dir = tmp_path / "out" / manifest["run_id"]
    copies = sorted(p.name for p in run_dir.glob("engine-*.jsonl"))
    assert len(copies) == 1 and (run_dir / "log_events.jsonl").is_file()
    rows = [json.loads(line) for line in (run_dir / copies[0]).read_text(encoding="utf-8").splitlines()]
    assert [r["event"] for r in rows] == ["clock_offset_estimated"] and rows[0]["session_id"] is None


# ---------------------------------------------------------------- giao diện chỉ phụ đề
def test_the_page_is_opened_with_view_subtitles_only_and_nothing_else_is_done(tmp_path, fake_env):
    stack, browsers = web_stack(tmp_path, fake_env)
    run_ui_ok(stack, stack.order(make_dataset(tmp_path)))
    opened = [e for e in browsers.events if e[0] == "open_page"]
    assert len(opened) == 1
    assert opened[0][1] == f"http://127.0.0.1:54321/#api=http://127.0.0.1:54321&token={SECRET}&view=subtitles_only"
    assert kinds(browsers) == ["launch", "open_page", "close"]            # không pin khi không giới hạn nhân


def test_each_repeat_gets_a_fresh_browser(tmp_path, fake_env):
    stack, browsers = web_stack(tmp_path, fake_env)
    manifests = run_ui_ok(stack, stack.order(make_dataset(tmp_path), repeat_count=2))
    assert len(manifests) == 2 and browsers.created == 2
    assert kinds(browsers) == ["launch", "open_page", "close"] * 2


# ---------------------------------------------------------------- tệp sẵn sàng và token
def test_the_ready_file_is_deleted_right_after_it_is_read_while_the_engine_still_runs(tmp_path, fake_env):
    stack, browsers = web_stack(tmp_path, fake_env)
    run_ui_ok(stack, stack.order(make_dataset(tmp_path)))
    lingering = [c for c in read_calls(fake_env.calls) if c["argv"] == ["linger-done"]]
    assert lingering and lingering[0]["ready_file_present_after_linger"] is False
    assert [e for e in browsers.events if e[0] == "open_page"][0][2] is False        # đã xóa trước khi mở trang


def test_the_ready_file_lives_outside_the_run_directory_and_its_directory_is_removed(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env)
    run_ui_ok(stack, stack.order(make_dataset(tmp_path)))
    ready = Path(argument_after([c for c in read_calls(fake_env.calls) if c["request"] is not None][0]["argv"], "--ready-file"))
    for inside in (tmp_path / "out", tmp_path / "engine_data"):
        assert inside not in ready.parents
    assert not ready.exists() and not ready.parent.exists()


@pytest.mark.parametrize("mode", ["ready_bad_json", "ready_bad_keys", "ready_bad_url"])
def test_a_wrong_ready_file_is_502_and_removed_and_the_engine_is_killed(tmp_path, fake_env, mode):
    fake_env.set("FAKE_WEB_MODE", mode)
    stack, browsers = web_stack(tmp_path, fake_env)
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["code"] == "ERR_ENGINE_FAILED" and body["details"] == "ui: ready_file_invalid"
    ready = Path(argument_after([c for c in read_calls(fake_env.calls) if c["request"] is not None][0]["argv"], "--ready-file"))
    assert not ready.exists()
    assert browsers.created == 1 and kinds(browsers) == ["close"]          # chưa mở trình duyệt
    assert engine_is_dead(fake_env)
    assert not (tmp_path / "out").exists() or not any((tmp_path / "out").iterdir())


def test_a_slow_ready_file_is_waited_for(tmp_path, fake_env):
    fake_env.set("FAKE_WEB_MODE", "ready_slow")
    stack, _ = web_stack(tmp_path, fake_env)
    assert run_ui_ok(stack, stack.order(make_dataset(tmp_path)))[0]["ui_client_id"] == FAKE_CLIENT


def test_no_ready_file_in_time_is_502_and_kills_the_engine(tmp_path, fake_env):
    fake_env.set("FAKE_WEB_MODE", "no_ready")
    stack, browsers = web_stack(tmp_path, fake_env, ready_timeout_s=0.6)
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["details"] == "ui: ready_timeout"
    assert engine_is_dead(fake_env)
    assert kinds(browsers) == ["close"]


def test_an_engine_that_exits_before_the_ready_file_is_502_without_waiting_for_the_timeout(tmp_path, fake_env):
    import time

    fake_env.set("FAKE_WEB_MODE", "exit_before_ready")
    stack, _ = web_stack(tmp_path, fake_env, ready_timeout_s=30)
    started = time.monotonic()
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["details"].startswith("ui: engine_exited")
    assert time.monotonic() - started < 20


def test_the_token_never_reaches_a_file_a_note_or_an_error_detail(tmp_path, fake_env):
    fake_env.set("FAKE_WEB_STDERR_TOKEN", "1")
    stack, _ = web_stack(tmp_path, fake_env)
    body = run_ui_ok(stack, stack.order(make_dataset(tmp_path)))
    assert SECRET not in json.dumps(body)
    for path in (tmp_path / "out").rglob("*"):
        if path.is_file():
            assert SECRET not in path.read_text(encoding="utf-8", errors="replace"), path
    assert not any(SECRET in note for note in stack.notifier.notes)


def test_a_failed_engine_stderr_is_shown_with_the_token_redacted(tmp_path, fake_env):
    fake_env.set("FAKE_WEB_STDERR_TOKEN", "1")
    fake_env.set("FAKE_WEB_MODE", "exit_503")
    stack, _ = web_stack(tmp_path, fake_env)
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    notes = "\n".join(stack.notifier.notes)
    assert label == 502 and SECRET not in json.dumps(body) and SECRET not in notes
    assert "token=<redacted>" in notes and "engine stderr" in notes


def test_no_ui_connected_is_502_with_a_ui_prefix(tmp_path, fake_env):
    fake_env.set("FAKE_WEB_MODE", "exit_503")
    stack, browsers = web_stack(tmp_path, fake_env)
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["details"] == "ui: ERR_NOT_READY"
    assert kinds(browsers)[-1] == "close"


# ---------------------------------------------------------------- trình duyệt
def test_the_browser_is_closed_only_after_the_engine_has_exited(tmp_path, fake_env):
    stack, browsers = web_stack(tmp_path, fake_env)
    run_ui_ok(stack, stack.order(make_dataset(tmp_path)))
    assert browsers.events[-1] == ("close", True, False)                   # engine đã ghi dấu thoát và không còn sống lúc đóng


def test_the_browser_is_closed_after_the_engine_is_killed_when_a_run_fails(tmp_path, fake_env):
    fake_env.set("FAKE_WEB_MODE", "exit_503")
    stack, browsers = web_stack(tmp_path, fake_env)
    run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert browsers.events[-1] == ("close", False, False)                  # engine bị giết (không ghi dấu) rồi mới đóng


def test_a_browser_that_cannot_launch_is_502_with_a_browser_prefix(tmp_path, fake_env):
    stack, browsers = web_stack(tmp_path, fake_env, fail_launch=True)
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["details"] == "browser: FakeLaunchError"
    assert browsers.events[-1] == ("close", False, False)
    assert engine_is_dead(fake_env)
    assert not (tmp_path / "out").exists() or not any((tmp_path / "out").iterdir())


def test_a_browser_that_cannot_open_the_page_is_502_with_a_browser_prefix(tmp_path, fake_env):
    stack, browsers = web_stack(tmp_path, fake_env, fail_open=True)
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["details"] == "browser: FakeOpenError"
    assert browsers.events[-1] == ("close", False, False)


# ---------------------------------------------------------------- Q7: đúng một client_id
@pytest.mark.parametrize("mode,count", [("clients_none", 0), ("clients_two", 2)])
def test_zero_or_two_ui_clients_make_the_run_fail(tmp_path, fake_env, mode, count):
    fake_env.set("FAKE_WEB_MODE", mode)
    stack, _ = web_stack(tmp_path, fake_env)
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["details"] == f"ui: {count} client_id"
    assert not (tmp_path / "out").exists() or not any((tmp_path / "out").iterdir())     # thư mục lần chạy hỏng bị xóa


# ---------------------------------------------------------------- Q5, Q6: ghim nhân
def test_with_a_core_limit_the_whole_browser_tree_is_pinned_to_the_engine_cores_and_repinned_each_sample(tmp_path, fake_env):
    fake_env.set("FAKE_ENGINE_SPEED", "1")                                  # phiên chạy ~1 s để có vài lần lấy mẫu
    stack, browsers = web_stack(tmp_path, fake_env, pinned=3)
    manifest = run_ui_ok(stack, stack.order(make_dataset(tmp_path), cpu_core_limit=1))[0]
    assert manifest["ui_browser"] == "msedge 0.0.0-fake headless pinned=3"
    assert ("pin", (0,)) in browsers.events
    assert [e for e in browsers.events if e[0] == "pin"][0] == ("pin", (0,)) and kinds(browsers).index("pin") < kinds(browsers).index("open_page")
    assert sum(1 for e in browsers.events if e[0] == "repin") >= 2        # mỗi lần lấy mẫu
    assert all(e[1] == (0,) for e in browsers.events if e[0] in ("pin", "repin"))


def test_a_browser_that_cannot_be_pinned_is_recorded_as_unpinned_and_does_not_fail_the_run(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env, pinned=0)
    manifest = run_ui_ok(stack, stack.order(make_dataset(tmp_path), cpu_core_limit=1))[0]
    assert manifest["ui_browser"] == "msedge 0.0.0-fake headless unpinned"
    assert any("giả lập một phần" in note for note in stack.notifier.notes)


def test_without_a_core_limit_the_browser_label_has_no_pin_suffix(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env, pinned=5)
    manifest = run_ui_ok(stack, stack.order(make_dataset(tmp_path)))[0]
    assert "pinned" not in manifest["ui_browser"] and "unpinned" not in manifest["ui_browser"]


def test_a_headed_browser_is_recorded_as_headed(tmp_path, fake_env):
    stack, _ = web_stack(tmp_path, fake_env, headless=False)
    assert run_ui_ok(stack, stack.order(make_dataset(tmp_path)))[0]["ui_browser"].endswith(" headed")


# ---------------------------------------------------------------- hết hạn
def test_the_total_timeout_adds_ui_wait_ms(tmp_path, fake_env):
    fake_env.set("FAKE_WEB_MODE", "hang")
    stack, _ = web_stack(tmp_path, fake_env, ui_wait_ms=3000)
    stack = make_stack(tmp_path, browsers=stack.service._browsers, timeout_factor=0.0, timeout_margin_s=0.5,
                       web=dataclasses.replace(stack.config.web))
    label, body = run_ui(stack, stack.order(make_dataset(tmp_path)))
    assert label == 502 and body["details"] == "timeout 3 s"               # 0 × độ dài + 0,5 + 3 000 ms
    assert engine_is_dead(fake_env)


# ---------------------------------------------------------------- không có trình duyệt thì không có run-ui
def test_run_ui_without_a_browser_factory_is_a_programming_error(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    label, body = stack.router.run_ui_cli(stack.order(make_dataset(tmp_path)))
    assert label == 500 and body["code"] == "ERR_INTERNAL"
