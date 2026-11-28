# ===WCA-CHECKPOINT-START===
# workflow: manage_packs
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: manage_packs-EXP-E014b
#     content: >
#       E-014b: get_language_support (GET /packs/languages) suy từ manifest của gói đã cài và dùng được, cùng luật loại trừ với resolve_route: speech_languages = ngôn ngữ của gói nhận dạng dùng được khi có ít nhất một gói VAD dùng được; reachable = mọi (nguồn nghe được, đích) khác nhau mà _mt_hops thành công (trực tiếp hoặc qua tiếng Anh); đích duyệt trong tập ngôn ngữ xuất hiện ở các gói dịch. Không ngôn ngữ nào ghi cứng (quy ước 5).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       import-pack nhập gói giả qua tiến trình con thật, in đúng một dòng pack_import_result, mã thoát đúng.
#     how: >
#       engine\.venv\Scripts\python engine\main.py --mode cli --data-root <tạm> import-pack --archive_path <zip>
#       (zip dựng bằng tests\manage_packs\mp_support.make_pack); lặp lần hai; tệp không có; không đối số.
#     result: >
#       {"pack_id":"demo-vad","version":"1.0.0","replaced_version":null,"files_verified":3} exit 0; lần hai
#       replaced_version "1.0.0" exit 0; ERR_NOT_FOUND exit 3; ERR_VALIDATION exit 2.
#     recorded_at: 2026-10-23T10:15:00+07:00
#
#   - claim: >
#       E-026: gói kind=punct (languages không rỗng, directions rỗng, commit_mode null, needs_punctuation false, engine_type onnx_token_classifier)
#       nhập/gỡ được; resolve_route trả punct_pack; get_language_support không thêm ngôn ngữ vì gói punct.
#     how: >
#       tests\manage_packs\test_manage_packs_punct.py (15 test) và gói thật punct-horizon-small-1.0.0.zip qua tests\recognize_speech\
#       test_real_punct_pack.py; ba phép cắn (bỏ luật loại trừ ngôn ngữ, route bỏ lọc source_lang) làm test đỏ.
#     result: >
#       sáu thư mục (manage_packs, translate_text, recognize_speech, translate_live, contract, main) với LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5
#       và LT_MODELS_DIR=E:\LiveTranslate_models: 1174 passed, 8 skipped, 0 failed, ba lần liên tiếp (47:25, 16:57, 17:45), 22/11/2026; log
#       results/engine/e026_pytest_20261122_090424.log
#     recorded_at: 2026-11-22T12:00:00+07:00
#
# NOTES:
#   - content: >
#       E-002b. F1 (gỡ không sống lại): gỡ đổi tên sang <pack_id>.<uuid>.removed (configs removed_suffix), không
#       dùng .old nữa; _clean_staging luôn xóa mục .removed, chỉ .old theo D5 mới được khôi phục; xóa lỗi chỉ in
#       một cảnh báo stderr (_discard) và lần khởi tạo sau thử lại; đổi tên lỗi -> gói còn nguyên, 500.
#       F2 (mục thư mục trong zip): mục `x/` (file_size 0, không mã hóa, không symlink) qua check_relative_path
#       với tên bỏ '/' cuối, tính vào max_entries và vào trùng tên không phân biệt hoa thường (cả với tệp),
#       bị bỏ qua khi so tập tệp và không tạo trên đĩa. __MACOSX/, .DS_Store, Thumbs.db không được miễn trừ.
#       Test cũ test_directory_entry đổi từ "bị từ chối" sang "được bỏ qua" (hành vi cũ là lỗi D6).
#     written_at: 2026-10-23
#   - content: >
#       Quyết định nội bộ (plan E-002, D1-D16, đã sửa 23/10 theo hợp đồng). D1: zip có đúng một thư mục gốc
#       <pack_id>-<version>/ chứa manifest.json; tên khớp manifest; thư mục gốc không được lưu, thư mục cài là
#       <packs_dir>\<pack_id>\ (D3). D2: tập tệp trong zip (trừ manifest.json) bằng đúng tập files[].path;
#       license_text_file và glossary_file phải nằm trong files. D4: pack_id theo formats.id của hợp đồng
#       (a-z 0-9 . _ -, 1-64, không bắt đầu bằng dấu chấm vì tên đó dành cho .staging); thêm ràng buộc của
#       engine: không kết thúc bằng dấu chấm và không phải tên dành riêng của Windows (Windows bỏ dấu chấm cuối
#       tên thư mục). version theo version_pattern vì nó nằm trong tên thư mục gốc. D5: nhập nguyên tử qua
#       <packs_dir>\.staging\<uuid>\, thay bản cũ qua <pack_id>.<uuid>.old (tên mang pack_id để khôi phục khi
#       khởi tạo lại). D6: không extractall; giới hạn trên số byte thực đọc; tỷ lệ nén chỉ kiểm khi tệp lớn hơn
#       ratio_check_min_bytes (tệp nhỏ nén tốt là bình thường). D8-D12 theo plan; manifest hỏng không có
#       trong list_installed, được báo ở verify_installed. D9: bundled luôn false. D13: remove_pack không bao
#       giờ trả 409. D14: nhiều ứng viên cùng vai -> min_tier thấp hơn trước, rồi pack_id, rồi version cao hơn.
#       Với gói dịch, ứng viên bị loại được tính cho chiều trực tiếp và cho hai chặng qua tiếng Anh trung gian;
#       có ứng viên bị loại ở các chiều đó mà không còn đường dùng được thì 422, không có thì 404.
#     written_at: 2026-10-23
#   - content: >
#       Điểm giao tiếp: ManagePacksRouter (routers.py) có 9 phương thức, tên = khóa endpoint của hợp đồng, trả
#       (nhãn, thân). Điểm HTTP/upload chưa có máy chủ: kiểm token, Host, Origin (quy ước 13) và bọc FastAPI
#       thuộc E-007. event_log nhận từ Main, workflow không import prepare_runtime.
#     written_at: 2026-10-23
#   - content: >
#       Còn lại cho phiên sau: Cần từ Orchestrator (D9) nguồn của bundled (chặng đóng gói); (D13) cơ chế
#       "gói đang dùng" để remove_pack trả 409 (E-006); (D14) chọn gói theo mức máy vì route_query không mang
#       mức máy (E-006/assess_machine). Chưa kiểm: đổi tên thư mục khi phần mềm diệt virus đang giữ handle trên
#       Windows (có thử lại rename_retries lần, test chỉ giả lập lỗi); chưa chạy với gói thật (B-001).
#     written_at: 2026-10-23
#   - content: >
#       E-009b A11: ManagePacksService(…, packs_in_use=None) nhận hàm (nhãn, {'pack_ids': [...]}) do Main trao; _refuse_if_in_use ném
#       PackConflictError (409 ERR_CONFLICT 'pack in use by the running session', details = pack_id) trong remove_pack (sau kiểm 404)
#       và khi nhập: hai lần hỏi (sau khi đọc manifest, và ngay trước khi đổi tên trong _install). Lối vào trả nhãn khác 200 ->
#       RuntimeError (500), không đoán. Nhập gói mới vẫn được khi có phiên. cli import-pack không truyền hàm: luôn rỗng.
#     written_at: 2026-10-27
#   - content: >
#       E-014b (cloud, Linux, Python 3.13.18): mọi thay đổi theo plan session022; test mới nằm cạnh test của workflow. Chưa kiểm trên Windows, chưa kiểm với gói và mô hình thật.
#     written_at: 2026-11-05
#   - content: >
#       E-026: KIND_PUNCT thêm vào KINDS và _kind_rules; kind_engine_types.punct = onnx_token_classifier (configs.toml). Luật chọn punct_pack: các gói
#       punct dùng được có source_lang trong languages, sắp theo _order chung (min_tier thấp hơn, rồi pack_id, rồi version cao hơn), lấy đầu; không có
#       hoặc bị loại (hỏng băm, engine cũ) thì null, KHÔNG báo lỗi (gói punct tùy chọn, khác vad/asr/mt). get_language_support chỉ lấy ngôn ngữ từ gói
#       asr nên không đổi. PackRoute có thêm punct_pack (entities), routers.pack_route_dict luôn có khóa punct_pack. Chưa kiểm: gói punct do
#       build_pack của bench dựng (B-018) ngoài punct-horizon-small-1.0.0.zip.
#     written_at: 2026-11-22
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): đường dẫn test trong EVIDENCE E-026 bị mất ký tự (dấu tab, ký tự xuống dòng) nay đã đúng.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
import re
import sys
import threading
from dataclasses import dataclass, field
from typing import Callable

