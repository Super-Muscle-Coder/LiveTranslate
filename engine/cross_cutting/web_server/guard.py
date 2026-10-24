"""Cổng kiểm của máy chủ cục bộ (W4): Host -> Origin -> Sec-Fetch-Site -> token. Mọi lỗi cùng một thân 401."""
from __future__ import annotations

import json
import secrets
from urllib.parse import parse_qs

ERR_UNAUTHORIZED = "ERR_UNAUTHORIZED"
UNAUTHORIZED_BODY = json.dumps(
    {"code": ERR_UNAUTHORIZED, "message": "unauthorized", "details": None}, separators=(",", ":")
).encode("utf-8")
LOOPBACK_HOSTS = ("127.0.0.1", "localhost")
TOKEN_HEADER = "x-lt-token"
TOKEN_QUERY_PARAM = "token"
SEC_FETCH_SITE_HEADER = "sec-fetch-site"
SEC_FETCH_CROSS_SITE = "cross-site"
WS_CLOSE_UNAUTHORIZED = 4401


def decode_headers(raw_headers) -> dict[str, str]:
    """Tiêu đề ASGI (bytes) -> dict chữ thường. Tiêu đề lặp: giữ giá trị đầu (không để bên gửi chọn giá trị sau)."""
    result: dict[str, str] = {}
    for name, value in raw_headers:
        result.setdefault(name.decode("latin-1").lower(), value.decode("latin-1"))
    return result


class Guard:
    def __init__(self, token: str, port: int, dev_ui_origin: str = "", download_paths: frozenset = frozenset()):
        self._token = token.encode("utf-8")
        self._hosts = {f"{host}:{port}" for host in LOOPBACK_HOSTS}
        self._origins = {f"http://{host}" for host in self._hosts}
        self.dev_ui_origin = dev_ui_origin
        self._download_paths = download_paths

    @property
    def own_origins(self) -> frozenset:
        return frozenset(self._origins)

    def host_ok(self, headers: dict[str, str]) -> bool:
        host = headers.get("host")
        return host is not None and host.lower() in self._hosts

    def origin_ok(self, headers: dict[str, str]) -> bool:
        origin = headers.get("origin")
        if origin is None:
            return True
        return origin in self._origins or (bool(self.dev_ui_origin) and origin == self.dev_ui_origin)

    @staticmethod
    def fetch_site_ok(headers: dict[str, str]) -> bool:
        return headers.get(SEC_FETCH_SITE_HEADER, "").lower() != SEC_FETCH_CROSS_SITE

    def token_ok(self, headers: dict[str, str], path: str, query_string: bytes) -> bool:
        if path in self._download_paths:
            values = parse_qs(query_string.decode("latin-1"), keep_blank_values=True).get(TOKEN_QUERY_PARAM, [])
            candidate = values[0].encode("utf-8") if len(values) == 1 else b""
        else:
            candidate = headers.get(TOKEN_HEADER, "").encode("latin-1")
        return secrets.compare_digest(candidate, self._token)

    def check_host_only(self, headers: dict[str, str]) -> bool:
        """Trang tĩnh: chỉ Host (chống DNS rebinding); trình duyệt điều hướng không gắn tiêu đề tùy ý."""
        return self.host_ok(headers)

    def check_full(self, headers: dict[str, str], path: str, query_string: bytes) -> bool:
        return (
            self.host_ok(headers)
            and self.origin_ok(headers)
            and self.fetch_site_ok(headers)
            and self.token_ok(headers, path, query_string)
        )

    def check_websocket(self, headers: dict[str, str], query_string: bytes) -> bool:
        """E-007b: WebSocket dùng token trong query `token`; Host và Origin kiểm TRƯỚC khi chấp nhận kết nối."""
        if not (self.host_ok(headers) and self.origin_ok(headers) and self.fetch_site_ok(headers)):
            return False
        values = parse_qs(query_string.decode("latin-1"), keep_blank_values=True).get(TOKEN_QUERY_PARAM, [])
        candidate = values[0].encode("utf-8") if len(values) == 1 else b""
        return secrets.compare_digest(candidate, self._token)

    def cors_origin(self, headers: dict[str, str]) -> str | None:
        """Origin được phép đọc phản hồi (chỉ origin máy chủ phát triển ui, khi cấu hình bật và Host đúng)."""
        origin = headers.get("origin")
        if self.dev_ui_origin and origin == self.dev_ui_origin and self.host_ok(headers):
            return origin
        return None

    def preflight_ok(self, headers: dict[str, str]) -> bool:
        return self.cors_origin(headers) is not None
