# ===WCA-CHECKPOINT-START===
# workflow: main
# clause: clause_b_engine
# component: main
# last_updated_by: coding-agent@2026-10-23#002
# last_updated_at: 2026-10-23T10:15:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Chế độ cli in đúng một dòng error_body và mã thoát đúng; module cấm bị từ chối; web/desktop thoát 1.
#     how: >
#       engine\.venv\Scripts\python engine\main.py --mode cli --data-root <tạm>  (không lệnh con, và
#       import-pack); thêm thư mục tạm chứa torch\__init__.py vào PYTHONPATH; không --mode.
#     result: >
#       {"code":"ERR_VALIDATION","message":"missing subcommand","details":null} exit 2;
#       {"code":"ERR_VALIDATION","message":"unknown subcommand: import-pack","details":null} exit 2;
#       {"code":"ERR_INTERNAL","message":"forbidden module importable: torch","details":null} exit 1;
#       không --mode: stdout rỗng, exit 1.
#     recorded_at: 2026-10-22T16:10:00+07:00
#
# NOTES:
#   - content: >
#       Đăng ký lệnh con cli: thêm vào CLI_COMMANDS (từ điển tên lệnh -> hàm) ngay dưới định nghĩa nó. Hàm
#       nhận (args: list[str], context: EngineContext) và trả (nhãn: int, thân: dict); nhãn là nhãn kết quả
#       của api_contract (200, 400...), thân là đối tượng kiểu được ref hoặc error_body. Main in thân bằng
#       đúng một lần gọi print_result và thoát bằng cli_exit_codes[nhãn]. Hàm lệnh con không tự print.
#       Bảng hiện có import-pack (E-002); replay thuộc E-006.
#     written_at: 2026-10-22
#   - content: >
#       Nhận event_log: Main tạo một đối tượng duy nhất (prepare_runtime) và trao qua EngineContext.event_log
#       cho Adapters/Services của workflow cần nó (hợp đồng: consumed_by). Workflow không import mã của
#       prepare_runtime. Mở rộng environment_config: thêm khóa vào configs/engine.toml, thêm trường vào
#       EngineConfig và build_config; cổng, token, origin phát triển thuộc E-007.
#     written_at: 2026-10-22
#   - content: >
#       Thứ tự thực tế: đọc engine.toml TRƯỚC khi phân tích tham số (cần bảng mã thoát và danh sách module
#       cấm để báo lỗi tham số ở chế độ cli); sau đó phân tích tham số, kiểm cấm module, rồi mới đọc
#       shared_values.toml và ráp nối. Lỗi phân tích tham số ở chế độ cli (--mode cli) -> ERR_VALIDATION,
#       mã thoát 2. stdout của chế độ cli chỉ có một dòng JSON ASCII (ensure_ascii) để không phụ thuộc
#       bảng mã của bảng điều khiển; thông báo người đọc ra stderr (đã reconfigure UTF-8).
#     written_at: 2026-10-22
#   - content: >
#       import-pack (E-002): Main chỉ ánh xạ đối số (--input <json> hoặc --archive_path <đường dẫn>, loại trừ
#       nhau; cả hai hay không cái nào, hoặc tệp JSON không đọc được/không phải đối tượng -> nhãn 400) thành
#       import_order rồi gọi ManagePacksRouter.import_pack_cli; mọi kiểm tra còn lại ở Routers. Workflow
#       manage_packs được ráp theo ngày giờ gọi lệnh (lazy import) với EngineConfig.packs_dir, engine_version và
#       event_log của Main. Chưa ráp capture_audio và inspect_audio_input (E-003, thuộc E-004/E-006).
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import tomllib
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ENGINE_DIR = Path(__file__).resolve().parent
ENGINE_TOML = ENGINE_DIR / "configs" / "engine.toml"
SHARED_VALUES_TOML = ENGINE_DIR / "configs" / "shared_values.toml"
PREPARE_RUNTIME_TOML = ENGINE_DIR / "workflows" / "prepare_runtime" / "configs.toml"
MANAGE_PACKS_TOML = ENGINE_DIR / "workflows" / "manage_packs" / "configs.toml"

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_INTERNAL = 500
ERR_VALIDATION = "ERR_VALIDATION"
MODES = ("cli", "web", "desktop")
DEFAULT_MODE = "web"
NOT_AVAILABLE_MESSAGES = {
    "web": "chế độ web chưa có ở bản này (E-007)",
    "desktop": "chế độ desktop chưa có ở bản này (E-010)",
}


