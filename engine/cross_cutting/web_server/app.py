# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.web_server
# clause: clause_b_engine
# component: app
# last_updated_by: coding-agent@2026-10-27#011
# last_updated_at: 2026-10-27T09:34:00+07:00
#
# EXPERIENCES:
#   - id: web_server-EXP-001
#     content: >
#       Hạ tầng cắt ngang (không phải workflow): config.py (WebConfig), routes.py (bảng điểm HTTP, 22 dòng sau E-009, một dòng dữ liệu mỗi điểm), guard.py
#       (Host -> Origin -> Sec-Fetch-Site -> token, mọi lỗi cùng một thân 401), body.py (JSON/multipart/query -> đối số Router),
#       static.py (trang ui, chỉ Host), app.py (create_app: middleware cổng kiểm + bộ điều phối chung), launcher.py (ổ cắm, uvicorn,
#       mở trình duyệt, tắt êm). Router đồng bộ chạy trong threadpool nên start_session chặn không làm đứng yêu cầu khác. Không dùng
#       mô hình pydantic: FastAPI tự kiểm hình dạng sẽ trả 422 sai nhãn; /docs, /redoc, /openapi.json tắt, và trang tĩnh trả 404.
#   - id: web_server-EXP-002
#     content: >
#       Cổng kiểm là middleware ASGI thuần ngoài cùng, nên 401 đến TRƯỚC mọi 404/405 (không có oracle về đường dẫn). GET vào đường
#       không thuộc bảng là trang tĩnh (chỉ Host); mọi phương thức khác, và mọi phương thức trên đường thuộc bảng, kiểm đủ ba điều
#       rồi mới 404. Token ở điểm http/http_upload CHỈ trong tiêu đề X-LT-Token (token trong query -> 401); điểm http_download dùng
#       query `token` (điểm duy nhất: GET /diagnostics/download từ E-009). check_websocket của guard để E-007b dùng lại.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test web xanh, ổn định qua ba lần chạy liên tiếp; 35 phép cắn thử một đoạn (web, manage_settings, translate_live C5/C6): 34 bị
#       bắt ngay, 1 sống sót (bỏ giới hạn thân khi đọc theo luồng, vì chỉ có test qua Content-Length) nên đã thêm test thân chunked và
#       giờ bị bắt. Phép cắn đơn _unsafe của static.py chỉ bị bắt ở test đơn vị vì relative_to che chắn (hai lớp phòng thủ chồng nhau);
#       bỏ cả hai thì test qua ổ cắm thật đỏ.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\manage_settings engine\tests\web engine\tests\main
#       engine\tests\contract\test_manage_settings_contract.py engine\tests\translate_live -q  (x3)
#     result: >
#       610 passed ba lần (38,9 s mỗi lần). E2E thật (tests/e2e/test_e2e_web.py, 4 test): 4 passed trong 44 s trên Windows, gồm tiến trình
#       engine thật dừng bằng Ctrl+Break (mã thoát 0), phiên vi->en qua HTTP với Router và gói thật (final 3, translated 3), bản start
#       thứ hai khi đang nạp -> 409, tải gói thật lên -> 200.
#     recorded_at: 2026-10-24T09:40:00+07:00
#   - claim: >
#       WebSocket phụ đề qua uvicorn+wsproto thật: cổng kiểm trước accept, 400 ở bắt tay, nhiều giao diện, thay cùng client_id, người nhận chậm,
#       dọn dẹp đúng một lần, tắt êm 1001, token không lộ; render_ack và /clock/probe.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\publish_subtitles engine\tests\web engine\tests\main engine\tests\contract\test_publish_subtitles_contract.py engine\tests\manage_settings engine\tests\translate_live -q  (x3);
#       và với LT_PACKS_DIR, LT_MODELS_DIR đặt: engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_subtitles_ws.py -m e2e -s -q
#     result: >
#       Số test ba lần: xem báo cáo E-007b. E2E: tiến trình thật 3 WebSocket mở, Ctrl+Break thoát 0 trong 0,26 s, cả ba nhận 1001; phiên vi->en
#       thật tới 2 giao diện: 23 tin, 3 câu chốt, 3 bản dịch, render_ack -> đúng 1 ui_rendered trong nhật ký thật.
#     recorded_at: 2026-10-24T11:30:00+07:00
#
# NOTES:
#   - content: >
#       Thư viện ghim: fastapi==0.143.0 (phát hành 2026-10-08), uvicorn==0.54.0 (2026-09-25), python-multipart==0.0.32 (2026-06-04);
#       dev: httpx==0.28.1. Kéo theo (pip tự cài): starlette 1.9.0, pydantic 2.14.1 + pydantic_core 2.50.1 (DUY NHẤT có phần native:
#       _pydantic_core.pyd, cho P-000), anyio 4.15.1, h11 0.16.0, click 8.5.0, idna, typing_extensions, typing_inspection 0.4.4,
#       annotated_types, annotated_doc, opentelemetry-api 1.45.1 (fastapi 0.143 bắt buộc, thuần Python). Không uvloop/httptools/websockets.
#       Giấy phép cùng loại MIT/BSD/Apache-2.0. uvicorn 0.54 có thêm các giao thức 'zttp'/'zuvloop' (chọn tường minh h11 + asyncio).
#       Cảnh báo pytest: starlette TestClient báo "install httpx2" (chỉ cảnh báo, không đổi test).
#     written_at: 2026-10-24
#   - content: >
#       Số tham khảo (Windows 11, máy phát triển, không giới hạn nhân): khởi động `--mode web` tới dòng `listening:` 1,33 s (gồm nạp
#       sherpa-onnx/ctranslate2 vì dựng chuỗi phiên ngay lúc khởi động; chưa làm nạp chậm). Tải lên 300 MB dữ liệu ngẫu nhiên (x.zip, 422):
#       đỉnh cấp phát Python (tracemalloc, cả tiến trình) 2,00 x kích thước tệp (600 MiB), dưới ngưỡng 2,5 x nên KHÔNG đề xuất tải lên theo
#       luồng; chưa đo gói hợp lệ cỡ lớn (service import_upload có thể sao chép thêm).
#     written_at: 2026-10-24
#   - content: >
#       GET vào đường ngoài bảng mà mang X-LT-Token là lời gọi API chứ không phải điều hướng: đi qua cổng kiểm đủ rồi 404 (không nhận nhầm
#       thành trang SPA 200). Router của năm workflow trả 400/404... bằng nhãn riêng; ValueError của điểm không có nhãn 400 thành 500.
#     written_at: 2026-10-24
#   - content: >
#       E-007b xong: bảng WS_ROUTES (routes.py) + subtitles_ws.py; GuardMiddleware từ chối bằng websocket.close 4401 trước accept (uvicorn trả HTTP
#       403). Tham số hỏng -> HTTP 400 ERR_VALIDATION ở bắt tay qua phần mở rộng websocket.http.response của uvicorn+wsproto (nhãn 400 của hợp đồng
#       hiện thực đúng như vậy, không thêm trường/mã). Thư viện wsproto==1.3.2 (2025-11-20), KHÔNG websockets. Launcher: ws="wsproto", ws_max_size =
#       ws_max_message_bytes, ws_per_message_deflate=False; _GracefulServer.shutdown đóng WebSocket 1001 trước khi uvicorn dừng.
#     written_at: 2026-10-24
#   - content: >
#       Vòng gửi: mỗi kết nối một luồng _Pump lấy Subscriber.get(ws_poll_interval_s) và trao đúng MỘT bản tin mỗi lần vòng sự kiện hỏi (không
#       đệm thêm, nên hàng đợi giới hạn của Subscriber vẫn có tác dụng); gửi có hạn ws_send_timeout_s (đóng 1013), cả khung đóng cũng có hạn.
#       subscribe/unsubscribe chạy trên vòng sự kiện nên có thể chờ khóa toàn cục của Router bằng một dòng nhật ký (F4). Plan tự mâu thuẫn ở khung
#       quá lớn (Việc 4 mục 6 bảo bỏ và giữ kết nối, X5 bảo đóng 1009): theo X5. last_seq chỉ nhận 1-18 chữ số (giới hạn chọn thêm). Máy khách
#       WebSocket của test: wsproto phía khách trên ổ cắm thô (tests/web/ws_support.py). Test cũ đổi vì tiền đề hết hiệu lực: test_contract_coverage
#       (tập hoãn, 16 tuyến), test_main_web (năm -> sáu Router), test_web_server_real (_RecordingServer nhận web_config), test_publish_subtitles_contract.
#     written_at: 2026-10-24
#   - content: >
#       E-008: bảng ROUTES có 20 dòng (thêm GET /machine/hardware, POST /machine/assess, GET /machine/profile, PUT /machine/tier); POST /machine/assess chặn
#       20-30 s (hiệu chuẩn theo thời gian thực) trong threadpool nên các yêu cầu khác vẫn chạy; máy khách phải đặt hạn chờ >= 60 s. Tập "hoãn" của
#       test_contract_coverage chỉ còn E-009 (/diagnostics/*). Test khóa ws_per_message_deflate=False của launcher: tests/web/test_web_launcher_config.py.
#     written_at: 2026-10-24
#   - content: >
#       E-009: bảng ROUTES có 22 dòng (thêm POST /diagnostics/export, GET /diagnostics/download); tập "hoãn" của test_contract_coverage rỗng. Điểm http_download: token CHỈ trong query `token` (header
#       X-LT-Token -> 401), handler bỏ `token` khỏi dict query trước khi gọi Router (nếu lọt vào, Router từ chối trường thừa -> 400, test khóa); 200 dựng Response application/zip + Content-Disposition
#       attachment với tên chỉ gồm [A-Za-z0-9._-] (sai -> 500, không bao giờ đưa ký tự lạ vào tiêu đề). Cả nội dung gói nằm trong bộ nhớ khi tải (diagnostic_file.content là bytes theo hợp đồng);
#       chưa có đường trả tệp theo luồng và cũng chưa cần (trần 200 MB ở export_diagnostics). Ở test: web_support.call_route đặt token vào query cho form http_download; fake_routers kịch bản sẵn thân tải về.
#     written_at: 2026-10-25
#   - content: >
#       E-009b: bốn mã đóng WS lấy từ shared_values (WebConfig.ws_close_codes, kiểu WsCloseCodes; WsRegistry và các vòng gửi/nhận của
#       subtitles_ws.py nhận nó, không còn hằng số ghi tay). Nhánh message_too_big trong _receive_loop chỉ là đường dự phòng
#       (uvicorn/wsproto tự cắt 1009 trước ở ws_max_size). routes.py: nhãn 409 thêm cho /packs/import, /packs/upload; 422 cho
#       /machine/assess. launcher.py thêm start_background_server/BackgroundServer/ServerStartError (máy chủ luồng nền cho engine
#       replay-web: không in gì, không trình duyệt, chờ started và một kết nối TCP, stop() tắt êm đóng WebSocket 1001).
#     written_at: 2026-10-27
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import re
import sys