from .adapters import PackFiles, SystemClock, ZipOpener, absolute_path
from .entities import (
    BadArchiveError,
    Direction,
    InstalledPack,
    INTEGRITY_FAILED,
    INTEGRITY_NOT_VERIFIED,
    INTEGRITY_OK,
    KIND_ASR,
    KIND_MT,
    KIND_PUNCT,
    KIND_VAD,
    LanguageSupport,
    LicenseEntry,
    ManagePacksConfig,
    PackCheckReport,
    PackConflictError,
    PackError,
    PackFile,
    PackImportResult,
    PackInvalidError,
    PackLicense,
    PackManifest,
    PackMissingError,
    PackNotFoundError,
    PackRoute,
    PackRuntimeInfo,
    RouteHop,
    ZipEntryInfo,
)

MANIFEST_KEYS = (
    "manifest_version", "pack_id", "version", "kind", "languages", "directions", "engine_type",
    "commit_mode", "needs_punctuation", "min_tier", "recommended_threads", "min_engine_version",
    "files", "license", "glossary_file",
)
LICENSE_KEYS = ("name", "attribution_text", "license_text_file", "upstream_url", "upstream_revision")
FILE_KEYS = ("path", "sha256", "size_bytes")
DIRECTION_KEYS = ("source_lang", "target_lang")
KINDS = (KIND_VAD, KIND_ASR, KIND_MT, KIND_PUNCT)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _version_tuple(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def _engine_too_old(min_engine_version: str, engine_version: str) -> bool:
    a, b = _version_tuple(min_engine_version), _version_tuple(engine_version)
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) > b + (0,) * (width - len(b))


def _pack_version_key(version: str) -> tuple:
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in version.split("."))


@dataclass
class _Record:
    manifest: PackManifest
    size_bytes: int
    integrity: str = INTEGRITY_NOT_VERIFIED


