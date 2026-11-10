"""Phép thử bật tay: `bench text-eval` thật với `engine translate-text` thật và gói thật, hai chiều (vi→en, en→vi).

Bỏ qua mặc định. Bật: LT_E2E=1, LT_PACK_ARCHIVES_DIR=<thư mục bốn zip gói của B-001>. Tệp câu dựng từ kịch bản bộ phát triển v3
(`.plans/owner/v3_dev`, chỉ đọc) bằng `.reviews/tools/v3_script_tool.py build` vào thư mục tạm; không gì được ghi vào kho.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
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

pytestmark = pytest.mark.e2e


def build_sentences(out_dir: Path) -> Path:
    if not SCRIPT_TOOL.is_file() or not SCRIPT_DIR.is_dir():
        pytest.skip("không có kịch bản v3_dev hoặc v3_script_tool.py")
    result = subprocess.run([sys.executable, "-I", str(SCRIPT_TOOL), "build", str(SCRIPT_DIR), str(out_dir)],
                            capture_output=True, text=True, encoding="utf-8", timeout=BUILD_TIMEOUT_S)
    assert result.returncode == 0, (result.stdout, result.stderr)
    return out_dir / "eval_sentences.jsonl"


def run_text_eval(order: dict, order_path: Path) -> tuple[subprocess.CompletedProcess, float]:
    order_path.write_text(json.dumps(order), encoding="utf-8")
    started = time.monotonic()
    result = subprocess.run([sys.executable, str(MAIN_PY), "text-eval", "--input", str(order_path)], capture_output=True,
                            text=True, encoding="utf-8", timeout=RUN_TIMEOUT_S)
    return result, time.monotonic() - started


def test_text_eval_with_the_real_engine_translates_every_sentence_of_each_direction(tmp_path):
    archives = os.environ.get("LT_PACK_ARCHIVES_DIR")
    if not archives:
        pytest.skip("đặt LT_PACK_ARCHIVES_DIR")
    sentences_path = build_sentences(tmp_path / "script")
    rows = [json.loads(line) for line in sentences_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    data_root, out_dir = tmp_path / "engine_data", tmp_path / "out"
    base = {"sentences_path": str(sentences_path), "mt_threads": 2, "engine_data_root": str(data_root),
            "out_dir": str(out_dir)}
    for number, (source, target) in enumerate((("vi", "en"), ("en", "vi"))):
        expected = [r["sentence_id"] for r in rows if r["language"] == source]
        assert expected, source
        order = {**base, "label": f"e2e-{source}-{target}", "direction": {"source_lang": source, "target_lang": target},
                 "pack_archives": [str(Path(archives) / name) for name in PACKS] if number == 0 else []}
        result, seconds = run_text_eval(order, tmp_path / f"order-{source}.json")
        assert result.returncode == 0, (result.stdout, result.stderr)
        manifest = json.loads(result.stdout.splitlines()[-1])
        assert len(result.stdout.splitlines()) == 1
        assert manifest["sentence_ids"] == expected and manifest["direction"] == order["direction"]
        run_dir = out_dir / manifest["run_id"]
        assert Path(manifest["sentences_path"]) == run_dir / "sentences.jsonl"
        data = json.loads(Path(manifest["result_path"]).read_text(encoding="utf-8"))
        assert [item["index"] for item in data["items"]] == list(range(len(expected)))
        assert all(item["translation"].strip() for item in data["items"])
        assert all(item["translate_ms"] > 0 for item in data["items"])
        assert manifest["pack_ids"] and manifest["engine_version"] and manifest["load_ms"] > 0
        assert (run_dir / "environment.json").is_file()
        print(f"B008-E2E {source}->{target}: sentences={len(expected)} load_ms={manifest['load_ms']} "
              f"wall_s={seconds:.1f} engine_version={manifest['engine_version']} pack_ids={manifest['pack_ids']} "
              f"max_translate_ms={max(i['translate_ms'] for i in data['items'])}")
