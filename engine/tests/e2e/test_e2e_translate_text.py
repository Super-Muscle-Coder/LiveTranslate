"""Đầu-cuối thật: `engine translate-text` trong tiến trình con với gói thật (hợp đồng 2.1.0). Câu thử do tác giả test viết, không lấy từ D-1
hay kịch bản của chủ dự án.

Bật bằng:  $env:LT_PACKS_DIR="E:\\LiveTranslate_models\\packs"; $env:LT_MODELS_DIR="E:\\LiveTranslate_models"
           engine\\.venv\\Scripts\\python -m pytest engine\\tests\\e2e\\test_e2e_translate_text.py -m e2e -s -q
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

ENGINE_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = ENGINE_DIR / "main.py"
PACKS = ("vad-silero", "asr-vi-zipformer", "asr-en-parakeet", "mt-envit5")
VI_SENTENCES = [
    "Hôm nay trời nắng đẹp và tôi muốn đi dạo.",
    "Bạn có thể nói chậm hơn một chút được không?",
    "Cuộc họp bắt đầu lúc chín giờ sáng.",
    "Tôi đang học cách làm bánh mì ở nhà.",
    "Xin vui lòng gửi cho tôi tài liệu trước thứ sáu.",
    "Âm lượng của máy chiếu hơi nhỏ.",
]
EN_SENTENCES = [
    "The weather is lovely today, so I would like to go for a walk.",
    "Could you please speak a little more slowly?",
    "The meeting starts at nine o'clock in the morning.",
    "I am learning how to bake bread at home.",
    "Please send me the document before Friday.",
    "The sound of the projector is a bit too quiet.",
]
DECOY = "Quả bơ xanh số 7f3a9c nằm trên chiếc bàn gỗ."
DIRECTIONS = {"vi_en": ("vi", "en", VI_SENTENCES), "en_vi": ("en", "vi", EN_SENTENCES)}


def run_engine(data_root: Path, *args: str, timeout: float = 900) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(data_root), *args],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=timeout,
    )


def one_json_line(result: subprocess.CompletedProcess) -> dict:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"stdout={result.stdout!r} stderr={result.stderr[-2000:]!r}"
    return json.loads(lines[0])


@pytest.fixture(scope="module")
def data_root(e2e_dirs, tmp_path_factory) -> Path:
    packs_dir, _ = e2e_dirs
    root = tmp_path_factory.mktemp("e2e_text") / "data_root"
    for pack in PACKS:
        archive = Path(packs_dir) / f"{pack}-1.0.0.zip"
        assert archive.is_file(), archive
        result = run_engine(root, "import-pack", "--archive_path", str(archive))
        assert result.returncode == 0, result.stdout + result.stderr[-2000:]
    return root


def translate(data_root: Path, tmp_path: Path, source: str, target: str, sentences: list[str], name: str) -> tuple[dict, dict]:
    output = tmp_path / f"{name}.json"
    order = {"direction": {"source_lang": source, "target_lang": target}, "mt_threads": 2, "sentences": sentences, "output_path": str(output)}
    order_path = tmp_path / f"{name}_order.json"
    order_path.write_text(json.dumps(order, ensure_ascii=False), encoding="utf-8")
    result = run_engine(data_root, "translate-text", "--input", str(order_path))
    assert result.returncode == 0, result.stdout + result.stderr[-3000:]
    summary = one_json_line(result)
    return summary, json.loads(output.read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(DIRECTIONS))
def test_real_translation_shape_order_timings_and_summary(e2e_dirs, data_root, tmp_path, name):
    source, target, sentences = DIRECTIONS[name]
    summary, result = translate(data_root, tmp_path, source, target, sentences, name)
    assert list(summary) == ["output_path", "sentence_count", "engine_version", "pack_ids", "load_ms"]
    assert summary["output_path"] == str(tmp_path / f"{name}.json") and summary["sentence_count"] == len(sentences)
    assert list(result) == ["items", "engine_version", "pack_ids", "load_ms"]
    assert (summary["engine_version"], summary["pack_ids"], summary["load_ms"]) == (result["engine_version"], result["pack_ids"], result["load_ms"])
    assert result["engine_version"] and result["pack_ids"] == ["mt-envit5"] and isinstance(result["load_ms"], int) and result["load_ms"] > 0
    items = result["items"]
    assert [i["index"] for i in items] == list(range(len(sentences)))
    assert [i["source"] for i in items] == sentences
    for item in items:
        assert list(item) == ["index", "source", "translation", "translate_ms"]
        assert item["translation"].strip() and item["translation"] != item["source"]
        assert isinstance(item["translate_ms"], int) and item["translate_ms"] > 0
    print(f"\n{name}: load_ms={result['load_ms']} translate_ms={[i['translate_ms'] for i in items]}")
    for item in items:
        print("  ", item["source"], "->", item["translation"])


@pytest.mark.parametrize("name", sorted(DIRECTIONS))
def test_the_same_sentence_gets_the_same_translation_across_two_runs_and_inside_one_run(e2e_dirs, data_root, tmp_path, name):
    source, target, sentences = DIRECTIONS[name]
    repeated = [*sentences, sentences[0]]  # câu đầu lặp ở cuối: không có ngữ cảnh giữa các câu
    _, first = translate(data_root, tmp_path, source, target, repeated, name + "_a")
    _, second = translate(data_root, tmp_path, source, target, repeated, name + "_b")
    one, two = [i["translation"] for i in first["items"]], [i["translation"] for i in second["items"]]
    assert one == two
    assert one[0] == one[-1]


def test_no_text_reaches_the_data_root_only_the_output_file_has_it(e2e_dirs, data_root, tmp_path):
    summary, result = translate(data_root, tmp_path, "vi", "en", [*VI_SENTENCES[:2], DECOY], "decoy")
    translation = result["items"][-1]["translation"]
    assert translation.strip()
    needles = {DECOY, translation, DECOY.split()[2] + " " + DECOY.split()[3]}
    needle_bytes = set()
    for needle in needles:
        needle_bytes |= {needle.encode("utf-8"), json.dumps(needle, ensure_ascii=True).strip('"').encode("ascii")}
    scanned = 0
    for path in Path(data_root).rglob("*"):
        if not path.is_file() or path.suffix == ".zip":
            continue
        content = path.read_bytes()
        scanned += 1
        for needle in needle_bytes:
            assert needle not in content, f"{path} contains text"
    assert scanned > 0
    events = [json.loads(line) for log in (Path(data_root) / "logs").glob("*.jsonl") for line in log.read_text(encoding="utf-8").splitlines()]
    assert events and all(e["text"] is None for e in events)
    assert any(e["event"] == "translate_done" for e in events)
    assert Path(summary["output_path"]).parent == tmp_path  # tệp kết quả nằm ngoài thư mục dữ liệu


def test_a_pack_that_is_not_installed_is_pack_missing_and_writes_nothing(e2e_dirs, tmp_path):
    empty_root = tmp_path / "empty_root"
    output = tmp_path / "none.json"
    order = {"direction": {"source_lang": "vi", "target_lang": "en"}, "mt_threads": 2, "sentences": VI_SENTENCES[:1], "output_path": str(output)}
    order_path = tmp_path / "order.json"
    order_path.write_text(json.dumps(order, ensure_ascii=False), encoding="utf-8")
    result = run_engine(empty_root, "translate-text", "--input", str(order_path))
    assert result.returncode == 3 and one_json_line(result)["code"] == "ERR_PACK_MISSING"
    assert not output.exists()