@dataclass
class _Attempt:
    pack_id: str | None = None


@dataclass
class _Scan:
    records: dict[str, _Record] = field(default_factory=dict)
    broken: dict[str, str] = field(default_factory=dict)


class ManifestValidator:
    """Kiểm hình dạng và ràng buộc của manifest.json (D7). Không đụng đĩa."""

    def __init__(self, config: ManagePacksConfig) -> None:
        self._c = config
        self._pack_id_re = re.compile(config.pack_id_pattern)
        self._version_re = re.compile(config.version_pattern)
        self._language_re = re.compile(config.language_pattern)
        self._path_re = re.compile(config.path_pattern)
        self._engine_version_re = re.compile(config.engine_version_pattern)
        self._sha_re = re.compile(config.sha256_pattern)
        self._reserved = frozenset(n.upper() for n in config.windows_reserved_names)

    def check_pack_id(self, pack_id: object) -> str:
        if not isinstance(pack_id, str) or not self._pack_id_re.match(pack_id):
            raise PackInvalidError("pack_id has wrong format", "pack_id")
        if pack_id.endswith("."):
            raise PackInvalidError("pack_id must not end with a dot", "pack_id")
        if pack_id.split(".")[0].upper() in self._reserved:
            raise PackInvalidError("pack_id is a reserved Windows name", "pack_id")
        return pack_id

    def check_relative_path(self, path: object, field_name: str) -> str:
        if not isinstance(path, str) or not path:
            raise PackInvalidError("path must be a non-empty string", field_name)
        if path.startswith("/") or "\\" in path or ":" in path:
            raise PackInvalidError("path is absolute or uses a drive or backslash", field_name)
        parts = path.split("/")
        if any(p in ("", ".", "..") for p in parts):
            raise PackInvalidError("path has an empty, '.' or '..' component", field_name)
        if not self._path_re.match(path):
            raise PackInvalidError("path has characters outside the allowed set", field_name)
        for part in parts:
            if part.endswith("."):
                raise PackInvalidError("path component ends with a dot", field_name)
            if part.split(".")[0].upper() in self._reserved:
                raise PackInvalidError("path component is a reserved Windows name", field_name)
        return path

    def validate(self, data: object) -> PackManifest:
        if not isinstance(data, dict):
            raise PackInvalidError("manifest is not a JSON object")
        if set(data) != set(MANIFEST_KEYS):
            missing = sorted(set(MANIFEST_KEYS) - set(data))
            extra = sorted(set(data) - set(MANIFEST_KEYS))
            raise PackInvalidError("manifest keys are wrong", f"missing={missing} extra={extra}")
        c = self._c
        if not _is_int(data["manifest_version"]) or data["manifest_version"] != c.supported_manifest_version:
            raise PackInvalidError("unsupported manifest_version", "manifest_version")
        pack_id = self.check_pack_id(data["pack_id"])
        version = data["version"]
        if not isinstance(version, str) or not self._version_re.match(version):
            raise PackInvalidError("version has wrong format", "version")
        kind = data["kind"]
        if kind not in KINDS:
            raise PackInvalidError("unknown kind", "kind")
        engine_type = data["engine_type"]
        if engine_type not in c.kind_engine_types[kind]:
            raise PackInvalidError("engine_type does not match kind", "engine_type")
        languages = self._languages(data["languages"], "languages")
        directions = self._directions(data["directions"])
        commit_mode = data["commit_mode"]
        if commit_mode is not None and commit_mode not in c.commit_modes:
            raise PackInvalidError("unknown commit_mode", "commit_mode")
        if not isinstance(data["needs_punctuation"], bool):
            raise PackInvalidError("needs_punctuation must be boolean", "needs_punctuation")
        if data["min_tier"] not in c.tier_order:
            raise PackInvalidError("unknown min_tier", "min_tier")
        threads = data["recommended_threads"]
        if not _is_int(threads) or threads < 1:
            raise PackInvalidError("recommended_threads must be an integer >= 1", "recommended_threads")
        min_engine = data["min_engine_version"]
        if not isinstance(min_engine, str) or not self._engine_version_re.match(min_engine):
            raise PackInvalidError("min_engine_version cannot be parsed", "min_engine_version")
        self._kind_rules(kind, languages, directions, commit_mode)
        if kind == KIND_PUNCT and data["needs_punctuation"]:
            raise PackInvalidError("punct pack must have needs_punctuation false", "needs_punctuation")
        files = self._files(data["files"])
        licence = self._license(data["license"])
        glossary = data["glossary_file"]
        if glossary is not None:
            glossary = self.check_relative_path(glossary, "glossary_file")
        return PackManifest(
            manifest_version=data["manifest_version"], pack_id=pack_id, version=version, kind=kind,
            languages=languages, directions=directions, engine_type=engine_type, commit_mode=commit_mode,
            needs_punctuation=data["needs_punctuation"], min_tier=data["min_tier"], recommended_threads=threads,
            min_engine_version=min_engine, files=files, license=licence, glossary_file=glossary,
        )

    def _languages(self, value: object, field_name: str) -> tuple[str, ...]:
        if not isinstance(value, list) or not all(isinstance(x, str) and self._language_re.match(x) for x in value):
            raise PackInvalidError("language list has wrong format", field_name)
        return tuple(value)

    def _directions(self, value: object) -> tuple[Direction, ...]:
        if not isinstance(value, list):
            raise PackInvalidError("directions must be a list", "directions")
        found = []
        for item in value:
            if not isinstance(item, dict) or set(item) != set(DIRECTION_KEYS):
                raise PackInvalidError("direction has wrong keys", "directions")
            source, target = item["source_lang"], item["target_lang"]
            for lang in (source, target):
                if not isinstance(lang, str) or not self._language_re.match(lang):
                    raise PackInvalidError("direction language has wrong format", "directions")
            if source == target:
                raise PackInvalidError("direction source and target are equal", "directions")
            found.append(Direction(source, target))
        return tuple(found)

    @staticmethod
    def _kind_rules(kind: str, languages, directions, commit_mode) -> None:
        if kind == KIND_VAD:
            if languages or directions or commit_mode is not None:
                raise PackInvalidError("vad pack must have no languages, directions or commit_mode", "kind")
        elif kind == KIND_ASR:
            if not languages or directions or commit_mode is None:
                raise PackInvalidError("asr pack needs languages and commit_mode and no directions", "kind")
        elif kind == KIND_PUNCT:
            if not languages or directions or commit_mode is not None:
                raise PackInvalidError("punct pack needs languages and no directions or commit_mode", "kind")
        else:
            if not directions or commit_mode is not None:
                raise PackInvalidError("mt pack needs directions and no commit_mode", "kind")
            in_directions = {d.source_lang for d in directions} | {d.target_lang for d in directions}
            if set(languages) != in_directions:
                raise PackInvalidError("mt languages must equal the languages used in directions", "languages")

    def _files(self, value: object) -> tuple[PackFile, ...]:
        if not isinstance(value, list) or not value:
            raise PackInvalidError("files must be a non-empty list", "files")
        found: list[PackFile] = []
        for item in value:
            if not isinstance(item, dict) or set(item) != set(FILE_KEYS):
                raise PackInvalidError("file entry has wrong keys", "files")
            path = self.check_relative_path(item["path"], "files")
            if path == self._c.manifest_name or path.startswith(self._c.manifest_name + "/"):
                raise PackInvalidError("files must not contain the manifest", "files")
            if not isinstance(item["sha256"], str) or not self._sha_re.match(item["sha256"]):
                raise PackInvalidError("sha256 must be 64 lowercase hex characters", "files")
            if not _is_int(item["size_bytes"]) or item["size_bytes"] < 0:
                raise PackInvalidError("size_bytes must be an integer >= 0", "files")
            found.append(PackFile(path, item["sha256"], item["size_bytes"]))
        folded = [f.path.casefold() for f in found]
        if len(set(folded)) != len(folded):
            raise PackInvalidError("duplicate file path", "files")
        for name in folded:
            if any(other.startswith(name + "/") for other in folded):
                raise PackInvalidError("a file path is also a directory of another file", "files")
        return tuple(found)

    def _license(self, value: object) -> PackLicense:
        if not isinstance(value, dict) or set(value) != set(LICENSE_KEYS):
            raise PackInvalidError("license has wrong keys", "license")
        if not all(isinstance(value[k], str) for k in LICENSE_KEYS):
            raise PackInvalidError("license values must be strings", "license")
        if not value["attribution_text"] or not value["license_text_file"]:
            raise PackInvalidError("attribution_text and license_text_file must not be empty", "license")
        self.check_relative_path(value["license_text_file"], "license")
        return PackLicense(**{k: value[k] for k in LICENSE_KEYS})