@dataclass(frozen=True)
class EngineConfig:
    data_root: str
    log_dir: str
    log_max_total_mb: int
    packs_dir: str
    profile_file: str
    settings_file: str
    glossary_file: str
    exports_dir: str
    engine_version: str
    app_version: str
    calibration_clips_dir: str


@dataclass(frozen=True)
class EngineContext:
    config: EngineConfig
    event_log: object


CliHandler = Callable[[list[str], EngineContext], tuple[int, dict]]
CLI_COMMANDS: dict[str, CliHandler] = {}


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        raise UsageError(message)


def read_toml(path: Path) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = _Parser(prog="engine", add_help=False, allow_abbrev=False)
    parser.add_argument("--mode", choices=MODES, default=DEFAULT_MODE)
    parser.add_argument("--data-root", dest="data_root", default=None)
    parser.add_argument("command", nargs="?", default=None)
    args, extras = parser.parse_known_args(argv)
    args.rest = extras
    return args


def peek_mode(argv: list[str]) -> str:
    for i, token in enumerate(argv):
        if token == "--mode" and i + 1 < len(argv):
            return argv[i + 1]
        if token.startswith("--mode="):
            return token.split("=", 1)[1]
    return DEFAULT_MODE


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def print_result(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=True, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def find_forbidden_modules(names: list[str]) -> list[str]:
    found = []
    for name in names:
        try:
            if name in sys.modules or importlib.util.find_spec(name) is not None:
                found.append(name)
        except (ImportError, ValueError):
            found.append(name)
    return found


def build_config(engine_toml: dict, data_root_override: str | None) -> EngineConfig:
    env = engine_toml["environment_config"]
    paths = env["paths"]
    if data_root_override is not None:
        data_root = Path(data_root_override).expanduser().absolute()
    else:
        base = os.environ.get(env["data_root_env_var"])
        if not base:
            raise RuntimeError(f"no --data-root and environment variable {env['data_root_env_var']} is not set")
        data_root = Path(base) / env["data_root_subdir"]
    return EngineConfig(
        data_root=str(data_root),
        log_dir=str(data_root / paths["log_dir"]),
        log_max_total_mb=env["log_max_total_mb"],
        packs_dir=str(data_root / paths["packs_dir"]),
        profile_file=str(data_root / paths["profile_file"]),
        settings_file=str(data_root / paths["settings_file"]),
        glossary_file=str(data_root / paths["glossary_file"]),
        exports_dir=str(data_root / paths["exports_dir"]),
        engine_version=env["engine_version"],
        app_version=env["app_version"],
        calibration_clips_dir=str(ENGINE_DIR / paths["calibration_clips_dir"]),
    )


def build_event_log(config: EngineConfig):
    from workflows.prepare_runtime.adapters import LogFiles, SystemClock
    from workflows.prepare_runtime.entities import PrepareRuntimeConfig
    from workflows.prepare_runtime.services import PrepareRuntimeService

    shared = read_toml(SHARED_VALUES_TOML)
    runtime_config = PrepareRuntimeConfig(
        log_dir=config.log_dir,
        log_max_total_mb=config.log_max_total_mb,
        log_schema_version=shared["log_schema_version"],
        log_event_names={stage: tuple(names) for stage, names in shared["log_event_names"].items()},
        **read_toml(PREPARE_RUNTIME_TOML),
    )
    return PrepareRuntimeService(runtime_config, LogFiles(), SystemClock()).prepare()


def build_manage_packs_router(context: EngineContext):
    from workflows.manage_packs.adapters import PackFiles, SystemClock, ZipOpener
    from workflows.manage_packs.entities import ManagePacksConfig
    from workflows.manage_packs.routers import ManagePacksRouter
    from workflows.manage_packs.services import ManagePacksService

    config = ManagePacksConfig.from_toml(
        context.config.packs_dir, context.config.engine_version, read_toml(MANAGE_PACKS_TOML)
    )
    service = ManagePacksService(config, PackFiles(), ZipOpener(), SystemClock(), context.event_log)
    return ManagePacksRouter(service, config)


def parse_import_pack_args(args: list[str]) -> dict:
    parser = _Parser(prog="engine import-pack", add_help=False, allow_abbrev=False)
    parser.add_argument("--input", dest="input_path", default=None)
    parser.add_argument("--archive_path", dest="archive_path", default=None)
    parsed = parser.parse_args(args)
    if (parsed.input_path is None) == (parsed.archive_path is None):
        raise UsageError("give exactly one of --input and --archive_path")
    if parsed.archive_path is not None:
        return {"archive_path": parsed.archive_path}
    try:
        with open(parsed.input_path, encoding="utf-8-sig") as handle:
            order = json.load(handle)
    except (OSError, ValueError) as exc:
        raise UsageError(f"--input cannot be read as JSON: {type(exc).__name__}") from exc
    if not isinstance(order, dict):
        raise UsageError("--input must contain a JSON object")
    return order


def import_pack_command(args: list[str], context: EngineContext) -> tuple[int, dict]:
    try:
        order = parse_import_pack_args(args)
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return build_manage_packs_router(context).import_pack_cli(order)


CLI_COMMANDS["import-pack"] = import_pack_command


def run(argv: list[str]) -> int:
    exit_codes: dict[str, int] = {}
    cli = peek_mode(argv) == "cli"
    event_log = None

    def fail(label: int, code: str, message: str) -> int:
        if cli:
            print_result(error_body(code, message))
        else:
            sys.stderr.write(f"{code}: {message}\n")
        return exit_codes.get(str(label), 1)

    try:
        engine_toml = read_toml(ENGINE_TOML)
        exit_codes = {str(k): v for k, v in engine_toml["cli_exit_codes"].items()}
        try:
            args = parse_args(argv)
        except UsageError as exc:
            return fail(LABEL_VALIDATION, "ERR_VALIDATION", str(exc))
        cli = args.mode == "cli"

        forbidden = find_forbidden_modules(engine_toml["runtime_guard"]["forbidden_modules"])
        if forbidden:
            return fail(LABEL_INTERNAL, "ERR_INTERNAL", "forbidden module importable: " + ", ".join(forbidden))

        config = build_config(engine_toml, args.data_root)
        Path(config.data_root).mkdir(parents=True, exist_ok=True)
        Path(config.log_dir).mkdir(parents=True, exist_ok=True)
        event_log = build_event_log(config)
        context = EngineContext(config=config, event_log=event_log)

        if args.mode != "cli":
            sys.stderr.write(NOT_AVAILABLE_MESSAGES[args.mode] + "\n")
            return exit_codes[str(LABEL_INTERNAL)]
        if args.command is None:
            return fail(LABEL_VALIDATION, "ERR_VALIDATION", "missing subcommand")
        handler = CLI_COMMANDS.get(args.command)
        if handler is None:
            return fail(LABEL_VALIDATION, "ERR_VALIDATION", f"unknown subcommand: {args.command}")
        label, body = handler(args.rest, context)
        print_result(body)
        return exit_codes[str(label)]
    except KeyboardInterrupt:
        return fail(LABEL_INTERNAL, "ERR_INTERNAL", "interrupted")
    except Exception as exc:
        traceback.print_exc(file=sys.stderr)
        return fail(LABEL_INTERNAL, "ERR_INTERNAL", f"{type(exc).__name__}: {exc}")
    finally:
        if event_log is not None:
            event_log.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(run(sys.argv[1:]))
