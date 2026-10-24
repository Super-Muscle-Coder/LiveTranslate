"""Đọc yêu cầu thành đối số của Router (W7, W17). Mọi lỗi ở đây là BadRequest -> 400 ERR_VALIDATION.

Chỉ phân tích hình dạng vận chuyển (JSON hợp lệ, đối tượng, multipart đúng hai phần); kiểm trường là việc của Routers.
"""
from __future__ import annotations

import json
from urllib.parse import parse_qsl

from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import MultipartParser, parse_options_header

JSON_CONTENT_TYPE = b"application/json"
MULTIPART_CONTENT_TYPE = b"multipart/form-data"
UPLOAD_FIELD_FILE_NAME = "file_name"
UPLOAD_FIELD_CONTENT = "content"
UPLOAD_FIELDS = (UPLOAD_FIELD_FILE_NAME, UPLOAD_FIELD_CONTENT)
UPLOAD_NAME_FIELD_MAX_BYTES = 4096  # phần văn bản file_name
UPLOAD_OVERHEAD_BYTES = 1024 * 1024  # biên cho đường biên, tiêu đề phần và phần file_name


class BadRequest(Exception):
    """Yêu cầu sai hình dạng vận chuyển; message là lý do ngắn, không chứa dữ liệu của bên gửi."""


def _reject_constant(_name: str):
    raise BadRequest("JSON contains NaN or Infinity")


def _content_length(headers: dict[str, str]) -> int | None:
    value = headers.get("content-length")
    if value is None:
        return None
    if not value.isdigit():
        raise BadRequest("invalid Content-Length")
    return int(value)


async def read_limited(request, limit: int) -> bytes:
    declared = _content_length(request.headers)
    if declared is not None and declared > limit:
        raise BadRequest("request body is too large")
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise BadRequest("request body is too large")
        chunks.append(chunk)
    return b"".join(chunks)


def parse_query(query_string: bytes) -> dict[str, str]:
    if not query_string:
        return {}
    try:
        pairs = parse_qsl(query_string.decode("utf-8"), keep_blank_values=True, strict_parsing=True)
    except (UnicodeDecodeError, ValueError):
        raise BadRequest("invalid query string") from None
    result: dict[str, str] = {}
    for key, value in pairs:
        if key in result:
            raise BadRequest("duplicate query parameter")
        result[key] = value
    return result


def parse_json_object(body: bytes) -> dict:
    try:
        value = json.loads(body.decode("utf-8"), parse_constant=_reject_constant)
    except BadRequest:
        raise
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise BadRequest("body is not valid JSON") from None
    if not isinstance(value, dict):
        raise BadRequest("body must be a JSON object")
    return value


def require_json_content_type(headers: dict[str, str]) -> None:
    content_type, _options = parse_options_header(headers.get("content-type"))
    if content_type != JSON_CONTENT_TYPE:
        raise BadRequest("Content-Type must be application/json")


class _UploadCollector:
    """Gom hai phần của multipart: file_name (văn bản) và content (tệp). Phần thừa, thiếu, trùng -> BadRequest."""

    def __init__(self, max_content_bytes: int):
        self._max_content = max_content_bytes
        self._header_name = b""
        self._header_value = b""
        self._headers: dict[bytes, bytes] = {}
        self._current: str | None = None
        self._chunks: list[bytes] = []
        self._size = 0
        self.values: dict[str, bytes] = {}
        self.ended = False

    def callbacks(self) -> dict:
        return {
            "on_part_begin": self._part_begin, "on_header_field": self._header_field,
            "on_header_value": self._header_value_data, "on_header_end": self._header_end,
            "on_headers_finished": self._headers_finished, "on_part_data": self._part_data,
            "on_part_end": self._part_end, "on_end": self._end,
        }

    def _part_begin(self) -> None:
        self._headers, self._header_name, self._header_value = {}, b"", b""
        self._current, self._chunks, self._size = None, [], 0

    def _header_field(self, data: bytes, start: int, end: int) -> None:
        self._header_name += data[start:end]

    def _header_value_data(self, data: bytes, start: int, end: int) -> None:
        self._header_value += data[start:end]

    def _header_end(self) -> None:
        self._headers[self._header_name.lower()] = self._header_value
        self._header_name, self._header_value = b"", b""

    def _headers_finished(self) -> None:
        disposition = self._headers.get(b"content-disposition")
        if disposition is None:
            raise BadRequest("multipart part without Content-Disposition")
        kind, options = parse_options_header(disposition)
        name = options.get(b"name", b"").decode("utf-8", errors="replace")
        if kind != b"form-data" or name not in UPLOAD_FIELDS:
            raise BadRequest("unexpected multipart part")
        if name in self.values:
            raise BadRequest("duplicate multipart part")
        self._current = name

    def _part_data(self, data: bytes, start: int, end: int) -> None:
        self._size += end - start
        limit = self._max_content if self._current == UPLOAD_FIELD_CONTENT else UPLOAD_NAME_FIELD_MAX_BYTES
        if self._size > limit:
            raise BadRequest("multipart part is too large")
        self._chunks.append(data[start:end])

    def _part_end(self) -> None:
        self.values[self._current] = b"".join(self._chunks)
        self._chunks = []

    def _end(self) -> None:
        self.ended = True


async def read_upload(request, max_content_bytes: int) -> dict:
    """POST multipart/form-data với đúng hai phần file_name và content -> {file_name: str, content: bytes}."""
    content_type, options = parse_options_header(request.headers.get("content-type"))
    boundary = options.get(b"boundary")
    if content_type != MULTIPART_CONTENT_TYPE or not boundary:
        raise BadRequest("Content-Type must be multipart/form-data with a boundary")
    declared = _content_length(request.headers)
    if declared is not None and declared > max_content_bytes + UPLOAD_OVERHEAD_BYTES:
        raise BadRequest("request body is too large")
    collector = _UploadCollector(max_content_bytes)
    try:
        parser = MultipartParser(boundary, collector.callbacks())
        async for chunk in request.stream():
            parser.write(chunk)
        parser.finalize()
    except MultipartParseError:
        raise BadRequest("malformed multipart body") from None
    except ValueError:
        raise BadRequest("malformed multipart body") from None
    if not collector.ended or set(collector.values) != set(UPLOAD_FIELDS):
        raise BadRequest("multipart body must have exactly the parts file_name and content")
    try:
        file_name = collector.values[UPLOAD_FIELD_FILE_NAME].decode("utf-8")
    except UnicodeDecodeError:
        raise BadRequest("file_name is not UTF-8") from None
    return {"file_name": file_name, "content": collector.values[UPLOAD_FIELD_CONTENT]}
