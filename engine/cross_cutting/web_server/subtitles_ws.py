"""WebSocket phụ đề (E-007b): `WS /ws/subtitles` đẩy stream_message tới giao diện, `WS-MSG render_ack` nhận xác nhận đã vẽ.

Cổng kiểm (Host/Origin/Sec-Fetch-Site/token) chạy ở GuardMiddleware TRƯỚC khi vào đây, nên mọi kết nối tới được hàm này đã qua cổng.
Chỉ gọi phương thức Router đã công bố: subscribe/unsubscribe (API nội bộ của Router cho lớp này) và acknowledge_render.
"""
from __future__ import annotations

import asyncio
import json
import queue
import re
import sys
import threading
from urllib.parse import parse_qsl

from starlette.concurrency import run_in_threadpool
from starlette.responses import Response
from starlette.websockets import WebSocket

from .config import WebConfig, WsCloseCodes
from .routes import WsRoute

ERR_VALIDATION = "ERR_VALIDATION"
JSON_MEDIA_TYPE = "application/json; charset=utf-8"
DENIAL_STATUS = 400
DENIAL_EXTENSION = "websocket.http.response"
REASON_REPLACED = "replaced"
REASON_SLOW = "send timeout"
REASON_SHUTDOWN = "server shutdown"
REASON_TOO_BIG = "message too big"
QUERY_KEYS = frozenset({"client_id", "last_seq", "token"})
QUERY_MAX_FIELDS = 8
LAST_SEQ_RE = re.compile(r"[0-9]{1,18}")
PUMP_JOIN_EXTRA_S = 1.0
_STOP = object()


def _warn(message: str) -> None:
    sys.stderr.write(f"web_server: {message}\n")
    sys.stderr.flush()


def parse_subscribe_query(query_string: bytes) -> tuple[str, int] | None:
    """Đúng ba khóa client_id, last_seq, token, mỗi khóa một lần; last_seq là chữ số thập phân không dấu. Sai -> None.
    client_id được Router.subscribe kiểm mẫu; token đã được cổng kiểm."""
    try:
        pairs = parse_qsl(
            query_string.decode("latin-1"), keep_blank_values=True, strict_parsing=bool(query_string), max_num_fields=QUERY_MAX_FIELDS,
        )
    except ValueError:
        return None
    values = dict(pairs)
    if len(pairs) != len(QUERY_KEYS) or set(values) != QUERY_KEYS or not LAST_SEQ_RE.fullmatch(values["last_seq"]):
        return None
    return values["client_id"], int(values["last_seq"])


class _Pump(threading.Thread):
    """Lấy từng bản tin từ Subscriber bằng một luồng riêng và trao cho vòng sự kiện MỘT bản mỗi lần được hỏi.

    Trao từng bản (không đệm thêm) giữ nguyên ngữ nghĩa hàng đợi giới hạn của Subscriber: người nhận chậm làm hàng đợi của chính nó
    đầy (chữ tạm cũ bị bỏ) chứ không làm phình bộ nhớ hay chậm người phát."""

    def __init__(self, subscriber, poll_s: float, loop: asyncio.AbstractEventLoop):
        super().__init__(name=f"ws-pump-{subscriber.client_id}", daemon=True)
        self._subscriber = subscriber
        self._poll_s = poll_s
        self._loop = loop
        self._requests: queue.SimpleQueue = queue.SimpleQueue()
        self._stopped = False

    async def next(self):
        """Bản tin kế tiếp, hoặc None khi người nhận đã đóng (bị thay bằng cùng client_id)."""
        future = self._loop.create_future()
        self._requests.put(future)
        return await future

    def stop(self) -> None:
        self._stopped = True
        self._requests.put(_STOP)

    def run(self) -> None:
        while True:
            future = self._requests.get()
            if future is _STOP:
                return
            message = None
            while not self._stopped and not self._subscriber.closed:
                message = self._subscriber.get(self._poll_s)
                if message is not None:
                    break
            try:
                self._loop.call_soon_threadsafe(self._resolve, future, message)
            except RuntimeError:  # vòng sự kiện đã đóng
                return

    @staticmethod
    def _resolve(future: asyncio.Future, message) -> None:
        if not future.done():
            future.set_result(message)


class _Connection:
    def __init__(self, client_id: str, websocket: WebSocket):
        self.client_id = client_id
        self.websocket = websocket
        self.close_request: tuple[int, str] | None = None
        self.stop_event = asyncio.Event()

    def request_close(self, code: int, reason: str) -> None:
        if self.close_request is None:
            self.close_request = (code, reason)
        self.stop_event.set()


class WsRegistry:
    """Các kết nối đang mở (chỉ dùng trong vòng sự kiện). Giới hạn số giao diện; đóng hết khi tắt máy chủ."""

    def __init__(self, max_clients: int, close_codes: WsCloseCodes):
        self._max = max_clients
        self._codes = close_codes
        self._active: dict[str, _Connection] = {}

    def __len__(self) -> int:
        return len(self._active)

    def admits(self, client_id: str) -> bool:
        return client_id in self._active or len(self._active) < self._max

    def add(self, connection: _Connection) -> None:
        self._active[connection.client_id] = connection

    def remove(self, connection: _Connection) -> None:
        if self._active.get(connection.client_id) is connection:
            del self._active[connection.client_id]

    async def close_all(self, timeout_s: float) -> None:
        """Tắt êm: yêu cầu mọi kết nối đóng với mã 1001 và chờ tới khi chúng dọn xong (hoặc hết hạn)."""
        for connection in list(self._active.values()):
            connection.request_close(self._codes.engine_stopping, REASON_SHUTDOWN)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout_s
        while self._active and loop.time() < deadline:
            await asyncio.sleep(0.01)


