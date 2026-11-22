from __future__ import annotations

import re
from typing import Callable

from .entities import (
    ERR_INTERNAL,
    ERR_VALIDATION,
    Direction,
    InstalledPack,
    LanguageSupport,
    LicenseEntry,
    ManagePacksConfig,
    PackCheckReport,
    PackError,
    PackImportResult,
    PackRoute,
    PackRuntimeInfo,
    RouteHop,
)
from .services import ManagePacksService

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_INTERNAL = 500
LABELS_BY_CODE = {
    "ERR_NOT_FOUND": 404,
    "ERR_PACK_MISSING": 404,
    "ERR_PACK_INVALID": 422,
    "ERR_CONFLICT": 409,
}

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def direction_dict(d: Direction) -> dict:
    return {"source_lang": d.source_lang, "target_lang": d.target_lang}


def installed_pack_dict(p: InstalledPack) -> dict:
    return {
        "pack_id": p.pack_id, "version": p.version, "kind": p.kind, "languages": list(p.languages),
        "directions": [direction_dict(d) for d in p.directions], "engine_type": p.engine_type,
        "min_tier": p.min_tier, "size_bytes": p.size_bytes, "integrity": p.integrity,
        "license_name": p.license_name, "bundled": p.bundled,
    }


def language_support_dict(s: LanguageSupport) -> dict:
    return {"speech_languages": list(s.speech_languages), "reachable": [direction_dict(d) for d in s.reachable]}


def runtime_info_dict(p: PackRuntimeInfo) -> dict:
    return {
        "pack_id": p.pack_id, "version": p.version, "kind": p.kind, "engine_type": p.engine_type,
        "directions": [direction_dict(d) for d in p.directions], "languages": list(p.languages),
        "commit_mode": p.commit_mode, "needs_punctuation": p.needs_punctuation,
        "recommended_threads": p.recommended_threads, "files_dir": p.files_dir, "glossary_file": p.glossary_file,
    }


def route_hop_dict(h: RouteHop) -> dict:
    return {"hop_direction": direction_dict(h.hop_direction), "pack": runtime_info_dict(h.pack)}


def pack_route_dict(r: PackRoute) -> dict:
    return {
        "direction": direction_dict(r.direction), "pivot_used": r.pivot_used,
        "vad_pack": runtime_info_dict(r.vad_pack), "asr_pack": runtime_info_dict(r.asr_pack),
        "punct_pack": runtime_info_dict(r.punct_pack) if r.punct_pack is not None else None,
        "mt_hops": [route_hop_dict(h) for h in r.mt_hops],
    }


def check_report_dict(r: PackCheckReport) -> dict:
    return {
        "pack_id": r.pack_id, "ok": r.ok, "files_checked": r.files_checked,
        "files_failed": list(r.files_failed), "reason": r.reason,
    }


def import_result_dict(r: PackImportResult) -> dict:
    return {
        "pack_id": r.pack_id, "version": r.version, "replaced_version": r.replaced_version,
        "files_verified": r.files_verified,
    }


def license_entry_dict(e: LicenseEntry) -> dict:
    return {
        "pack_id": e.pack_id, "component_name": e.component_name, "license_name": e.license_name,
        "attribution_text": e.attribution_text, "license_text": e.license_text, "upstream_url": e.upstream_url,
    }


class ManagePacksRouter:
    """Mỗi phương thức là một điểm giao tiếp của manage_packs; tên = khóa endpoint trong api_contract."""

    def __init__(self, service: ManagePacksService, config: ManagePacksConfig) -> None:
        self._service = service
        self._pack_id_re = re.compile(config.pack_id_pattern)
        self._language_re = re.compile(config.language_pattern)
        self._zip_suffix = config.zip_suffix.lower()

    # ---- đọc
    def list_installed_http(self) -> Result:
        return self._run(lambda: [installed_pack_dict(p) for p in self._service.list_installed()])

    def list_installed_local(self) -> Result:
        return self.list_installed_http()

    def get_language_support(self) -> Result:
        return self._run(lambda: language_support_dict(self._service.get_language_support()))

    def verify_installed(self) -> Result:
        return self._run(lambda: [check_report_dict(r) for r in self._service.verify_installed()])

    def list_licenses(self) -> Result:
        return self._run(lambda: [license_entry_dict(e) for e in self._service.list_licenses()])

    # ---- nhập, gỡ
    def import_pack_http(self, order: object) -> Result:
        return self._import_by_path(order)

    def import_pack_cli(self, order: object) -> Result:
        return self._import_by_path(order)

    def import_pack_upload(self, upload: object) -> Result:
        problem = self._check_upload(upload)
        if problem:
            return LABEL_VALIDATION, error_body(ERR_VALIDATION, problem)
        return self._run(lambda: import_result_dict(self._service.import_upload(upload["content"])))

    def remove_pack(self, order: object) -> Result:
        if not isinstance(order, dict) or set(order) != {"pack_id"}:
            return LABEL_VALIDATION, error_body(ERR_VALIDATION, "removal_order must have exactly pack_id")
        pack_id = order["pack_id"]
        if not isinstance(pack_id, str) or not self._pack_id_re.match(pack_id):
            return LABEL_VALIDATION, error_body(ERR_VALIDATION, "pack_id has wrong format")
        return self._run(lambda: self._remove(pack_id))

    def _remove(self, pack_id: str) -> None:
        self._service.remove_pack(pack_id)
        return None

    # ---- chọn đường: hợp đồng không có nhãn 400, đầu vào sai hình dạng là lỗi lập trình của bên gọi
    def resolve_route(self, query: object) -> Result:
        if not isinstance(query, dict) or set(query) != {"source_lang", "target_lang"}:
            raise ValueError("route_query must have exactly source_lang and target_lang")
        for lang in query.values():
            if not isinstance(lang, str) or not self._language_re.match(lang):
                raise ValueError(f"route_query language has wrong format: {lang!r}")
        source, target = query["source_lang"], query["target_lang"]
        return self._run(lambda: pack_route_dict(self._service.resolve_route(source, target)))

    # ---- dùng chung
    def _import_by_path(self, order: object) -> Result:
        if not isinstance(order, dict) or set(order) != {"archive_path"}:
            return LABEL_VALIDATION, error_body(ERR_VALIDATION, "import_order must have exactly archive_path")
        path = order["archive_path"]
        if not isinstance(path, str) or not path.strip():
            return LABEL_VALIDATION, error_body(ERR_VALIDATION, "archive_path must be a non-empty string")
        return self._run(lambda: import_result_dict(self._service.import_archive(path)))

    def _check_upload(self, upload: object) -> str | None:
        if not isinstance(upload, dict) or set(upload) != {"file_name", "content"}:
            return "pack_upload must have exactly file_name and content"
        name, content = upload["file_name"], upload["content"]
        if not isinstance(name, str) or not name.strip():
            return "file_name must be a non-empty string"
        if "/" in name or "\\" in name or ":" in name:
            return "file_name must not contain path separators"
        if not name.lower().endswith(self._zip_suffix):
            return f"file_name must end with {self._zip_suffix}"
        if not isinstance(content, bytes) or not content:
            return "content must be non-empty bytes"
        return None

    @staticmethod
    def _run(action: Callable[[], object]) -> Result:
        try:
            return LABEL_OK, action()
        except PackError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)
        except Exception as exc:  # lỗi không lường trước: không để lọt ra Main
            return LABEL_INTERNAL, error_body(ERR_INTERNAL, type(exc).__name__)
