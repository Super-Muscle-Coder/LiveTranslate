"""Đo F4 (E-007b Việc 5): publish_item ghi nhật ký khi giữ khóa toàn cục. Không phải test (tên không bắt đầu bằng test_).

Chạy:  engine\\.venv\\Scripts\\python engine\\tests\\publish_subtitles\\measure_f4.py
Một phiên phát 2 000 bản tin (câu chốt, để không có chữ tạm nào bị bỏ) với 1, 3 và 8 người nhận, MỘT NỬA chậm, nhật ký thật ghi ra đĩa.
Hai chế độ: "trong tiến trình" (Subscriber trực tiếp; người nhận chậm ngủ 5 ms mỗi bản) và "WebSocket" (máy chủ uvicorn thật, người nhận wsproto,
người nhận chậm ngủ 5 ms mỗi khung). Đồng hồ đơn điệu (time.perf_counter_ns). Không đặt ngưỡng: chỉ báo số.
"""
from __future__ import annotations

import ctypes
import os
import platform
import statistics
import sys
import tempfile
import threading
import time
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "publish_subtitles"))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "web"))

import main as engine_main  # noqa: E402
from ps_support import item  # noqa: E402

from workflows.publish_subtitles.adapters import read_workflow_configs  # noqa: E402
from workflows.publish_subtitles.entities import PublishSubtitlesConfig  # noqa: E402
from workflows.publish_subtitles.routers import PublishSubtitlesRouter  # noqa: E402

MESSAGES = 2000
RECEIVER_COUNTS = (1, 3, 8)
SLOW_SLEEP_S = 0.005


def machine() -> str:
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total_phys", ctypes.c_ulonglong),
                    ("avail_phys", ctypes.c_ulonglong), ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong),
                    ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong), ("e", ctypes.c_ulonglong)]

    ram = "n/a"
    if sys.platform == "win32":
        status = Status()
        status.length = ctypes.sizeof(Status)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        ram = f"{status.total_phys / 2**30:.1f} GiB"
    return f"{platform.processor()} | {os.cpu_count()} logical cores | RAM {ram} | {platform.platform()} | Python {platform.python_version()}"


def make_router(log_dir: Path):
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(log_dir.parent))
    event_log = engine_main.build_event_log(config)
    return PublishSubtitlesRouter(PublishSubtitlesConfig.from_values(read_workflow_configs()), event_log), event_log


def summarize(label: str, samples_ns: list) -> str:
    ms = sorted(n / 1e6 for n in samples_ns)
    p50 = statistics.median(ms)
    p99 = ms[int(len(ms) * 0.99) - 1]
    return f"{label:<44} p50 {p50:7.3f} ms | p99 {p99:7.3f} ms | max {ms[-1]:8.3f} ms"


def publish_all(router) -> list:
    samples = []
    for index in range(1, MESSAGES + 1):
        payload = item("source_final", index, f"câu {index}")
        started = time.perf_counter_ns()
        router.publish_item(payload)
        samples.append(time.perf_counter_ns() - started)
    return samples


def in_process(receivers: int, slow_enabled: bool = True) -> list:
    with tempfile.TemporaryDirectory() as tmp:
        log_dir = Path(tmp) / "logs"
        log_dir.mkdir()
        router, event_log = make_router(log_dir)
        stop = threading.Event()
        threads = []
        for number in range(receivers):
            subscriber = router.subscribe(f"rx-{number}", 0)
            slow = slow_enabled and number % 2 == 1  # một nửa chậm (nếu chỉ có 1 người nhận thì người đó nhanh)

            def loop(sub=subscriber, slow=slow):
                while not stop.is_set():
                    if sub.get(0.05) is not None and slow:
                        time.sleep(SLOW_SLEEP_S)

            thread = threading.Thread(target=loop, daemon=True)
            thread.start()
            threads.append(thread)
        try:
            return publish_all(router)
        finally:
            stop.set()
            for thread in threads:
                thread.join(2)
            event_log.close()


def over_websocket(receivers: int, slow_enabled: bool = True) -> list:
    from cross_cutting.web_server.launcher import LocalServer, bind_loopback_socket
    from cross_cutting.web_server.app import create_app
    from web_support import TOKEN, fake_routers, make_config
    from ws_support import IDLE, WsClient, subtitles_target

    with tempfile.TemporaryDirectory() as tmp:
        log_dir = Path(tmp) / "logs"
        log_dir.mkdir()
        router, event_log = make_router(log_dir)
        routers = fake_routers()
        routers["publish_subtitles"] = router
        config = make_config()
        sock = bind_loopback_socket(0)
        server = LocalServer(create_app(routers, config, TOKEN, sock.getsockname()[1]), sock, config)
        server_thread = threading.Thread(target=server.serve_forever)
        server_thread.start()
        assert server.wait_started(10)
        clients, readers, stop = [], [], threading.Event()
        try:
            for number in range(receivers):
                client = WsClient(server.port, subtitles_target(f"rx-{number}", "0"))
                assert client.accepted
                clients.append(client)
                slow = slow_enabled and number % 2 == 1

                def read(c=client, slow=slow):
                    while not stop.is_set():
                        event = c.recv(0.05)
                        if event is IDLE:
                            continue
                        if event[0] == "eof":
                            return
                        if slow and event[0] == "text":
                            time.sleep(SLOW_SLEEP_S)

                thread = threading.Thread(target=read, daemon=True)
                thread.start()
                readers.append(thread)
            return publish_all(router)
        finally:
            stop.set()
            for client in clients:
                client.abort()
            server.request_exit()
            server_thread.join(15)
            event_log.close()


def main() -> None:
    print("machine:", machine())
    print(f"{MESSAGES} final items per run, real EventLog on disk, slow receivers sleep {SLOW_SLEEP_S * 1000:.0f} ms per message\n")
    for label, runner in (("in-process subscribers", in_process), ("WebSocket (uvicorn+wsproto)", over_websocket)):
        for receivers in RECEIVER_COUNTS:
            slow = receivers // 2
            print(summarize(f"{label}: {receivers} receivers ({slow} slow)", runner(receivers)))
    print("\ncontrols (no slow receiver, and no receiver at all):")
    print(summarize("in-process subscribers: 8 receivers (0 slow)", in_process(8, slow_enabled=False)))
    print(summarize("WebSocket (uvicorn+wsproto): 8 receivers (0 slow)", over_websocket(8, slow_enabled=False)))
    print(summarize("in-process subscribers: 0 receivers", in_process(0)))


if __name__ == "__main__":
    main()
