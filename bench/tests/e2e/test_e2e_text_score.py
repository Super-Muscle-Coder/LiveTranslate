"""Phép thử bật tay: `bench text-eval` rồi `bench text-score` thật (engine thật, gói thật, COMET thật), hai chiều (vi→en, en→vi).

Bỏ qua mặc định. Bật: LT_E2E=1, LT_PACK_ARCHIVES_DIR=<thư mục bốn zip gói của B-001>; COMET lấy từ bench.toml (comet_model_dir)
và bench/comet/.venv. Tệp câu và score_meta.jsonl dựng từ kịch bản bộ phát triển v3 (`.plans/owner/v3_dev`, chỉ đọc) bằng
`.reviews/tools/v3_script_tool.py build` vào thư mục tạm; không gì được ghi vào kho.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BENCH_DIR.parent
MAIN_PY = BENCH_DIR / "main.py"
SCRIPT_DIR = REPO_ROOT / ".plans" / "owner" / "v3_dev"
SCRIPT_TOOL = REPO_ROOT / ".reviews" / "tools" / "v3_script_tool.py"
PACKS = ("vad-silero-1.0.0.zip", "asr-vi-zipformer-1.0.0.zip", "asr-en-parakeet-1.0.0.zip", "mt-envit5-1.0.0.zip")
BUILD_TIMEOUT_S = 120
RUN_TIMEOUT_S = 3600
SCORE_TIMEOUT_S = 3600
CHRF_RANGE = (0.0, 100.0)            # thang của score_run (sacrebleu CHRF, 0-100)
COMET_RANGE = (0.0, 1.0)

pytestmark = pytest.mark.e2e


def build_script(out_dir: Path) -> tuple[Path, Path]:
    if not SCRIPT_TOOL.is_file() or not SCRIPT_DIR.is_dir():
        pytest.skip("không có kịch bản v3_dev hoặc v3_script_tool.py")
    result = subprocess.run([sys.executable, "-I", str(SCRIPT_TOOL), "build", str(SCRIPT_DIR), str(out_dir)],
                            capture_output=True, text=True, encoding="utf-8", timeout=BUILD_TIMEOUT_S)
    assert result.returncode == 0, (result.stdout, result.stderr)
    return out_dir / "eval_sentences.jsonl", out_dir / "score_meta.jsonl"


def run_bench(command: str, order: dict, order_path: Path, timeout: int) -> tuple[subprocess.CompletedProcess, float]:
    order_path.write_text(json.dumps(order), encoding="utf-8")
    started = time.monotonic()
    result = subprocess.run([sys.executable, str(MAIN_PY), command, "--input", str(order_path)], capture_output=True,
                            text=True, encoding="utf-8", timeout=timeout)
    return result, time.monotonic() - started


def comet_ready() -> bool:
    with open(BENCH_DIR / "configs" / "bench.toml", "rb") as handle:
        environment = tomllib.load(handle)["environment_config"]
    return (REPO_ROOT / environment["comet_python"]).is_file() and Path(environment["comet_model_dir"]).is_dir()


def test_text_score_with_the_real_engine_and_real_comet_scores_every_sentence_of_each_direction(tmp_path):
    archives = os.environ.get("LT_PACK_ARCHIVES_DIR")
    if not archives:
        pytest.skip("đặt LT_PACK_ARCHIVES_DIR")
    if not comet_ready():
        pytest.skip("không có bench/comet/.venv hoặc comet_model_dir của bench.toml")
    sentences_path, meta_path = build_script(tmp_path / "script")
    rows = [json.loads(line) for line in sentences_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    meta_rows = {json.loads(line)["sentence_id"] for line in meta_path.read_text(encoding="utf-8").splitlines() if line.strip()}
    data_root, out_dir = tmp_path / "engine_data", tmp_path / "out"
    base = {"sentences_path": str(sentences_path), "mt_threads": 2, "engine_data_root": str(data_root),
            "out_dir": str(out_dir)}
    for number, (source, target) in enumerate((("vi", "en"), ("en", "vi"))):
        expected = [r["sentence_id"] for r in rows if r["language"] == source]
        with_reference = {r["sentence_id"] for r in rows if r["language"] == source and r["reference_translation"]}
        assert expected and set(expected) <= meta_rows, source
        order = {**base, "label": f"e2e-{source}-{target}", "direction": {"source_lang": source, "target_lang": target},
                 "pack_archives": [str(Path(archives) / name) for name in PACKS] if number == 0 else []}
        result, eval_seconds = run_bench("text-eval", order, tmp_path / f"order-eval-{source}.json", RUN_TIMEOUT_S)
        assert result.returncode == 0, (result.stdout, result.stderr)
        manifest = json.loads(result.stdout.splitlines()[-1])
        run_dir = out_dir / manifest["run_id"]

        result, score_seconds = run_bench("text-score", {"run_dir": str(run_dir), "meta_path": str(meta_path)},
                                          tmp_path / f"order-score-{source}.json", SCORE_TIMEOUT_S)
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert len(result.stdout.splitlines()) == 1
        score = json.loads(result.stdout.splitlines()[-1])
        assert json.loads((run_dir / "text_score.json").read_text(encoding="utf-8")) == score
        assert score["direction"] == order["direction"] and score["run_id"] == manifest["run_id"]
        assert [s["sentence_id"] for s in score["sentence_scores"]] == expected == manifest["sentence_ids"]
        for sentence in score["sentence_scores"]:
            if sentence["sentence_id"] in with_reference:
                assert sentence["chrf_plus_plus"] is not None and CHRF_RANGE[0] <= sentence["chrf_plus_plus"] <= CHRF_RANGE[1]
                assert sentence["comet"] is not None and COMET_RANGE[0] <= sentence["comet"] <= COMET_RANGE[1]
            else:
                assert sentence["chrf_plus_plus"] is None and sentence["comet"] is None
            assert sentence["translate_ms"] > 0 and 0 <= sentence["terms_correct"] <= sentence["terms_total"]
        overall, owner = score["overall"], score["owner_rewritten"]
        assert overall["sentences"] == len(expected)
        assert owner is None or 0 < owner["sentences"] <= overall["sentences"]
        for label, stats in (("overall", overall), ("owner_rewritten", owner)):
            if stats is None:
                print(f"B009-E2E {source}->{target} {label}: null")
                continue
            print(f"B009-E2E {source}->{target} {label}: sentences={stats['sentences']} "
                  f"chrf++={stats['chrf_plus_plus_mean']:.2f} comet={stats['comet_mean']:.4f} "
                  f"terms={stats['terms_correct']}/{stats['terms_total']} "
                  f"ms_median={stats['translate_ms']['median']} ms_p95={stats['translate_ms']['p95']} "
                  f"ms_median_wo_first={stats['translate_ms_without_first']['median']} "
                  f"ms_p95_wo_first={stats['translate_ms_without_first']['p95']} "
                  f"(n={stats['translate_ms']['sample_count']}/{stats['translate_ms_without_first']['sample_count']})")
        print(f"B009-E2E {source}->{target}: eval_s={eval_seconds:.1f} score_s={score_seconds:.1f} "
              f"comet_model={score['comet_model']} engine_version={manifest['engine_version']}")
