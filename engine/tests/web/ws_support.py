"""Máy khách WebSocket tối thiểu cho test (E-007b): wsproto phía KHÁCH trên ổ cắm thô. Không thêm gói `websockets` vào venv.

wsproto đã là thư viện chạy của engine (uvicorn ws="wsproto"), nên không thêm phụ thuộc nào cho test. Cố ý dùng ổ cắm thô để đặt được
Host/Origin/Sec-Fetch-Site tùy ý và để thấy đúng phản hồi bắt tay bị từ chối.
"""
from __future__ import annotations

import json
import socket
import sys
import threading
import time
from collections import deque
from pathlib import Path

from wsproto import ConnectionType, WSConnection
from wsproto.events import (
    AcceptConnection,
    BytesMessage,
    CloseConnection,
    Ping,
    Pong,
    RejectConnection,
    RejectData,
    Request,
    TextMessage,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "publish_subtitles"))
from ps_support import FakeClock, FakeEventLog, make_config  # noqa: E402

from web_support import TOKEN, fake_routers  # noqa: E402

from workflows.publish_subtitles.routers import PublishSubtitlesRouter  # noqa: E402

READ_CHUNK = 65536
IDLE = object()


def subtitles_target(client_id="web-1", last_seq="0", token=TOKEN, *, extra="") -> str:
    parts = []
    if client_id is not None:
        parts.append(f"client_id={client_id}")
    if last_seq is not None:
        parts.append(f"last_seq={last_seq}")
    if token is not None:
        parts.append(f"token={token}")
    return "/ws/subtitles?" + "&".join(parts) + extra


