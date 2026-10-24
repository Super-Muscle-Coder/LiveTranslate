"""Khởi động máy chủ cục bộ (W10-W15): ổ cắm tự tạo trên 127.0.0.1, uvicorn, mở trình duyệt, tắt êm."""
from __future__ import annotations

import signal
import socket
import sys
import threading
import time
import webbrowser
from typing import Callable
from urllib.parse import quote

import uvicorn

from .config import WebConfig
from .subtitles_ws import WsRegistry

LOOPBACK = "127.0.0.1"
LISTEN_BACKLOG = 128
STARTED_POLL_S = 0.02
PUBLISH_LINE_PREFIX = "listening: "
EXIT_OK = 0
EXIT_BIND_FAILED = 1
WS_CLOSE_WAIT_S = 3.0  # chờ các kết nối WebSocket dọn xong sau khi đã yêu cầu đóng (tắt êm)


def bind_loopback_socket(port: int) -> socket.socket:
    """Ổ cắm TCP chỉ trên 127.0.0.1. Không SO_REUSEADDR (trên Windows nó cho tiến trình khác bind cùng cổng).

    port = 0: hệ điều hành chọn cổng trống ngay lúc bind, không có khoảng hở "chọn cổng rồi mới bind".
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
        if exclusive is not None:
            sock.setsockopt(socket.SOL_SOCKET, exclusive, 1)
        sock.bind((LOOPBACK, port))
    except OSError:
        sock.close()
        raise
    return sock


def page_url(port: int, token: str) -> str:
    """Địa chỉ trao cho trang: tham số ở đoạn `#` (fragment), trình duyệt không bao giờ gửi đi nên không lọt vào nhật ký/Referer (W12)."""
    api = quote(f"http://{LOOPBACK}:{port}", safe="")
    return f"http://{LOOPBACK}:{port}/#api={api}&token={token}"


class _GracefulServer(uvicorn.Server):
    """Đóng mọi kết nối WebSocket (mã 1001) và chờ chúng dọn xong TRƯỚC khi uvicorn đóng ổ cắm và các kết nối còn lại (X11)."""

    def __init__(self, config: uvicorn.Config, registry: WsRegistry | None):
        super().__init__(config)
        self._registry = registry

    async def shutdown(self, sockets=None) -> None:
        if self._registry is not None:
            await self._registry.close_all(WS_CLOSE_WAIT_S)
        await super().shutdown(sockets=sockets)


class LocalServer:
    """Một máy chủ uvicorn trên ổ cắm đã bind. serve_forever chặn tới khi request_exit hoặc tín hiệu."""

    def __init__(self, app, sock: socket.socket, web_config: WebConfig | None = None):
        self._sock = sock
        self.port = sock.getsockname()[1]
        options = {} if web_config is None else {"ws_max_size": web_config.ws_max_message_bytes}
        config = uvicorn.Config(
            app, log_level="warning", access_log=False, lifespan="off", http="h11", loop="asyncio", ws="wsproto",
            ws_per_message_deflate=False, server_header=False, date_header=False, **options,
        )
        self._server = _GracefulServer(config, getattr(app.state, "ws_registry", None))

    @property
    def started(self) -> bool:
        return self._server.started

    def serve_forever(self) -> None:
        try:
            self._server.run(sockets=[self._sock])
        finally:
            self._sock.close()

    def request_exit(self) -> None:
        self._server.should_exit = True

    def wait_started(self, timeout_s: float) -> bool:
        deadline = time.monotonic() + timeout_s
        while not self._server.started:
            if time.monotonic() >= deadline:
                return False
            time.sleep(STARTED_POLL_S)
        return True


def _ignore_signal(_signum, _frame) -> None:
    """uvicorn tắt êm rồi phát lại tín hiệu đã bắt; trình xử lý này nuốt nó để Main còn dọn dẹp (W14)."""


def _install_signal_guards() -> None:
    if threading.current_thread() is not threading.main_thread():
        return
    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        number = getattr(signal, name, None)
        if number is not None:
            signal.signal(number, _ignore_signal)


def stop_active_session(live_router) -> None:
    """Tắt êm (W14): còn phiên đang chạy thì dừng bằng chính điểm giao tiếp của Router phiên. Lỗi chỉ báo tên lớp, không chặn thoát."""
    try:
        label, state = live_router.get_session_state()
        if label == 200 and state["active"] and state["current"] is not None:
            live_router.stop_session({"session_id": state["current"]["session_id"]})
    except Exception as exc:
        sys.stderr.write(f"cannot stop the active session on shutdown ({type(exc).__name__})\n")


def run_web(
    app_factory: Callable[[int], object],
    config: WebConfig,
    token: str,
    *,
    open_browser: bool,
    on_shutdown: Callable[[], None] = lambda: None,
    browser_opener: Callable[[str], object] = webbrowser.open,
) -> int:
    """Chạy máy chủ tới khi tắt. app_factory(port) dựng ứng dụng ASGI sau khi biết cổng thật. Trả mã thoát tiến trình."""
    try:
        sock = bind_loopback_socket(config.server_port)
    except OSError as exc:
        sys.stderr.write(f"cannot bind {LOOPBACK}:{config.server_port}: {type(exc).__name__}\n")
        return EXIT_BIND_FAILED
    server = LocalServer(app_factory(sock.getsockname()[1]), sock, config)
    url = page_url(server.port, token)

    def announce() -> None:
        if not server.wait_started(config.browser_open_timeout_s):
            sys.stderr.write("web server did not start in time\n")
            return
        sys.stderr.write(f"{PUBLISH_LINE_PREFIX}{url}\n")
        sys.stderr.flush()
        if not open_browser:
            return
        try:
            browser_opener(url)
        except Exception as exc:
            sys.stderr.write(f"cannot open the browser ({type(exc).__name__}); open the address above manually\n")

    threading.Thread(target=announce, name="web-announce", daemon=True).start()
    _install_signal_guards()
    try:
        server.serve_forever()
    finally:
        on_shutdown()
    return EXIT_OK
