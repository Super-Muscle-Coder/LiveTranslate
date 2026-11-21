# ===WCA-CHECKPOINT-START===
# workflow: main
# clause: clause_c_bench
# component: main
# last_updated_by: coding-agent@2026-11-20#C-004
# last_updated_at: 2026-11-20T11:40:00+07:00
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
#   - claim: >
#       Lệnh summarize ráp score_run + summarize_runs và chạy được từ Main với COMET thật (dữ liệu TEST synthetic_run_*, không phải số đo).
#     how: >
#       Dựng ba thư mục synthetic_run_* (một nền, hai cấu hình) bằng tests/summarize_runs/su_support.py trong thư mục tạm, rồi
#       bench\.venv\Scripts\python bench\main.py summarize --input <order.json> (bootstrap_rounds 1000).
#     result: >
#       Mã thoát 0, một dòng JSON findings_report: comparison_count 2, hai suggestions (khâu asr chọn config-better ở bước 3; khâu mt
#       chọn config-base ở bước 3), báo cáo findings_20261023T114820.md 61 dòng; mất khoảng 74 giây (ba lần nạp COMET).
#     recorded_at: 2026-10-23T18:50:00+07:00
#
# NOTES:
#   - content: >
#       Khuôn lệnh con giống engine\main.py: thêm lệnh vào CLI_COMMANDS ngay dưới hàm của nó; hàm nhận
#       (args, BenchContext) và trả (nhãn, thân); Main in thân bằng đúng một print_result (JSON ASCII một dòng) và
#       thoát theo cli_exit_codes của bench.toml. Bench không có --mode và --data-root. Lệnh hiện có: build-pack
#       (--input <tệp.json>, chưa làm cờ --<trường> vì plan để tùy chọn). summarize thêm ở B-003 (ghi chú dưới); score_run chỉ là điểm in-process, không có lệnh con.
#     written_at: 2026-10-23
#   - content: >
#       Ráp nối build_pack làm lười trong build_pack_command (nhập trong hàm): đọc shared_values.toml (bố cục gói) và
#       workflows/build_pack/configs.toml ở Main, trao BuildPackConfig, Adapters và Ct2Converter(sys.executable, thư
#       mục bench) cho Services. Bench venv tách khỏi engine; torch chỉ nằm trong tiến trình con của Ct2Converter.
#     written_at: 2026-10-23
#   - content: >
#       B-002 thêm hai lệnh con, cùng khuôn (--input <tệp.json>, một dòng JSON ra stdout): validate-dataset (dataset_check_order
#       -> dataset_report) và run (replay_order -> list[run_manifest]). environment_config có engine_executable
#       (bench.toml): Main tách bằng shlex(posix=False) và đổi phần tử trỏ tới tệp có thật dưới gốc kho thành đường dẫn
#       đầy đủ (engine_command); Services thêm `--mode cli` (engine_mode ở configs của run_replay), Main không chèn.
#       Ráp nối làm lười trong hàm của từng lệnh; numpy/soxr/psutil chỉ nạp trong Adapters khi dùng.
#     written_at: 2026-10-23
#   - content: >
#       B-003 thêm lệnh con summarize (--input <summary_order.json> -> findings_report). Ráp nối: run_replay_router(context).read_run
#       (callable in-process của run_replay) được trao cho RunSource của score_run; ScoreCaller của summarize_runs nhận
#       score_run_router(...).score_in_process. Hai workflow không import nhau. Main đọc workflows/score_run/configs.toml cùng thư
#       mục number_words/*.toml (bảng đọc số theo ngôn ngữ, là dữ liệu) và workflows/summarize_runs/configs.toml. environment_config
#       thêm comet_python (tương đối so với gốc kho) và comet_model_dir (thư mục có wmt22-comet-da\ và xlm-roberta-large\); COMET
#       chạy bằng venv riêng bench\comet\.venv trong tiến trình con, chỉ CPU, offline. Importing main vẫn không nạp torch, comet,
#       jiwer hay sacrebleu (test).
#     written_at: 2026-10-23
#   - content: >
#       B-004 thêm lệnh con run-ui (--input <replay_order>) cùng khuôn với run: run_replay_router(context, with_browser=True) ráp BrowserFactory từ bảng [web] của workflows/run_replay/configs.toml (kênh, headless, khung, thời hạn, tên tiến trình trình duyệt) và trao cho Services; lệnh run không có BrowserFactory. playwright chỉ nạp lười trong BrowserSession.launch() (import main không nạp playwright, có test). Mã thoát theo bảng cli_exit_codes như các lệnh khác (502 -> 7).
#     written_at: 2026-10-27
#   - content: >
#       B-008 thêm lệnh con text-eval (--input <text_eval_order.json> -> text_eval_manifest, một dòng JSON) cùng khuôn với run:
#       run_text_eval_router(context) ráp TextEvalConfig (workflows/run_text_eval/configs.toml), EngineRunner riêng của workflow
#       (không import run_replay, quy ước 3) trên cùng engine_command. Không BrowserFactory, không psutil/numpy lúc import.
#     written_at: 2026-11-10
#   - content: >
#       B-009 thêm lệnh con text-score (--input <text_score_order.json> -> text_score, một dòng JSON, ghi text_score.json vào thư mục
#       lần chạy). score_text_eval_router(context) trao run_text_eval_router(context).read_manifest (callable in-process) cho
#       ManifestSource, như score_run nhận read_run của run_replay; hai workflow không import nhau. COMET như score_run
#       (comet_python, comet_model_dir). Sửa F2: SCORE_RUN_TOML thiếu một dấu cách.
#     written_at: 2026-11-10
#   - content: >
#       B-015 thêm lệnh con longform-score (--input <longform_score_order.json> -> list[longform_score], một dòng JSON, ghi
#       longform_score.json vào <output_dir>/<run_id>/). score_longform_router(context) trao run_replay_router(context).read_run cho
#       RunSource (như score_run); đọc workflows/score_longform/configs.toml (kể cả bảng [shapes] của answer_key). Hai workflow không import nhau.
#     written_at: 2026-11-20
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import argparse
import json
import shlex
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
VALIDATE_DATASET_TOML = BENCH_DIR / "workflows" / "validate_dataset" / "configs.toml"
RUN_REPLAY_TOML = BENCH_DIR / "workflows" / "run_replay" / "configs.toml"
RUN_TEXT_EVAL_TOML = BENCH_DIR / "workflows" / "run_text_eval" / "configs.toml"
SCORE_TEXT_EVAL_TOML = BENCH_DIR / "workflows" / "score_text_eval" / "configs.toml"
SCORE_RUN_TOML = BENCH_DIR / "workflows" / "score_run" / "configs.toml"
SCORE_RUN_NUMBER_WORDS_DIR = BENCH_DIR / "workflows" / "score_run" / "number_words"
SUMMARIZE_RUNS_TOML = BENCH_DIR / "workflows" / "summarize_runs" / "configs.toml"
SCORE_LONGFORM_TOML = BENCH_DIR / "workflows" / "score_longform" / "configs.toml"
REPO_ROOT = BENCH_DIR.parent

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_INTERNAL = 500
ERR_VALIDATION = "ERR_VALIDATION"
ERR_INTERNAL = "ERR_INTERNAL"