class WsClient:
    """Một kết nối. `accepted` / `rejected` (mã HTTP) sau bắt tay; `recv` trả ("text", str) | ("bytes", b) | ("close", code, reason) | ("eof",)."""

    def __init__(self, port: int, target: str, *, host: str | None = None, origin: str | None = None, headers=(), timeout: float = 5.0, rcvbuf: int | None = None):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if rcvbuf is not None:  # bộ đệm nhận nhỏ: người nhận không đọc làm đầy đường ống rất nhanh
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, rcvbuf)
        self.sock.settimeout(timeout)
        self.sock.connect(("127.0.0.1", port))
        self.timeout = timeout
        self.conn = WSConnection(ConnectionType.CLIENT)
        self.accepted = False
        self.rejected: int | None = None
        self.reject_body = b""
        self.close_info: tuple | None = None
        self._queue: deque = deque()
        self._partial: list = []
        self._eof = False
        extra = [(b"origin", origin.encode())] if origin is not None else []
        extra += [(name.encode(), value.encode()) for name, value in headers]
        self._send(self.conn.send(Request(host=host or f"127.0.0.1:{port}", target=target, extra_headers=extra)))
        self._handshake()

    # ---- ổ cắm ----

    def _send(self, data: bytes) -> None:
        self.sock.sendall(data)

    def _read(self, timeout: float) -> bool:
        """Đọc thêm dữ liệu; False nếu hết hạn chờ."""
        self.sock.settimeout(max(timeout, 0.001))
        try:
            data = self.sock.recv(READ_CHUNK)
        except socket.timeout:
            return False
        except OSError:
            data = b""
        if not data:
            self._eof = True
            self.conn.receive_data(None)
        else:
            self.conn.receive_data(data)
        self._consume()
        return True

    def _consume(self) -> None:
        for event in self.conn.events():
            if isinstance(event, AcceptConnection):
                self.accepted = True
            elif isinstance(event, RejectConnection):
                self.rejected = event.status_code
            elif isinstance(event, RejectData):
                self.reject_body += event.data
            elif isinstance(event, (TextMessage, BytesMessage)):
                # wsproto trả từng đoạn theo nhịp đọc ổ cắm: ghép tới khi message_finished
                self._partial.append(event.data)
                if event.message_finished:
                    text = isinstance(event, TextMessage)
                    joined = "".join(self._partial) if text else b"".join(bytes(p) for p in self._partial)
                    self._partial = []
                    self._queue.append(("text" if text else "bytes", joined))
            elif isinstance(event, CloseConnection):
                self.close_info = (event.code, event.reason)
                self._queue.append(("close", event.code, event.reason))
                try:
                    self._send(self.conn.send(event.response()))
                except Exception:
                    pass
            elif isinstance(event, Ping):
                try:
                    self._send(self.conn.send(event.response()))
                except Exception:
                    pass
            elif isinstance(event, Pong):
                pass

    def _handshake(self) -> None:
        deadline = time.monotonic() + self.timeout
        while not self.accepted and self.rejected is None and not self._eof:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("handshake did not finish")
            self._read(remaining)
        if self.rejected is not None:
            end = time.monotonic() + 0.5  # đọc nốt thân phản hồi từ chối cho tới khi bên kia đóng
            while not self._eof and time.monotonic() < end:
                self._read(0.1)

    # ---- dùng trong test ----

    @property
    def reject_json(self) -> dict | None:
        return json.loads(self.reject_body.decode("utf-8")) if self.reject_body else None

    def recv(self, timeout: float = 5.0):
        """Bản tin ứng dụng kế tiếp, hoặc IDLE nếu không có gì trong `timeout`."""
        deadline = time.monotonic() + timeout
        while not self._queue:
            if self._eof:
                return ("eof",)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return IDLE
            self._read(remaining)
        return self._queue.popleft()

    def recv_json(self, timeout: float = 5.0) -> dict:
        kind = self.recv(timeout)
        assert kind is not IDLE and kind[0] == "text", kind
        return json.loads(kind[1])

    def recv_all_json(self, count: int, timeout: float = 10.0) -> list:
        deadline = time.monotonic() + timeout
        out = []
        while len(out) < count:
            out.append(self.recv_json(max(deadline - time.monotonic(), 0.01)))
        return out

    def drain_json(self, quiet_s: float = 0.4) -> list:
        out = []
        while True:
            event = self.recv(quiet_s)
            if event is IDLE or event[0] in ("eof", "close"):
                return out
            out.append(json.loads(event[1]))

    def send_text(self, text: str) -> None:
        self._send(self.conn.send(TextMessage(data=text)))

    def send_json(self, payload) -> None:
        self.send_text(json.dumps(payload))

    def send_bytes(self, data: bytes) -> None:
        self._send(self.conn.send(BytesMessage(data=data)))

    def wait_closed(self, timeout: float = 5.0):
        """Chờ tới khi nhận khung đóng hoặc EOF; trả ("close", code, reason) hoặc ("eof",)."""
        deadline = time.monotonic() + timeout
        while True:
            event = self.recv(max(deadline - time.monotonic(), 0.01))
            if event is IDLE:
                return IDLE
            if event[0] in ("close", "eof"):
                return event

    def close(self) -> None:
        """Đóng lịch sự (khung đóng 1000) rồi đóng ổ cắm."""
        try:
            if self.accepted and self.close_info is None:
                self._send(self.conn.send(CloseConnection(code=1000)))
        except Exception:
            pass
        self.abort()

    def abort(self) -> None:
        """Đứt đột ngột: đóng ổ cắm không bắt tay đóng."""
        try:
            self.sock.close()
        except OSError:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


def real_publish_router(log=None, **overrides) -> tuple[PublishSubtitlesRouter, FakeEventLog]:
    log = log or FakeEventLog()
    return PublishSubtitlesRouter(make_config(**overrides), log, clock=FakeClock()), log


def routers_with_publish(publish_router) -> dict:
    routers = fake_routers()
    routers["publish_subtitles"] = publish_router
    return routers


def thread_names() -> set:
    return {t.name for t in threading.enumerate()}


def wait_until(predicate, timeout: float = 5.0, interval: float = 0.02) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()
