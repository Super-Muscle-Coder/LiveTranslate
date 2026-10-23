# ===WCA-CHECKPOINT-START===
# workflow: main
# clause: clause_c_bench
# component: main
# last_updated_by: coding-agent@2026-10-23#001
# last_updated_at: 2026-10-23T13:50:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Không lệnh con và lệnh lạ in đúng một dòng error_body ERR_VALIDATION, mã thoát 2; import main không nạp torch.
#     how: >
#       bench\.venv\Scripts\python bench\main.py  (không đối số) và  ... bench\main.py frobnicate; rồi
#       bench\.venv\Scripts\python -I -c "import sys; sys.path.insert(0, 'bench'); import main; print('torch' in sys.modules)".
#     result: >
#       {"code":"ERR_VALIDATION","message":"missing subcommand","details":null} exit 2;
#       {"code":"ERR_VALIDATION","message":"unknown subcommand: frobnicate","details":null} exit 2; in ra False.
#     recorded_at: 2026-10-23T13:55:00+07:00
#
# NOTES:
#   - content: >
#       Khuôn lệnh con giống engine\main.py: thêm lệnh vào CLI_COMMANDS ngay dưới hàm của nó; hàm nhận
#       (args, BenchContext) và trả (nhãn, thân); Main in thân bằng đúng một print_result (JSON ASCII một dòng) và
#       thoát theo cli_exit_codes của bench.toml. Bench không có --mode và --data-root. Lệnh hiện có: build-pack
#       (--input <tệp.json>, chưa làm cờ --<trường> vì plan để tùy chọn). run, score, summarize, validate-dataset thuộc
#       các phiên sau.
#     written_at: 2026-10-23
#   - content: >
#       Ráp nối build_pack làm lười trong build_pack_command (nhập trong hàm): đọc shared_values.toml (bố cục gói) và
#       workflows/build_pack/configs.toml ở Main, trao BuildPackConfig, Adapters và Ct2Converter(sys.executable, thư
#       mục bench) cho Services. Bench venv tách khỏi engine; torch chỉ nằm trong tiến trình con của Ct2Converter.
#       environment_config của bench chưa có giá trị (engine_executable thuộc B-002).
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import argparse
import json
import sys
import tomllib
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

BENCH_DIR = Path(__file__).resolve().parent
BENCH_TOML = BENCH_DIR / "configs" / "bench.toml"
SHARED_VALUES_TOML = BENCH_DIR / "configs" / "shared_values.toml"
BUILD_PACK_TOML = BENCH_DIR / "workflows" / "build_pack" / "configs.toml"

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_INTERNAL = 500
ERR_VALIDATION = "ERR_VALIDATION"
ERR_INTERNAL = "ERR_INTERNAL"


@dataclass(frozen=True)
class BenchContext:
    """Những gì Main trao cho mọi lệnh con. Chưa có giá trị environment_config nào ở B-001."""

    bench_dir: Path


CliHandler = Callable[[list[str], BenchContext], tuple[int, dict]]
CLI_COMMANDS: dict[str, CliHandler] = {}


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        raise UsageError(message)


def read_toml(path: Path) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def print_result(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=True, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = _Parser(prog="bench", add_help=False, allow_abbrev=False)
    parser.add_argument("command", nargs="?", default=None)
    args, extras = parser.parse_known_args(argv)
    args.rest = extras
    return args


def build_pack_router(context: BenchContext):
    from workflows.build_pack.adapters import BuildFiles, Ct2Converter, ZipArchiver, ZipInspector
    from workflows.build_pack.entities import BuildPackConfig
    from workflows.build_pack.routers import BuildPackRouter
    from workflows.build_pack.services import BuildPackService

    layouts = read_toml(SHARED_VALUES_TOML)["pack_file_layouts"]
    config = BuildPackConfig.from_toml(read_toml(BUILD_PACK_TOML), layouts)
    service = BuildPackService(
        config, BuildFiles(), ZipArchiver(), ZipInspector(), Ct2Converter(sys.executable, str(context.bench_dir))
    )
    return BuildPackRouter(service, config)


def parse_build_pack_args(args: list[str]) -> dict:
    parser = _Parser(prog="bench build-pack", add_help=False, allow_abbrev=False)
    parser.add_argument("--input", dest="input_path", required=True)
    parsed = parser.parse_args(args)
    try:
        with open(parsed.input_path, encoding="utf-8-sig") as handle:
            order = json.load(handle)
    except (OSError, ValueError) as exc:
        raise UsageError(f"--input cannot be read as JSON: {type(exc).__name__}") from exc
    if not isinstance(order, dict):
        raise UsageError("--input must contain a JSON object")
    return order


def build_pack_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    try:
        order = parse_build_pack_args(args)
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return build_pack_router(context).build_cli(order)


CLI_COMMANDS["build-pack"] = build_pack_command


def run(argv: list[str]) -> int:
    exit_codes: dict[str, int] = {}

    def fail(label: int, code: str, message: str) -> int:
        print_result(error_body(code, message))
        return exit_codes.get(str(label), 1)

    try:
        bench_toml = read_toml(BENCH_TOML)
        exit_codes = {str(k): v for k, v in bench_toml["cli_exit_codes"].items()}
        try:
            args = parse_args(argv)
        except UsageError as exc:
            return fail(LABEL_VALIDATION, ERR_VALIDATION, str(exc))
        if args.command is None:
            return fail(LABEL_VALIDATION, ERR_VALIDATION, "missing subcommand")
        handler = CLI_COMMANDS.get(args.command)
        if handler is None:
            return fail(LABEL_VALIDATION, ERR_VALIDATION, f"unknown subcommand: {args.command}")
        label, body = handler(args.rest, BenchContext(bench_dir=BENCH_DIR))
        print_result(body)
        return exit_codes[str(label)]
    except KeyboardInterrupt:
        return fail(LABEL_INTERNAL, ERR_INTERNAL, "interrupted")
    except Exception as exc:
        traceback.print_exc(file=sys.stderr)
        return fail(LABEL_INTERNAL, ERR_INTERNAL, f"{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(run(sys.argv[1:]))
