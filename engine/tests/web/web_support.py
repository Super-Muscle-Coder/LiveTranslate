"""Dụng cụ chung cho test máy chủ web: Router giả, cấu hình, máy khách, máy chủ thật trên cổng 0."""
from __future__ import annotations

import contextlib
import http.client
import json
import threading
import time
from pathlib import Path

from fastapi.testclient import TestClient

from cross_cutting.web_server.app import create_app
from cross_cutting.web_server.config import WebConfig, WsCloseCodes
from cross_cutting.web_server.launcher import LocalServer, bind_loopback_socket
from cross_cutting.web_server.routes import (
    FORM_DOWNLOAD,
    INPUT_JSON,
    INPUT_NONE,
    INPUT_QUERY,
    INPUT_UPLOAD,
    ROUTER_NAMES,
    ROUTES,
    Route,
)

TOKEN = "test-token-0123456789abcdef-test-token"
DOWNLOAD_SAMPLE = {"file_name": "diagnostics-20261025T101010-ab12.zip", "content": b"PK-sample-bytes"}
FAKE_PORT = 8765  # chỉ để TestClient dựng tiêu đề Host; máy chủ thật luôn dùng cổng 0
BOUNDARY = "----ltboundary"


class FakeRouter:
    """Mọi phương thức Router: ghi lời gọi, trả kết quả đã kịch bản hóa hoặc (200, {"ok": true})."""

    def __init__(self):
        self.calls: list[tuple] = []
        self.script: dict = {}
        self.delays: dict = {}

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        def call(*args):
            self.calls.append((name, args))
            if name in self.delays:
                time.sleep(self.delays[name])
            result = self.script.get(name, (200, {"ok": True}))
            if isinstance(result, Exception):
                raise result
            return result

        return call


def _shared_values() -> dict:
    import tomllib

    with open(Path(__file__).resolve().parents[2] / "configs" / "shared_values.toml", "rb") as handle:
        return tomllib.load(handle)


def fake_routers() -> dict:
    routers = {name: FakeRouter() for name in ROUTER_NAMES}
    for route in ROUTES:
        if route.form == FORM_DOWNLOAD:  # điểm tải về trả diagnostic_file (bytes), không phải JSON
            routers[route.router].script[route.method_name] = (200, DOWNLOAD_SAMPLE)
    return routers


def make_config(tmp_path: Path | None = None, **overrides) -> WebConfig:
    values = {
        "server_port": 0, "ui_dist_dir": str((tmp_path or Path(".")) / "no_such_dist"), "dev_ui_origin": "",
        "json_body_max_bytes": 1048576, "upload_max_mb": 1, "browser_open_timeout_s": 10.0,
        "ws_max_clients": 16, "ws_max_message_bytes": 4096, "ws_send_timeout_s": 5.0, "ws_poll_interval_s": 0.05,
    }
    values.update(overrides)
    values.setdefault("ws_close_codes", WsCloseCodes.from_values(_shared_values()["subtitle_stream_close_codes"]))
    return WebConfig(**values)


def make_client(routers=None, config=None, *, token=TOKEN, port=FAKE_PORT, tmp_path=None) -> tuple[TestClient, dict]:
    routers = routers if routers is not None else fake_routers()
    app = create_app(routers, config or make_config(tmp_path), token, port)
    return TestClient(app, base_url=f"http://127.0.0.1:{port}", raise_server_exceptions=False), routers


def auth(token=TOKEN, **extra) -> dict:
    return {"X-LT-Token": token, **extra}


def multipart(file_name: str | None, content: bytes | None, *, extra_parts=(), boundary=BOUNDARY) -> tuple[bytes, str]:
    parts = []
    if file_name is not None:
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="file_name"\r\n\r\n'.encode() + file_name.encode() + b"\r\n"
        )
    if content is not None:
        parts.append(
            (f'--{boundary}\r\nContent-Disposition: form-data; name="content"; filename="ignored.zip"\r\n'
             "Content-Type: application/zip\r\n\r\n").encode() + content + b"\r\n"
        )
    for name, value in extra_parts:
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode() + value + b"\r\n")
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def request_kwargs(route: Route) -> dict:
    """Đối số TestClient để gọi một điểm giao tiếp với yêu cầu đúng hình dạng vận chuyển."""
    if route.input_kind == INPUT_NONE:
        return {}
    if route.input_kind == INPUT_QUERY:
        return {"params": {"source_lang": "aa", "target_lang": "bb"}}
    if route.input_kind == INPUT_JSON:
        return {"json": {"k": "v"}}
    assert route.input_kind == INPUT_UPLOAD
    body, content_type = multipart("x.zip", b"PK-bytes")
    return {"content": body, "headers": {"Content-Type": content_type}}


def call_route(client: TestClient, route: Route, token=TOKEN, **extra_headers):
    kwargs = request_kwargs(route)
    if route.form == FORM_DOWNLOAD:  # điểm tải về: token trong query, không có tiêu đề X-LT-Token
        kwargs["params"] = {**kwargs.get("params", {}), "token": token}
        return client.request(route.method, route.path, headers=dict(extra_headers), **kwargs)
    headers = {**kwargs.pop("headers", {}), **auth(token), **extra_headers}
    return client.request(route.method, route.path, headers=headers, **kwargs)


@contextlib.contextmanager
def running_server(routers=None, config=None, *, token=TOKEN):
    """Máy chủ uvicorn thật trong một luồng của test, trên 127.0.0.1:0. Chỉ dừng đúng đối tượng này."""
    routers = routers if routers is not None else fake_routers()
    config = config or make_config()
    sock = bind_loopback_socket(0)
    server = LocalServer(create_app(routers, config, token, sock.getsockname()[1]), sock, config)
    thread = threading.Thread(target=server.serve_forever, name="test-web-server")
    thread.start()
    try:
        assert server.wait_started(10), "server did not start"
        yield server, routers
    finally:
        server.request_exit()
        thread.join(timeout=15)
        assert not thread.is_alive()


def raw_request(port: int, method: str, path: str, *, headers=None, body: bytes | None = None, host: str | None = None, timeout: float = 15):
    """Yêu cầu thô bằng http.client (đi qua ổ cắm thật) với Host/Origin tùy ý. Trả (status, headers, body bytes)."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        conn.putheader("Host", host if host is not None else f"127.0.0.1:{port}")
        for name, value in (headers or {}).items():
            conn.putheader(name, value)
        if body is not None:
            conn.putheader("Content-Length", str(len(body)))
        conn.endheaders(body)
        response = conn.getresponse()
        return response.status, {k.lower(): v for k, v in response.getheaders()}, response.read()
    finally:
        conn.close()


def json_of(response) -> object:
    return json.loads(response.content.decode("utf-8"))
