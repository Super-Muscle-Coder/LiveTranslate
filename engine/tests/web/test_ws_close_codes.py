"""E-009b A3: bốn mã đóng của WS /ws/subtitles lấy từ shared_values (không ghi tay).

Đổi bốn giá trị sang số khác rồi chạy từng tình huống: mã nhận được phải là mã đã cấu hình, nên hằng số ghi tay trong mã sẽ đỏ.
"""
from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "publish_subtitles"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from contract_types import shared_values  # noqa: E402
  # noqa: E402
from test_ws_subtitles import ack, connect, serve  # noqa: E402
from web_support import _shared_values, make_config  # noqa: E402
from ws_support import wait_until  # noqa: E402

from cross_cutting.web_server.config import WsCloseCodes  # noqa: E402

CUSTOM = WsCloseCodes(replaced=3001, engine_stopping=3002, message_too_big=3003, try_later=3004)


def test_close_codes_in_shared_values_toml_equal_the_contract():
    assert _shared_values()["subtitle_stream_close_codes"] == shared_values()["subtitle_stream_close_codes"]["value"]
    assert _shared_values()["subtitle_stream_close_codes"] == {
        "replaced": 1000, "engine_stopping": 1001, "message_too_big": 1009, "try_later": 1013,
    }
    assert make_config().ws_close_codes == WsCloseCodes(1000, 1001, 1009, 1013)


def test_replaced_connection_closes_with_the_configured_replaced_code():
    server_ctx, spy, router, _ = serve(ws_close_codes=CUSTOM)
    with server_ctx as (server, _):
        old = connect(server, "same-id")
        connect(server, "same-id")
        closed = old.wait_closed(5)
        assert closed[0] == "close" and closed[1] == 3001 and closed[2] == "replaced"


def test_oversized_frame_returns_the_configured_message_too_big_code():
    """Tầng giao thức (uvicorn) đã cắt ở 1009 trước; đường dự phòng của _receive_loop phải dùng mã cấu hình."""
    import asyncio

    from cross_cutting.web_server.routes import WS_ROUTES
    from cross_cutting.web_server.subtitles_ws import _Connection, _receive_loop

    class Socket:
        async def receive(self):
            return {"type": "websocket.receive", "text": "x" * 100}

    async def run():
        connection = _Connection("web-1", Socket())
        router = type("R", (), {WS_ROUTES[0].ack_method_name: lambda self, payload: None})()
        return await _receive_loop(Socket(), connection, router, WS_ROUTES[0], 10, CUSTOM)

    assert asyncio.run(run())[0] == 3003


def test_shutdown_closes_with_the_configured_engine_stopping_code():
    from web_support import running_server
    from ws_support import real_publish_router, routers_with_publish

    router, _ = real_publish_router()
    ctx = running_server(routers_with_publish(router), make_config(ws_close_codes=CUSTOM))
    server, _ = ctx.__enter__()
    client = connect(server, "web-1")
    threading.Thread(target=lambda: ctx.__exit__(None, None, None)).start()
    try:
        closed = client.wait_closed(5)
        assert closed[0] == "close" and closed[1] == 3002, closed
    finally:
        client.abort()


def test_slow_send_returns_the_configured_try_later_code():
    """_send_loop với ổ cắm treo: hết hạn gửi thì trả mã try_later đã cấu hình (kết nối thật bị kẹt không đọc được khung đóng)."""
    import asyncio

    from cross_cutting.web_server.subtitles_ws import _send_loop

    class Hung:
        async def send_text(self, _text):
            await asyncio.sleep(60)

    class OneMessage:
        def __init__(self):
            self.sent = False

        async def next(self):
            if self.sent:
                await asyncio.sleep(60)
            self.sent = True
            return {"seq": 1}

    result = asyncio.run(_send_loop(Hung(), OneMessage(), 0.05, CUSTOM))
    assert result[0] == 3004


def test_full_registry_refuses_before_accept_without_a_close_code():
    server_ctx, spy, router, _ = serve(ws_max_clients=1, ws_close_codes=CUSTOM)
    with server_ctx as (server, _):
        first = connect(server, "web-1")
        from test_ws_subtitles import refused

        second = refused(server, __import__("ws_support").subtitles_target("web-2"))
        assert second.rejected == 403
        first.abort()