@dataclass(frozen=True)
class BenchContext:
    """Những gì Main trao cho mọi lệnh con: thư mục bench, gốc kho và environment_config (engine_executable, comet_*)."""

    bench_dir: Path
    repo_root: Path = REPO_ROOT
    engine_executable: str = ""
    comet_python: str = ""
    comet_model_dir: str = ""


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

def parse_input_order(args: list[str], prog: str) -> dict:
    parser = _Parser(prog=prog, add_help=False, allow_abbrev=False)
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


def validate_dataset_router():
    from workflows.validate_dataset.adapters import DatasetFiles
    from workflows.validate_dataset.entities import ValidateConfig
    from workflows.validate_dataset.routers import ValidateDatasetRouter
    from workflows.validate_dataset.services import ValidateDatasetService

    config = ValidateConfig.from_toml(read_toml(VALIDATE_DATASET_TOML))
    return ValidateDatasetRouter(ValidateDatasetService(config, DatasetFiles()))


def validate_dataset_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    try:
        order = parse_input_order(args, "bench validate-dataset")
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return validate_dataset_router().validate_cli(order)


CLI_COMMANDS["validate-dataset"] = validate_dataset_command


def engine_command(engine_executable: str, repo_root: Path) -> list[str]:
    """Tách environment_config.engine_executable; phần tử trỏ tới tệp có thật dưới gốc kho thì đổi thành đường dẫn đầy đủ."""
    tokens = [token.strip('"') for token in shlex.split(engine_executable, posix=False)]
    return [str(repo_root / token) if (repo_root / token).exists() else token for token in tokens]


