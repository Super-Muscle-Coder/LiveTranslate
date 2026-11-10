"""DỤNG CỤ TEST — engine giả cho test của run_text_eval. KHÔNG PHẢI engine, không bao giờ được bench/main.py chọn.

Bắt chước giao diện dòng lệnh của hợp đồng 2.1.0:
    <python> fake_engine.py --mode cli --data-root <d> import-pack --archive_path <zip>
    <python> fake_engine.py --mode cli --data-root <d> translate-text --input <tệp text_translation_order>
`translate-text` ghi text_translation_result vào output_path (bản dịch giả là "T:<câu nguồn>", KHÔNG phải kết quả dịch) và
in một dòng text_translation_summary.

Điều khiển bằng biến môi trường (test đặt):
    FAKE_ENGINE_MODE    ok (mặc định) | import_fail | translate_fail | translate_not_found | bad_summary | two_lines |
                        no_stdout | count_mismatch | path_mismatch | no_result | bad_result_count | bad_result_index | hang
    FAKE_ENGINE_CALLS   tệp JSONL ghi mỗi lời gọi: {"argv", "order"}
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

EXIT_FAILURE = 7
HANG_SECONDS = 600


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def emit(payload: dict, code: int = 0) -> int:
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()
    return code


def failure(code: str) -> int:
    sys.stderr.write("fake engine failure\n")
    return emit({"code": code, "message": "fake engine failure", "details": None}, EXIT_FAILURE)


def record(order: dict | None) -> None:
    path = env("FAKE_ENGINE_CALLS")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"argv": sys.argv[1:], "order": order}) + "\n")


def import_pack(data_root: Path, archive: str) -> int:
    record(None)
    if env("FAKE_ENGINE_MODE") == "import_fail":
        return failure("ERR_FAKE_FAILURE")
    stem = Path(archive).stem
    (data_root / "packs" / stem).mkdir(parents=True, exist_ok=True)
    return emit({"pack_id": stem, "version": "1.0.0", "replaced_version": None, "files_verified": 1})


def translate(order_path: str) -> int:
    with open(order_path, encoding="utf-8") as handle:
        order = json.load(handle)
    record(order)
    mode = env("FAKE_ENGINE_MODE")
    if mode == "translate_fail":
        return failure("ERR_FAKE_FAILURE")
    if mode == "translate_not_found":
        return failure("ERR_NOT_FOUND")
    if mode == "hang":
        time.sleep(HANG_SECONDS)
    sentences = order["sentences"]
    items = [{"index": i, "source": s, "translation": "T:" + s, "translate_ms": 5} for i, s in enumerate(sentences)]
    if mode == "bad_result_count":
        items = items[:-1]
    if mode == "bad_result_index":
        items[0]["index"] = 1
    result = {"items": items, "engine_version": "0.0.0-fake", "pack_ids": ["mt-fake"], "load_ms": 11}
    if mode != "no_result":
        Path(order["output_path"]).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    if mode == "no_stdout":
        return 0
    summary = {"output_path": order["output_path"], "sentence_count": len(sentences), "engine_version": "0.0.0-fake",
               "pack_ids": ["mt-fake"], "load_ms": 11}
    if mode == "bad_summary":
        del summary["load_ms"]
    if mode == "count_mismatch":
        summary["sentence_count"] += 1
    if mode == "path_mismatch":
        summary["output_path"] = order["output_path"] + ".other"
    if mode == "two_lines":
        emit(summary)
    return emit(summary)


def main(argv: list[str]) -> int:
    args = list(argv)
    assert args[:2] == ["--mode", "cli"], args
    assert args[2] == "--data-root"
    data_root = Path(args[3])
    command, rest = args[4], args[5:]
    if command == "import-pack":
        assert rest[0] == "--archive_path"
        return import_pack(data_root, rest[1])
    if command == "translate-text":
        assert rest[0] == "--input"
        return translate(rest[1])
    return failure("ERR_FAKE_UNKNOWN_COMMAND")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