class ManagePacksService:
    def __init__(self, config: ManagePacksConfig, files: PackFiles, opener: ZipOpener, clock: SystemClock,
                 event_log: object | None, packs_in_use: Callable[[], tuple[int, object]] | None = None) -> None:
        # packs_in_use: lối vào get_packs_in_use của translate_live do Main trao (không import workflow kia); None = không có phiên
        # nào (engine import-pack ở chế độ cli).
        self._packs_in_use = packs_in_use or (lambda: (200, {"pack_ids": []}))
        self._c = config
        self._files = files
        self._opener = opener
        self._clock = clock
        self._events = event_log
        self._validator = ManifestValidator(config)
        self._lock = threading.RLock()
        self._staging = os.path.join(config.packs_dir, config.staging_dir_name)
        self._integrity: dict[str, str] = {}
        self._scan = _Scan()
        self._max_total = config.max_total_uncompressed_mb * config.bytes_per_mb
        self._max_file = config.max_file_mb * config.bytes_per_mb
        self._max_manifest = config.max_manifest_kb * 1024
        self.initialize()

    # ------------------------------------------------------------------ khởi tạo, đệm
    def initialize(self) -> None:
        with self._lock:
            self._files.make_dirs(self._c.packs_dir)
            self._clean_staging()
            self._refresh()

    def _clean_staging(self) -> None:
        if not self._files.is_dir(self._staging):
            return
        suffix = self._c.old_suffix
        for name in self._files.list_dir_names(self._staging):
            path = os.path.join(self._staging, name)
            if name.endswith(self._c.removed_suffix):
                self._discard(path)
                continue
            if name.endswith(suffix) and "." in name[: -len(suffix)]:
                pack_id = name[: -len(suffix)].rsplit(".", 1)[0]
                target = os.path.join(self._c.packs_dir, pack_id)
                if self._id_is_valid(pack_id) and not self._files.exists(target):
                    try:
                        self._rename(path, target)
                        continue
                    except OSError:
                        pass
            self._discard(path)

    def _discard(self, path: str) -> None:
        """Xóa một mục trong .staging; lỗi (antivirus giữ handle) chỉ cảnh báo, lần khởi tạo sau thử lại."""
        try:
            self._files.remove_tree(path)
        except OSError as exc:
            print(f"manage_packs: cannot delete {os.path.basename(path)}: {type(exc).__name__}", file=sys.stderr)

    def _id_is_valid(self, pack_id: str) -> bool:
        try:
            self._validator.check_pack_id(pack_id)
        except PackError:
            return False
        return True

    def _refresh(self) -> None:
        scan = _Scan()
        for name in self._files.list_dir_names(self._c.packs_dir):
            if name.startswith("."):
                continue
            directory = os.path.join(self._c.packs_dir, name)
            if not self._files.is_dir(directory):
                continue
            try:
                manifest_path = os.path.join(directory, self._c.manifest_name)
                raw = self._files.read_bytes(manifest_path, self._max_manifest + 1)
                if len(raw) > self._max_manifest:
                    raise PackInvalidError("manifest is too large")
                manifest = self._validator.validate(self._parse_json(raw))
                if manifest.pack_id != name:
                    raise PackInvalidError("pack_id does not match the directory name", "pack_id")
                size = sum(f.size_bytes for f in manifest.files) + self._files.size_of(manifest_path)
            except PackError as exc:
                scan.broken[name] = exc.message
                continue
            except OSError as exc:
                scan.broken[name] = f"manifest cannot be read: {type(exc).__name__}"
                continue
            scan.records[name] = _Record(manifest, size, self._integrity.get(name, INTEGRITY_NOT_VERIFIED))
        self._integrity = {k: v for k, v in self._integrity.items() if k in scan.records}
        self._scan = scan

    @staticmethod
    def _parse_json(raw: bytes) -> object:
        try:
            return json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise PackInvalidError("manifest is not valid UTF-8 JSON", type(exc).__name__) from exc

    def _set_integrity(self, pack_id: str, value: str) -> None:
        self._integrity[pack_id] = value
        record = self._scan.records.get(pack_id)
        if record is not None:
            record.integrity = value

    # ------------------------------------------------------------------ nhật ký
    def _emit(self, event: str, detail: str, value_ms: float | None = None) -> None:
        if self._events is None:
            return
        self._events.emit("pack", event, detail=detail[: self._c.detail_max_chars], value_ms=value_ms)

    # ------------------------------------------------------------------ liệt kê, giấy phép
    def list_installed(self) -> list[InstalledPack]:
        with self._lock:
            return [self._installed(r) for _, r in sorted(self._scan.records.items())]

    @staticmethod
    def _installed(record: _Record) -> InstalledPack:
        m = record.manifest
        return InstalledPack(
            pack_id=m.pack_id, version=m.version, kind=m.kind, languages=m.languages, directions=m.directions,
            engine_type=m.engine_type, min_tier=m.min_tier, size_bytes=record.size_bytes,
            integrity=record.integrity, license_name=m.license.name, bundled=False,
        )

    def list_licenses(self) -> list[LicenseEntry]:
        with self._lock:
            entries = []
            limit = self._c.max_license_text_kb * 1024
            for pack_id, record in sorted(self._scan.records.items()):
                m = record.manifest
                try:
                    path = os.path.join(self._c.packs_dir, pack_id, *m.license.license_text_file.split("/"))
                    raw = self._files.read_bytes(path, limit + 1)
                    text = raw[:limit].decode("utf-8", errors="replace")
                    if len(raw) > limit:
                        text += "\n" + self._c.truncated_marker
                except OSError:
                    text = ""
                entries.append(LicenseEntry(
                    pack_id=pack_id, component_name=pack_id, license_name=m.license.name,
                    attribution_text=m.license.attribution_text, license_text=text,
                    upstream_url=m.license.upstream_url,
                ))
            return entries

    # ------------------------------------------------------------------ kiểm lại
    def verify_installed(self) -> list[PackCheckReport]:
        with self._lock:
            self._refresh()
            reports: dict[str, PackCheckReport] = {}
            for name, reason in self._scan.broken.items():
                reports[name] = PackCheckReport(name, False, 0, (), reason)
            for pack_id, record in self._scan.records.items():
                failed = [f.path for f in record.manifest.files if not self._file_matches(pack_id, f)]
                ok = not failed
                self._set_integrity(pack_id, INTEGRITY_OK if ok else INTEGRITY_FAILED)
                reports[pack_id] = PackCheckReport(
                    pack_id, ok, len(record.manifest.files), tuple(failed),
                    None if ok else f"{len(failed)} file(s) failed verification",
                )
            ordered = [reports[k] for k in sorted(reports)]
            for report in ordered:
                self._emit("pack_verified", f"{report.pack_id} {'ok' if report.ok else 'failed'}")
            return ordered

    def _file_matches(self, pack_id: str, f: PackFile) -> bool:
        path = os.path.join(self._c.packs_dir, pack_id, *f.path.split("/"))
        try:
            sha, size = self._files.hash_file(path, self._c.chunk_bytes)
        except OSError:
            return False
        return sha == f.sha256 and size == f.size_bytes

    # ------------------------------------------------------------------ gỡ
    def remove_pack(self, pack_id: str) -> None:
        with self._lock:
            target = os.path.join(self._c.packs_dir, pack_id)
            if not self._files.is_dir(target):
                raise PackNotFoundError("pack is not installed", pack_id)
            self._refuse_if_in_use(pack_id)
            gone = os.path.join(self._staging, f"{pack_id}.{self._clock.new_id()}{self._c.removed_suffix}")
            self._files.make_dirs(self._staging)
            self._rename(target, gone)
            self._discard(gone)
            self._integrity.pop(pack_id, None)
            self._refresh()
            self._emit("pack_removed", pack_id)

    def _refuse_if_in_use(self, pack_id: str) -> None:
        """409 ERR_CONFLICT nếu phiên (hay lần hiệu chuẩn) đang chạy dùng gói này; hỏi ngay lúc đó, không đổi gì trên đĩa.
        Lối vào lỗi hay nhãn khác 200 là lỗi nội bộ (500), không đoán là 'không dùng'."""
        label, body = self._packs_in_use()
        if label != 200 or not isinstance(body, dict) or not isinstance(body.get("pack_ids"), list):
            raise RuntimeError(f"packs_in_use returned {label}")
        if pack_id in body["pack_ids"]:
            raise PackConflictError("pack in use by the running session", pack_id)

    # ------------------------------------------------------------------ nhập
    def import_archive(self, archive_path: str) -> PackImportResult:
        with self._lock:
            return self._import_with_events(archive_path)

    def import_upload(self, content: bytes) -> PackImportResult:
        with self._lock:
            self._files.make_dirs(self._staging)
            temp = os.path.join(self._staging, self._clock.new_id() + self._c.upload_temp_suffix)
            try:
                self._files.write_bytes(temp, content)
                return self._import_with_events(temp)
            finally:
                try:
                    if self._files.exists(temp):
                        self._files.remove_file(temp)
                except OSError:
                    pass

    def _import_with_events(self, archive_path: str) -> PackImportResult:
        start = self._clock.mono_ms()
        attempt = _Attempt()
        try:
            result = self._import(archive_path, attempt)
        except PackError as exc:
            suffix = f" {attempt.pack_id}" if attempt.pack_id else ""
            self._emit("pack_rejected", f"{exc.code}{suffix}")
            raise
        self._emit("pack_imported", f"{result.pack_id}@{result.version}", self._clock.mono_ms() - start)
        return result

    def _import(self, archive_path: str, attempt: _Attempt) -> PackImportResult:
        if not self._files.is_file(archive_path):
            raise PackNotFoundError("archive file not found", os.path.basename(archive_path) or None)
        staged = os.path.join(self._staging, self._clock.new_id())
        try:
            try:
                with self._opener.open(archive_path) as source:
                    entries = source.entries()
                    root = self._check_entries(entries)
                    manifest, manifest_bytes = self._read_manifest(source, entries, root)
                    attempt.pack_id = manifest.pack_id
                    self._refuse_if_in_use(manifest.pack_id)
                    self._check_manifest_against_engine(manifest)
                    if root != f"{manifest.pack_id}-{manifest.version}":
                        raise PackInvalidError("root directory name does not match pack_id and version", root)
                    self._check_file_set(manifest, root, {e.name for e in entries if not e.is_dir})
                    self._files.make_dirs(staged)
                    self._extract(source, entries, root, manifest, manifest_bytes, staged)
            except BadArchiveError as exc:
                raise PackInvalidError("archive cannot be read as a zip", str(exc)) from exc
            return self._install(manifest, staged)
        finally:
            try:
                self._files.remove_tree(staged)
            except OSError:
                pass

    def _check_entries(self, entries: list[ZipEntryInfo]) -> str:
        if not entries:
            raise PackInvalidError("archive is empty")
        if len(entries) > self._c.max_entries:
            raise PackInvalidError("archive has too many entries", str(len(entries)))
        roots: set[str] = set()
        seen: set[str] = set()
        for entry in entries:
            name = entry.name
            if entry.encrypted:
                raise PackInvalidError("archive has an encrypted entry", name)
            if entry.is_symlink:
                raise PackInvalidError("archive has a symbolic link", name)
            if entry.is_dir and entry.file_size > 0:
                raise PackInvalidError("archive has a directory entry with data", name)
            path = name[:-1] if entry.is_dir else name  # mục thư mục: kiểm tên bỏ dấu '/' cuối như mọi đường dẫn
            self._validator.check_relative_path(path, "zip entry")
            if path.casefold() in seen:
                raise PackInvalidError("archive has duplicate entry names", name)
            seen.add(path.casefold())
            parts = path.split("/")
            if len(parts) < 2 and not entry.is_dir:
                raise PackInvalidError("entry is outside the single root directory", name)
            roots.add(parts[0])
        if len(roots) != 1:
            raise PackInvalidError("archive must have exactly one root directory", f"{len(roots)} roots")
        return roots.pop()

    def _read_manifest(self, source, entries: list[ZipEntryInfo], root: str) -> tuple[PackManifest, bytes]:
        name = f"{root}/{self._c.manifest_name}"
        if name not in {e.name for e in entries}:
            raise PackInvalidError("manifest.json is missing from the root directory", root)
        data = bytearray()
        for chunk in source.read_chunks(name, self._c.chunk_bytes):
            data += chunk
            if len(data) > self._max_manifest:
                raise PackInvalidError("manifest is too large")
        return self._validator.validate(self._parse_json(bytes(data))), bytes(data)

    def _check_manifest_against_engine(self, manifest: PackManifest) -> None:
        if _engine_too_old(manifest.min_engine_version, self._c.engine_version):
            raise PackInvalidError("engine is older than min_engine_version", manifest.min_engine_version)

    def _check_file_set(self, manifest: PackManifest, root: str, names: set[str]) -> None:
        listed = {f.path for f in manifest.files}
        required = [manifest.license.license_text_file]
        if manifest.glossary_file is not None:
            required.append(manifest.glossary_file)
        for path in required:
            if path not in listed:
                raise PackInvalidError("license or glossary file is not listed in files", path)
        prefix = root + "/"
        in_zip = {n[len(prefix):] for n in names} - {self._c.manifest_name}
        if in_zip != listed:
            missing = sorted(listed - in_zip)
            extra = sorted(in_zip - listed)
            raise PackInvalidError("archive files differ from manifest files", f"missing={missing} extra={extra}")

    def _extract(self, source, entries: list[ZipEntryInfo], root: str, manifest: PackManifest,
                 manifest_bytes: bytes, staged: str) -> None:
        compressed = {e.name: e.compress_size for e in entries}
        total = len(manifest_bytes)
        for f in manifest.files:
            member = f"{root}/{f.path}"
            dest = os.path.join(staged, *f.path.split("/"))
            self._files.make_dirs(os.path.dirname(dest))
            with self._files.open_writer(dest) as writer:
                for chunk in source.read_chunks(member, self._c.chunk_bytes):
                    total += len(chunk)
                    if writer.size + len(chunk) > self._max_file:
                        raise PackInvalidError("file is larger than the allowed size", f.path)
                    if total > self._max_total:
                        raise PackInvalidError("archive is larger than the allowed size")
                    writer.write(chunk)
            ratio_limit = self._c.max_compression_ratio * max(compressed[member], 1)
            if writer.size > self._c.ratio_check_min_bytes and writer.size > ratio_limit:
                raise PackInvalidError("compression ratio is not plausible", f.path)
            if writer.size != f.size_bytes:
                raise PackInvalidError("file size differs from manifest", f.path)
            if writer.sha256 != f.sha256:
                raise PackInvalidError("SHA-256 differs from manifest", f.path)
        self._files.write_bytes(os.path.join(staged, self._c.manifest_name), manifest_bytes)

    def _install(self, manifest: PackManifest, staged: str) -> PackImportResult:
        self._refuse_if_in_use(manifest.pack_id)  # lần hỏi cuối, ngay trước khi đổi tên thư mục (giải nén có thể mất lâu)
        target = os.path.join(self._c.packs_dir, manifest.pack_id)
        previous = self._scan.records.get(manifest.pack_id)
        replaced_version = previous.manifest.version if previous else None
        old = None
        if self._files.exists(target):
            if replaced_version is None:
                replaced_version = self._broken_version(target)
            old = os.path.join(self._staging, f"{manifest.pack_id}.{self._clock.new_id()}{self._c.old_suffix}")
            self._rename(target, old)
        try:
            self._rename(staged, target)
        except OSError:
            if old is not None:
                self._rename(old, target)
            raise
        if old is not None:
            try:
                self._files.remove_tree(old)
            except OSError:
                pass
        self._set_integrity(manifest.pack_id, INTEGRITY_OK)
        self._refresh()
        return PackImportResult(manifest.pack_id, manifest.version, replaced_version, len(manifest.files))

    def _broken_version(self, target: str) -> str | None:
        try:
            raw = self._files.read_bytes(os.path.join(target, self._c.manifest_name), self._max_manifest + 1)
            version = self._parse_json(raw).get("version")
        except (OSError, PackError, AttributeError):
            return None
        return version if isinstance(version, str) else None

    def _rename(self, source: str, target: str) -> None:
        for attempt in range(self._c.rename_retries):
            try:
                self._files.rename_dir(source, target)
                return
            except OSError:
                if attempt == self._c.rename_retries - 1:
                    raise
                self._clock.sleep_ms(self._c.rename_retry_ms)

    # ------------------------------------------------------------------ ngôn ngữ dùng được (v2.0.0)
    def get_language_support(self) -> LanguageSupport:
        """Ngôn ngữ chọn được ở trang Mở phiên, suy ra từ manifest của gói ĐÃ CÀI và dùng được (cùng luật loại trừ với resolve_route).

        speech_languages: ngôn ngữ của gói nhận dạng dùng được, khi có ít nhất một gói lọc tiếng nói dùng được (nếu không, resolve_route cũng 404).
        reachable: mọi (nguồn, đích) khác nhau, nguồn thuộc speech_languages, mà resolve_route sẽ trả đường dịch (trực tiếp hoặc qua tiếng Anh).
        Cặp trùng ngôn ngữ (chỉ phụ đề) luôn dùng được nên không liệt kê. Không ghi cứng ngôn ngữ nào (quy ước 5)."""
        with self._lock:
            usable, excluded = self._candidates()
            if not any(m.kind == KIND_VAD for m in usable):
                return LanguageSupport((), ())
            speech = sorted({lang for m in usable if m.kind == KIND_ASR for lang in m.languages})
            mt_languages = sorted({lang for m in usable if m.kind == KIND_MT for d in m.directions for lang in (d.source_lang, d.target_lang)})
            reachable = []
            for source in speech:
                for target in mt_languages:
                    if source == target:
                        continue
                    try:
                        self._mt_hops(usable, excluded, source, target)
                    except (PackMissingError, PackInvalidError):
                        continue
                    reachable.append(Direction(source, target))
            return LanguageSupport(tuple(speech), tuple(reachable))

    # ------------------------------------------------------------------ chọn đường dịch
    def resolve_route(self, source_lang: str, target_lang: str) -> PackRoute:
        with self._lock:
            usable, excluded = self._candidates()
            vad = self._pick(usable, excluded, KIND_VAD, lambda m: True, "vad pack")
            asr = self._pick(usable, excluded, KIND_ASR, lambda m: source_lang in m.languages,
                             f"asr pack for {source_lang}")
            hops, pivot_used = self._mt_hops(usable, excluded, source_lang, target_lang)
            # punct_pack (2.6.0): gói punct dùng được có source_lang trong languages, chọn theo cùng luật _order như mọi vai
            # (min_tier thấp hơn, rồi pack_id, rồi version cao hơn). Không có (hoặc bị loại) thì null: gói punct là tùy chọn, không bao giờ làm route lỗi.
            punct = self._order([m for m in usable if m.kind == KIND_PUNCT and source_lang in m.languages])
            return PackRoute(Direction(source_lang, target_lang), pivot_used, self._runtime(vad),
                             self._runtime(asr), self._runtime(punct[0]) if punct else None, tuple(hops))

    def _candidates(self):
        usable: list[PackManifest] = []
        excluded: list[tuple[PackManifest, str]] = []
        for _, record in sorted(self._scan.records.items()):
            m = record.manifest
            if record.integrity == INTEGRITY_FAILED:
                excluded.append((m, "integrity failed"))
            elif _engine_too_old(m.min_engine_version, self._c.engine_version):
                excluded.append((m, "engine is older than min_engine_version"))
            else:
                usable.append(m)
        return usable, excluded

    def _order(self, packs: list[PackManifest]) -> list[PackManifest]:
        ranked = sorted(packs, key=lambda m: _pack_version_key(m.version), reverse=True)
        return sorted(ranked, key=lambda m: (self._c.tier_order.index(m.min_tier), m.pack_id))

    def _pick(self, usable, excluded, kind, accepts, role: str) -> PackManifest:
        found = self._order([m for m in usable if m.kind == kind and accepts(m)])
        if found:
            return found[0]
        self._raise_missing([(m, why) for m, why in excluded if m.kind == kind and accepts(m)], role)

    @staticmethod
    def _raise_missing(rejected: list, role: str):
        if rejected:
            listing = ", ".join(f"{m.pack_id} ({why})" for m, why in rejected)
            raise PackInvalidError(f"no usable {role}", listing)
        raise PackMissingError(f"no {role}", role)

    def _mt_hops(self, usable, excluded, source: str, target: str):
        if source == target:
            return [], False
        pivot = self._c.pivot_language

        def has(m: PackManifest, a: str, b: str) -> bool:
            return Direction(a, b) in m.directions

        def best(a: str, b: str) -> PackManifest | None:
            found = self._order([m for m in usable if m.kind == KIND_MT and has(m, a, b)])
            return found[0] if found else None

        direct = best(source, target)
        if direct is not None:
            return [RouteHop(Direction(source, target), self._runtime(direct))], False
        pivotable = source != pivot and target != pivot
        if pivotable:
            first, second = best(source, pivot), best(pivot, target)
            if first is not None and second is not None:
                return [RouteHop(Direction(source, pivot), self._runtime(first)),
                        RouteHop(Direction(pivot, target), self._runtime(second))], True
        pairs = [(source, target)] + ([(source, pivot), (pivot, target)] if pivotable else [])
        rejected = [(m, why) for m, why in excluded if m.kind == KIND_MT and any(has(m, a, b) for a, b in pairs)]
        self._raise_missing(rejected, f"mt route {source}->{target}")

    def _runtime(self, m: PackManifest) -> PackRuntimeInfo:
        glossary = None
        if m.glossary_file is not None:
            glossary = absolute_path(self._c.packs_dir, m.pack_id, *m.glossary_file.split("/"))
        return PackRuntimeInfo(
            pack_id=m.pack_id, version=m.version, kind=m.kind, engine_type=m.engine_type,
            directions=m.directions, languages=m.languages, commit_mode=m.commit_mode,
            needs_punctuation=m.needs_punctuation, recommended_threads=m.recommended_threads,
            files_dir=absolute_path(self._c.packs_dir, m.pack_id), glossary_file=glossary,
        )