def run_replay_router(context: BenchContext, with_browser: bool = False):
    from workflows.run_replay.adapters import BrowserFactory, ClipAudioStore, Clock, EngineRunner, Notifier, RunFiles
    from workflows.run_replay.entities import RunReplayConfig
    from workflows.run_replay.routers import RunReplayRouter
    from workflows.run_replay.services import RunReplayService

    audio_format = read_toml(SHARED_VALUES_TOML)["audio_pcm_format"]
    config = RunReplayConfig.from_toml(read_toml(RUN_REPLAY_TOML), audio_format)
    clock = Clock()
    runner = EngineRunner(engine_command(context.engine_executable, context.repo_root), clock)
    web = config.web
    browsers = BrowserFactory(web.browser_channel, web.headless, web.viewport_width, web.viewport_height,
                              web.browser_timeout_ms, web.browser_process_names) if with_browser else None
    service = RunReplayService(config, RunFiles(), ClipAudioStore(), runner, clock, Notifier(), browsers)
    return RunReplayRouter(service, config)


def run_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    try:
        order = parse_input_order(args, "bench run")
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return run_replay_router(context).run_cli(order)


CLI_COMMANDS["run"] = run_command


def run_ui_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    """B-004: như `run` nhưng gọi `engine replay-web` và mở giao diện chỉ phụ đề bằng trình duyệt tự động (playwright nạp lười)."""
    try:
        order = parse_input_order(args, "bench run-ui")
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return run_replay_router(context, with_browser=True).run_ui_cli(order)


CLI_COMMANDS["run-ui"] = run_ui_command


def read_number_words() -> dict[str, dict]:
    """Bảng cách đọc số của score_run: mỗi tệp number_words/<mã ngôn ngữ>.toml là dữ liệu của một ngôn ngữ."""
    return {path.stem: read_toml(path) for path in sorted(SCORE_RUN_NUMBER_WORDS_DIR.glob("*.toml"))}


def score_run_router(context: BenchContext, read_run):
    """score_run chỉ lấy run_manifest qua `read_run_manifest` của run_replay (callable do Main trao, quy ước 3)."""
    from workflows.score_run.adapters import (
        ChrfScorer,
        CometScorer,
        DatasetFiles,
        ErrorCounter,
        Notifier,
        RunLogFiles,
        RunSource,
    )
    from workflows.score_run.entities import ScoreRunConfig
    from workflows.score_run.routers import ScoreRunRouter
    from workflows.score_run.services import ScoreRunService

    config = ScoreRunConfig.from_toml(read_toml(SCORE_RUN_TOML), read_number_words())
    python = context.repo_root / context.comet_python
    comet = CometScorer(
        str(python), str(context.bench_dir / config.comet_script), context.comet_model_dir, config.comet_batch_size,
        config.comet_threads, config.comet_timeout_s,
    )
    service = ScoreRunService(
        config, RunSource(read_run), DatasetFiles(config), RunLogFiles(config), ErrorCounter(),
        ChrfScorer(config.chrf_word_order), comet, Notifier(),
    )
    return ScoreRunRouter(service)


def summarize_runs_router(context: BenchContext):
    from workflows.summarize_runs.adapters import Clock, ReportFiles, RunMetaFiles, ScoreCaller
    from workflows.summarize_runs.entities import SummarizeConfig
    from workflows.summarize_runs.routers import SummarizeRunsRouter
    from workflows.summarize_runs.services import SummarizeRunsService

    config = SummarizeConfig.from_toml(read_toml(SUMMARIZE_RUNS_TOML))
    read_run = run_replay_router(context).read_run
    scorer = ScoreCaller(score_run_router(context, read_run).score_in_process)
    return SummarizeRunsRouter(SummarizeRunsService(config, scorer, RunMetaFiles(config), ReportFiles(), Clock()))