from fastapi import FastAPI, Request
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from .body import (
    BadRequest,
    parse_json_object,
    parse_query,
    read_limited,
    read_upload,
    require_json_content_type,
)
from .config import WebConfig
from .guard import (
    TOKEN_QUERY_PARAM,
    UNAUTHORIZED_BODY,
    WS_CLOSE_UNAUTHORIZED,
    TOKEN_HEADER,
    Guard,
    decode_headers,
)
from .routes import (
    FORM_DOWNLOAD,
    INPUT_JSON,
    INPUT_NONE,
    INPUT_QUERY,
    INPUT_UPLOAD,
    ROUTER_NAMES,
    ROUTES,
    WS_ROUTES,
    Route,
)
from .static import StaticSite, content_security_policy
from .subtitles_ws import WsRegistry, make_subtitles_endpoint

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_INTERNAL = "ERR_INTERNAL"
LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_NOT_FOUND = 404
LABEL_INTERNAL = 500
JSON_MEDIA_TYPE = "application/json; charset=utf-8"
DOWNLOAD_MEDIA_TYPE = "application/zip"
DOWNLOAD_FILE_KEYS = ("file_name", "content")
DOWNLOAD_SAFE_NAME = re.compile(r"[A-Za-z0-9._-]{1,128}")
CORS_ALLOWED_HEADERS = "X-LT-Token, Content-Type"
PREFLIGHT_STATUS = 204
UNAUTHORIZED_STATUS = 401
ALL_METHODS = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD"]
STATIC_ROUTE_NAME = "static"
STATIC_ROUTE_PATH = "/{static_path:path}"
STATIC_METHOD = "GET"
SECURITY_HEADERS = {
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
}


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def json_response(status: int, body) -> Response:
    payload = json.dumps(body, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    return Response(content=payload, status_code=status, media_type=JSON_MEDIA_TYPE)


def error_response(status: int, code: str, message: str) -> Response:
    return json_response(status, error_body(code, message))


def download_response(body) -> Response:
    """diagnostic_file -> tải về dạng zip. Tên tệp đi vào tiêu đề nên chỉ nhận ký tự an toàn; sai hình dạng thì ném (thành 500)."""
    if not isinstance(body, dict) or set(body) != set(DOWNLOAD_FILE_KEYS):
        raise ValueError("diagnostic_file has wrong keys")
    name, content = body["file_name"], body["content"]
    if not isinstance(name, str) or not DOWNLOAD_SAFE_NAME.fullmatch(name) or not isinstance(content, (bytes, bytearray)):
        raise ValueError("diagnostic_file has wrong value types")
    return Response(
        content=bytes(content), status_code=LABEL_OK, media_type=DOWNLOAD_MEDIA_TYPE,
        headers={"content-disposition": f'attachment; filename="{name}"'},
    )


def _log_failure(what: str, route_key: str) -> None:
    # Chỉ tên lớp ngoại lệ và `METHOD path` của bảng tuyến: không thân, không query, không tiêu đề (quy ước 6, W8).
    sys.stderr.write(f"web_server: {what} {route_key}\n")
    sys.stderr.flush()


def is_static_request(method: str, path: str, headers, api_methods: dict) -> bool:
    """GET vào đường ngoài bảng và không mang X-LT-Token là điều hướng của trình duyệt -> trang tĩnh (chỉ Host).
    Lời gọi API luôn mang token, nên đường lạ có token đi vào cổng kiểm đủ rồi 404, không bao giờ nhận nhầm một trang HTML."""
    return method == STATIC_METHOD and path not in api_methods and TOKEN_HEADER not in headers


class GuardMiddleware:
    """Middleware ASGI thuần, ngoài cùng: kiểm Host/Origin/Sec-Fetch-Site/token trước mọi bộ định tuyến (W4, W6)."""

    def __init__(self, app, guard: Guard, api_methods: dict, preflight_methods: list):
        self.app = app
        self._guard = guard
        self._api_methods = api_methods
        self._preflight_methods = preflight_methods

    async def __call__(self, scope, receive, send):
        kind = scope["type"]
        if kind == "lifespan":
            await self.app(scope, receive, send)
            return
        headers = decode_headers(scope["headers"])
        query_string = scope.get("query_string", b"")
        if kind == "websocket":
            if not self._guard.check_websocket(headers, query_string):
                await send({"type": "websocket.close", "code": WS_CLOSE_UNAUTHORIZED})
                return
            await self.app(scope, receive, send)
            return
        method, path = scope["method"], scope["path"]
        if method == "OPTIONS":
            await self._preflight(path, headers, send)
            return
        static_page = is_static_request(method, path, headers, self._api_methods)
        allowed = (
            self._guard.check_host_only(headers) if static_page else self._guard.check_full(headers, path, query_string)
        )
        if not allowed:
            await self._reply(send, headers, UNAUTHORIZED_STATUS, UNAUTHORIZED_BODY, JSON_MEDIA_TYPE)
            return
        await self.app(scope, receive, self._wrap(send, headers))

    async def _preflight(self, path: str, headers: dict, send) -> None:
        if not self._guard.preflight_ok(headers):
            await self._reply(send, headers, UNAUTHORIZED_STATUS, UNAUTHORIZED_BODY, JSON_MEDIA_TYPE)
            return
        methods = sorted(self._api_methods.get(path, ())) or self._preflight_methods
        extra = [
            (b"access-control-allow-methods", ", ".join(methods).encode("latin-1")),
            (b"access-control-allow-headers", CORS_ALLOWED_HEADERS.encode("latin-1")),
        ]
        await self._reply(send, headers, PREFLIGHT_STATUS, b"", None, extra)

    async def _reply(self, send, headers, status, body: bytes, media_type, extra=()) -> None:
        raw = [(b"content-length", str(len(body)).encode("latin-1"))]
        if media_type:
            raw.append((b"content-type", media_type.encode("latin-1")))
        raw.extend(extra)
        wrapped = self._wrap(send, headers)
        await wrapped({"type": "http.response.start", "status": status, "headers": raw})
        await wrapped({"type": "http.response.body", "body": body})

    def _wrap(self, send, headers: dict):
        cors_origin = self._guard.cors_origin(headers)

        async def wrapped(message):
            if message["type"] == "http.response.start":
                raw = list(message.get("headers", []))
                present = {name.lower() for name, _ in raw}
                for name, value in SECURITY_HEADERS.items():
                    if name.encode("latin-1") not in present:
                        raw.append((name.encode("latin-1"), value.encode("latin-1")))
                if cors_origin is not None:
                    raw.append((b"access-control-allow-origin", cors_origin.encode("latin-1")))
                    raw.append((b"vary", b"Origin"))
                message = {**message, "headers": raw}
            await send(message)

        return wrapped


def _make_handler(route: Route, router, config: WebConfig):
    method = getattr(router, route.method_name)
    declared = set(route.labels) | {LABEL_INTERNAL}

    async def read_args(request: Request) -> tuple:
        query_string = request.scope.get("query_string", b"")
        if route.input_kind == INPUT_QUERY:
            await read_limited(request, 0)  # thân phải rỗng: dư một byte là BadRequest
            query = parse_query(query_string)
            if route.form == FORM_DOWNLOAD:
                query.pop(TOKEN_QUERY_PARAM, None)  # token là của cổng kiểm, không bao giờ tới Router
            return (query,)
        if query_string:
            raise BadRequest("unexpected query string")
        if route.input_kind == INPUT_NONE:
            await read_limited(request, 0)
            return ()
        if route.input_kind == INPUT_UPLOAD:
            return (await read_upload(request, config.upload_max_bytes),)
        if route.input_kind == INPUT_JSON:
            require_json_content_type(request.headers)
            return (parse_json_object(await read_limited(request, config.json_body_max_bytes)),)
        raise AssertionError(route.input_kind)

    async def handler(request: Request):
        try:
            args = await read_args(request)
        except BadRequest as exc:
            return error_response(LABEL_VALIDATION, ERR_VALIDATION, str(exc))
        try:
            label, body = await run_in_threadpool(method, *args)
            if label not in declared:
                _log_failure(f"undeclared label {label}", route.key)
                return error_response(LABEL_INTERNAL, ERR_INTERNAL, "internal error")
            if route.form == FORM_DOWNLOAD and label == LABEL_OK:
                return download_response(body)
            return json_response(label, body)
        except Exception as exc:
            _log_failure(type(exc).__name__, route.key)
            return error_response(LABEL_INTERNAL, ERR_INTERNAL, "internal error")

    return handler


def create_app(routers: dict, config: WebConfig, token: str, port: int) -> FastAPI:
    """Dựng ứng dụng ASGI. `routers`: tên workflow -> đối tượng Router (Main trao). Chỉ gọi phương thức Router đã khai báo."""
    missing = [name for name in ROUTER_NAMES if name not in routers]
    if missing:
        raise ValueError(f"missing routers: {', '.join(missing)}")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api_methods: dict[str, set] = {}
    for route in ROUTES:
        app.add_api_route(route.path, _make_handler(route, routers[route.router], config), methods=[route.method])
        api_methods.setdefault(route.path, set()).add(route.method)

    registry = WsRegistry(config.ws_max_clients, config.ws_close_codes)
    app.state.ws_registry = registry  # launcher đóng hết kết nối WebSocket trước khi dừng máy chủ (E-007b X11)
    for ws_route in WS_ROUTES:
        app.router.add_websocket_route(ws_route.path, make_subtitles_endpoint(ws_route, routers[ws_route.router], config, registry))

    site = StaticSite(config.ui_dist_dir, port)
    csp = content_security_policy(port)

    async def static_or_not_found(request: Request):
        path = request.scope["path"]
        if is_static_request(request.method, path, request.headers, api_methods):
            found = site.respond(path)
            if found is not None:
                return Response(
                    content=found.body, status_code=found.status, media_type=found.content_type,
                    headers={"content-security-policy": csp},
                )
        return error_response(LABEL_NOT_FOUND, ERR_NOT_FOUND, "not found")

    app.add_api_route(STATIC_ROUTE_PATH, static_or_not_found, methods=ALL_METHODS, name=STATIC_ROUTE_NAME)

    async def http_error(_request: Request, exc: StarletteHTTPException):
        code = ERR_NOT_FOUND if exc.status_code in (404, 405) else ERR_INTERNAL
        status = LABEL_NOT_FOUND if exc.status_code in (404, 405) else LABEL_INTERNAL
        return error_response(status, code, "not found" if status == LABEL_NOT_FOUND else "internal error")

    app.add_exception_handler(StarletteHTTPException, http_error)

    download_paths = frozenset(route.path for route in ROUTES if route.form == FORM_DOWNLOAD)
    guard = Guard(token, port, config.dev_ui_origin, download_paths)
    preflight_methods = sorted({route.method for route in ROUTES})
    app.add_middleware(GuardMiddleware, guard=guard, api_methods=api_methods, preflight_methods=preflight_methods)
    return app
