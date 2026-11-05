"""Bảng điểm giao tiếp HTTP: một dòng dữ liệu cho mỗi điểm, một bộ điều phối chung đọc bảng (W3).

Thêm một điểm giao tiếp = thêm một dòng vào ROUTES (và Router của workflow đã có phương thức tương ứng).
Nhãn khai báo chép từ api_contract; tests/web/test_contract_coverage.py đối chiếu bảng với hợp đồng.
"""
from __future__ import annotations

from dataclasses import dataclass

INPUT_NONE = "none"
INPUT_QUERY = "query"  # GET: các trường của input đi trong query string
INPUT_JSON = "json"  # POST/PUT: thân JSON
INPUT_UPLOAD = "upload"  # POST multipart/form-data (form http_upload)

FORM_HTTP = "http"
FORM_UPLOAD = "http_upload"
FORM_DOWNLOAD = "http_download"


@dataclass(frozen=True)
class Route:
    method: str
    path: str
    form: str
    router: str  # tên workflow trong tập Router do Main trao
    method_name: str  # tên phương thức Router = khóa endpoint trong api_contract
    input_kind: str
    labels: tuple  # nhãn kết quả khai báo (200 và các nhãn lỗi); 401 và 500 áp dụng ngầm

    @property
    def key(self) -> str:
        return f"{self.method} {self.path}"


ROUTES: tuple = (
    Route("GET", "/session/current", FORM_HTTP, "translate_live", "get_session_state", INPUT_NONE, (200,)),
    Route("POST", "/session/start", FORM_HTTP, "translate_live", "start_session", INPUT_JSON, (200, 400, 404, 409, 422, 424, 503)),
    Route("POST", "/session/stop", FORM_HTTP, "translate_live", "stop_session", INPUT_JSON, (200, 400, 404)),
    Route("POST", "/session/lane", FORM_HTTP, "translate_live", "set_active_lane", INPUT_JSON, (200, 400, 404, 409)),
    Route("GET", "/packs/languages", FORM_HTTP, "manage_packs", "get_language_support", INPUT_NONE, (200,)),
    Route("GET", "/packs", FORM_HTTP, "manage_packs", "list_installed_http", INPUT_NONE, (200,)),
    Route("POST", "/packs/verify", FORM_HTTP, "manage_packs", "verify_installed", INPUT_NONE, (200,)),
    Route("POST", "/packs/import", FORM_HTTP, "manage_packs", "import_pack_http", INPUT_JSON, (200, 400, 404, 409, 422)),
    Route("POST", "/packs/upload", FORM_UPLOAD, "manage_packs", "import_pack_upload", INPUT_UPLOAD, (200, 400, 409, 422)),
    Route("POST", "/packs/remove", FORM_HTTP, "manage_packs", "remove_pack", INPUT_JSON, (200, 400, 404, 409)),
    Route("GET", "/packs/licenses", FORM_HTTP, "manage_packs", "list_licenses", INPUT_NONE, (200,)),
    Route("GET", "/settings", FORM_HTTP, "manage_settings", "get_settings", INPUT_NONE, (200,)),
    Route("PUT", "/settings", FORM_HTTP, "manage_settings", "save_settings", INPUT_JSON, (200, 400)),
    Route("GET", "/glossary", FORM_HTTP, "manage_glossary", "get_glossary_http", INPUT_QUERY, (200, 400)),
    Route("PUT", "/glossary", FORM_HTTP, "manage_glossary", "save_glossary", INPUT_JSON, (200, 400)),
    Route("GET", "/audio/devices", FORM_HTTP, "inspect_audio_input", "list_devices", INPUT_NONE, (200,)),
    Route("POST", "/audio/probe", FORM_HTTP, "inspect_audio_input", "probe_device", INPUT_JSON, (200, 400, 424)),
    Route("POST", "/clock/probe", FORM_HTTP, "publish_subtitles", "probe_clock", INPUT_JSON, (200, 400)),
    Route("GET", "/subtitles/transcript", FORM_HTTP, "publish_subtitles", "get_transcript", INPUT_NONE, (200,)),
    Route("GET", "/machine/hardware", FORM_HTTP, "inspect_hardware", "get_report_http", INPUT_NONE, (200,)),
    Route("POST", "/machine/assess", FORM_HTTP, "assess_machine", "run_assessment", INPUT_JSON, (200, 400, 404, 409, 422)),
    Route("GET", "/machine/profile", FORM_HTTP, "assess_machine", "get_profile", INPUT_NONE, (200, 404)),
    Route("PUT", "/machine/tier", FORM_HTTP, "assess_machine", "set_tier", INPUT_JSON, (200, 400, 409)),
    Route("POST", "/diagnostics/export", FORM_HTTP, "export_diagnostics", "export_bundle", INPUT_JSON, (200, 400)),
    # Tải về: token đi trong query `token` (guard), cổng kiểm bỏ nó trước khi trao phần còn lại của query cho Router.
    Route("GET", "/diagnostics/download", FORM_DOWNLOAD, "export_diagnostics", "download_bundle", INPUT_QUERY, (200, 400, 404)),
)

FORM_WEBSOCKET = "websocket"
FORM_WS_MESSAGE = "ws_message"


@dataclass(frozen=True)
class WsRoute:
    """Một kết nối WebSocket và các bản tin khách gửi lên qua nó (ws_message)."""

    address: str  # địa chỉ trong hợp đồng, ví dụ "WS /ws/subtitles"
    path: str
    router: str
    key: str  # khóa endpoint trong api_contract
    ack_address: str  # địa chỉ của bản tin khách gửi, "WS-MSG render_ack"
    ack_key: str
    ack_method_name: str  # phương thức Router nhận bản tin đó


WS_ROUTES: tuple = (
    WsRoute(
        "WS /ws/subtitles", "/ws/subtitles", "publish_subtitles", "subtitle_stream",
        "WS-MSG render_ack", "acknowledge_render", "acknowledge_render",
    ),
)

ROUTER_NAMES = tuple(sorted({route.router for route in ROUTES} | {route.router for route in WS_ROUTES}))