def summarize_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    try:
        order = parse_input_order(args, "bench summarize")
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return summarize_runs_router(context).summarize_cli(order)


CLI_COMMANDS["summarize"] = summarize_command


def run_text_eval_router(context: BenchContext):
    from workflows.run_text_eval.adapters import Clock, EngineRunner, EnvironmentProbe, EvalFiles, Notifier
    from workflows.run_text_eval.entities import TextEvalConfig
    from workflows.run_text_eval.routers import RunTextEvalRouter
    from workflows.run_text_eval.services import RunTextEvalService

    config = TextEvalConfig.from_toml(read_toml(RUN_TEXT_EVAL_TOML))
    runner = EngineRunner(engine_command(context.engine_executable, context.repo_root))
    service = RunTextEvalService(config, EvalFiles(), runner, Clock(), Notifier(), EnvironmentProbe())
    return RunTextEvalRouter(service, config)


def text_eval_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    """B-008 (v3 S1): dịch tệp câu thử bằng `engine translate-text`, ghi text_eval_manifest. Không chấm điểm."""
    try:
        order = parse_input_order(args, "bench text-eval")
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return run_text_eval_router(context).run_cli(order)


CLI_COMMANDS["text-eval"] = text_eval_command


def score_text_eval_router(context: BenchContext):
    """score_text_eval chỉ lấy text_eval_manifest qua `read_text_eval_manifest` của run_text_eval (callable do Main trao, quy ước 3)."""
    from workflows.score_text_eval.adapters import ChrfScorer, CometScorer, ManifestSource, Notifier, ScoreFiles
    from workflows.score_text_eval.entities import ScoreTextConfig
    from workflows.score_text_eval.routers import ScoreTextEvalRouter
    from workflows.score_text_eval.services import ScoreTextEvalService

    config = ScoreTextConfig.from_toml(read_toml(SCORE_TEXT_EVAL_TOML))
    read_manifest = run_text_eval_router(context).read_manifest
    python = context.repo_root / context.comet_python
    comet = CometScorer(config, str(python), str(context.bench_dir / config.comet_script), context.comet_model_dir)
    service = ScoreTextEvalService(config, ManifestSource(config, read_manifest), ScoreFiles(),
                                   ChrfScorer(config.chrf_word_order), comet, Notifier())
    return ScoreTextEvalRouter(service)


def text_score_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    """B-009 (v3 S1): chấm lần chạy `text-eval` (chrF++, COMET, thuật ngữ, thời gian), ghi text_score.json vào thư mục lần chạy."""
    try:
        order = parse_input_order(args, "bench text-score")
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return score_text_eval_router(context).score_cli(order)


CLI_COMMANDS["text-score"] = text_score_command


def score_longform_router(context: BenchContext):
    """score_longform chỉ lấy run_manifest qua `read_run_manifest` của run_replay (callable do Main trao, quy ước 3)."""
    from workflows.score_longform.adapters import AnswerKeyFiles, DatasetFiles, RunLogFiles, RunSource, ScoreFiles
    from workflows.score_longform.entities import LongformConfig
    from workflows.score_longform.routers import ScoreLongformRouter
    from workflows.score_longform.services import ScoreLongformService

    raw = read_toml(SCORE_LONGFORM_TOML)
    config = LongformConfig.from_toml(raw)
    read_run = run_replay_router(context).read_run
    return ScoreLongformRouter(ScoreLongformService(
        config, RunSource(read_run), DatasetFiles(config), RunLogFiles(config), AnswerKeyFiles(raw["shapes"]), ScoreFiles(config)))


def longform_score_command(args: list[str], context: BenchContext) -> tuple[int, dict]:
    try:
        order = parse_input_order(args, "bench longform-score")
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return score_longform_router(context).score_cli(order)


CLI_COMMANDS["longform-score"] = longform_score_command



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
        environment = bench_toml["environment_config"]
        context = BenchContext(
            bench_dir=BENCH_DIR, engine_executable=environment["engine_executable"],
            comet_python=environment["comet_python"], comet_model_dir=environment["comet_model_dir"],
        )
        label, body = handler(args.rest, context)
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