async def _deny_validation(websocket: WebSocket, try_later: int) -> None:
    """Hợp đồng nhãn 400 ERR_VALIDATION của subtitle_stream: trả bắt tay HTTP 400 (phần mở rộng websocket.http.response) trước khi chấp nhận."""
    body = json.dumps(
        {"code": ERR_VALIDATION, "message": "invalid subscribe_request", "details": None}, separators=(",", ":")
    ).encode("utf-8")
    if DENIAL_EXTENSION in websocket.scope.get("extensions", {}):
        await websocket.send_denial_response(Response(content=body, status_code=DENIAL_STATUS, media_type=JSON_MEDIA_TYPE))
    else:
        await websocket.close(code=try_later)


def _encode(message: dict) -> str:
    return json.dumps(message, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


async def _send_loop(websocket: WebSocket, pump: _Pump, send_timeout_s: float, codes: WsCloseCodes) -> tuple[int, str] | None:
    while True:
        message = await pump.next()
        if message is None:
            return codes.replaced, REASON_REPLACED
        try:
            await asyncio.wait_for(websocket.send_text(_encode(message)), send_timeout_s)
        except asyncio.TimeoutError:
            return codes.try_later, REASON_SLOW


def _parse_ack(text: str, client_id: str) -> dict | None:
    try:
        payload = json.loads(text)
    except (ValueError, RecursionError):
        return None
    if not isinstance(payload, dict) or payload.get("client_id") != client_id:
        return None
    return payload


async def _receive_loop(
    websocket: WebSocket, connection: _Connection, router, route: WsRoute, max_bytes: int, codes: WsCloseCodes,
) -> tuple[int, str] | None:
    """Nhận render_ack. Bản tin sai bị bỏ và ghi một dòng stderr không kèm nội dung; kết nối không đóng vì bản tin sai."""
    ack = getattr(router, route.ack_method_name)
    while True:
        event = await websocket.receive()
        if event["type"] == "websocket.disconnect":
            return None
        text, data = event.get("text"), event.get("bytes")
        if (len(text.encode("utf-8")) if text is not None else len(data or b"")) > max_bytes:
            return codes.message_too_big, REASON_TOO_BIG
        payload = _parse_ack(text, connection.client_id) if text is not None else None
        if payload is not None:
            try:
                await run_in_threadpool(ack, payload)
                continue
            except ValueError:
                pass
            except Exception as exc:
                _warn(f"{route.ack_address} failed ({type(exc).__name__})")
                continue
        _warn(f"ignored malformed {route.ack_address.rpartition(' ')[2]}")


async def _serve(websocket: WebSocket, connection: _Connection, pump: _Pump, router, route: WsRoute, config: WebConfig) -> None:
    tasks = {
        asyncio.ensure_future(_send_loop(websocket, pump, config.ws_send_timeout_s, config.ws_close_codes)),
        asyncio.ensure_future(
            _receive_loop(websocket, connection, router, route, config.ws_max_message_bytes, config.ws_close_codes)
        ),
        asyncio.ensure_future(connection.stop_event.wait()),
    }
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    closing = connection.close_request
    for task in done:
        if closing is None and not task.cancelled() and task.exception() is None and isinstance(task.result(), tuple):
            closing = task.result()
    if closing is not None:
        try:
            # Khung đóng cũng phải chờ ổ cắm ghi được: người nhận treo không được giữ dọn dẹp lại, nên có hạn như mọi lần gửi.
            await asyncio.wait_for(websocket.close(code=closing[0], reason=closing[1]), config.ws_send_timeout_s)
        except Exception:
            pass  # bên kia đã đi, hoặc không nhận kịp: app thoát thì uvicorn đóng ổ cắm


def make_subtitles_endpoint(route: WsRoute, router, config: WebConfig, registry: WsRegistry):
    async def endpoint(websocket: WebSocket) -> None:
        parsed = parse_subscribe_query(websocket.scope.get("query_string", b""))
        if parsed is None:
            await _deny_validation(websocket, config.ws_close_codes.try_later)
            return
        client_id, last_seq = parsed
        if not registry.admits(client_id):
            await websocket.close(code=config.ws_close_codes.try_later)
            return
        try:
            subscriber = router.subscribe(client_id, last_seq)
        except ValueError:
            await _deny_validation(websocket, config.ws_close_codes.try_later)
            return
        connection = _Connection(client_id, websocket)
        pump = _Pump(subscriber, config.ws_poll_interval_s, asyncio.get_running_loop())
        registry.add(connection)
        pump.start()
        try:
            await websocket.accept()
            await _serve(websocket, connection, pump, router, route, config)
        except Exception as exc:
            if type(exc).__name__ not in ("WebSocketDisconnect", "ClientDisconnected", "CancelledError"):
                _warn(f"{route.address} ended ({type(exc).__name__})")
        finally:
            registry.remove(connection)
            router.unsubscribe(subscriber)
            pump.stop()
            pump.join(config.ws_poll_interval_s * 2 + PUMP_JOIN_EXTRA_S)

    return endpoint
