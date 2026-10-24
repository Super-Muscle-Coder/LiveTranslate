"""Phục vụ trang ui đã biên dịch (W5). Chỉ đọc trong thư mục ui_dist_dir; không bao giờ tự chế giao diện thay."""
from __future__ import annotations

import mimetypes
from dataclasses import dataclass
from pathlib import Path

INDEX_FILE = "index.html"
RESERVED_PATHS = frozenset({"/docs", "/redoc", "/openapi.json"})  # đường mặc định của FastAPI: không bao giờ phục vụ
TEXT_TYPES = ("text/", "application/javascript", "application/json", "image/svg+xml")
FALLBACK_CONTENT_TYPE = "application/octet-stream"
# Bảng đăng ký của Windows có thể đặt sai kiểu cho .js (module script cần JavaScript): không phụ thuộc vào nó.
EXPLICIT_TYPES = {
    ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
    ".json": "application/json", ".svg": "image/svg+xml", ".wasm": "application/wasm", ".map": "application/json",
    ".txt": "text/plain", ".ico": "image/x-icon", ".png": "image/png", ".woff2": "font/woff2",
}

DIAGNOSTIC_PAGE = (
    '<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Live Translate</title></head><body>'
    "<h1>Live Translate</h1>"
    "<p>UI chưa biên dịch: chạy build trong <code>ui/</code> rồi khởi động lại engine.</p>"
    "<p>Engine đang chạy. Địa chỉ API: <code>http://127.0.0.1:{port}</code></p>"
    "</body></html>"
)


@dataclass(frozen=True)
class StaticResponse:
    status: int
    content_type: str
    body: bytes


def content_security_policy(port: int) -> str:
    return (
        f"default-src 'self'; connect-src 'self' ws://127.0.0.1:{port} ws://localhost:{port}; "
        "frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    )


def _unsafe(path: str) -> bool:
    if "\x00" in path or "\\" in path:
        return True
    return any(segment in ("..", ".") or ":" in segment for segment in path.split("/"))


class StaticSite:
    def __init__(self, root: str | None, port: int):
        self._root = Path(root).resolve() if root else None
        self._port = port

    def diagnostic(self) -> StaticResponse:
        return StaticResponse(200, "text/html; charset=utf-8", DIAGNOSTIC_PAGE.format(port=self._port).encode("utf-8"))

    def respond(self, path: str) -> StaticResponse | None:
        """None = không có tệp (404). Đường dẫn thoát khỏi thư mục cũng là None, không bao giờ đọc ngoài thư mục."""
        if path in RESERVED_PATHS or _unsafe(path):
            return None
        relative = path.lstrip("/")
        has_extension = "." in relative.rsplit("/", 1)[-1]
        found = self._find(relative) if relative else None
        if found is not None:
            return self._read(found)
        if has_extension:
            return None
        index = self._find(INDEX_FILE)
        return self._read(index) if index is not None else self.diagnostic()

    def _find(self, relative: str) -> Path | None:
        if self._root is None:
            return None
        try:
            candidate = (self._root / relative).resolve()
            candidate.relative_to(self._root)
            return candidate if candidate.is_file() else None
        except (OSError, ValueError):
            return None

    @staticmethod
    def _read(path: Path) -> StaticResponse | None:
        try:
            body = path.read_bytes()
        except OSError:
            return None
        suffix = path.suffix.lower()
        content_type = EXPLICIT_TYPES.get(suffix) or mimetypes.guess_type(path.name)[0] or FALLBACK_CONTENT_TYPE
        if content_type.startswith(TEXT_TYPES):
            content_type += "; charset=utf-8"
        return StaticResponse(200, content_type, body)
