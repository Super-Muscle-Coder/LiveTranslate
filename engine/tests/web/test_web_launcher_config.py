"""E-007b F2: khóa cấu hình uvicorn do launcher dựng — nén từng bản tin WebSocket phải tắt (bản tin phụ đề nhỏ, nén chỉ tốn CPU)."""
from __future__ import annotations

import base64
import socket
import sys
from types import SimpleNamespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "publish_subtitles"))

from cross_cutting.web_server import launcher  # noqa: E402
from cross_cutting.web_server.launcher import LocalServer, bind_loopback_socket  # noqa: E402
from web_support import TOKEN, make_config, running_server  # noqa: E402
from ws_support import real_publish_router, routers_with_publish, subtitles_target  # noqa: E402


def test_local_server_builds_uvicorn_with_deflate_off_wsproto_and_the_configured_frame_limit(monkeypatch):
    seen = {}
    real_config = launcher.uvicorn.Config

    def spy(*args, **kwargs):
        seen.update(kwargs)
        return real_config(*args, **kwargs)

    monkeypatch.setattr(launcher.uvicorn, "Config", spy)
    sock = bind_loopback_socket(0)
    try:
        LocalServer(SimpleNamespace(state=SimpleNamespace()), sock, make_config(ws_max_message_bytes=4096))
    finally:
        sock.close()
    assert seen["ws_per_message_deflate"] is False
    assert seen["ws"] == "wsproto" and seen["ws_max_size"] == 4096 and seen["http"] == "h11"


def test_a_real_handshake_that_offers_permessage_deflate_is_not_given_the_extension():
    router, _ = real_publish_router()
    with running_server(routers_with_publish(router), make_config(), token=TOKEN) as (server, _):
        sock = socket.create_connection(("127.0.0.1", server.port), timeout=5)
        try:
            key = base64.b64encode(b"0123456789abcdef").decode()
            target = subtitles_target()
            sock.sendall((
                f"GET {target} HTTP/1.1\r\nHost: 127.0.0.1:{server.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Extensions: permessage-deflate\r\n\r\n"
            ).encode("ascii"))
            response = b""
            while b"\r\n\r\n" not in response:
                chunk = sock.recv(4096)
                assert chunk, response
                response += chunk
        finally:
            sock.close()
    head = response.split(b"\r\n\r\n")[0].decode("latin-1").lower()
    assert head.startswith("http/1.1 101"), head
    assert "permessage-deflate" not in head and "sec-websocket-extensions" not in head
