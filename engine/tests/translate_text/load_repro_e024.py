"""E-024 (D-6): tái hiện lỗi nạp mô hình dưới tải. Script chạy tay, KHÔNG phải test pytest (tên không bắt đầu bằng test_).

Chạy: engine\\.venv\\Scripts\\python engine\\tests\\translate_text\\load_repro_e024.py --load cpu|mem|threads|none --runs 30
Cần LT_PACKS_DIR (thư mục có mt-envit5-1.0.0.zip). Tải chỉ dùng CPU/RAM của chính nó, không đụng tệp gói.
Mỗi lượt: một router mới (nạp mô hình mới) với hai chặng cùng một gói, như test_two_hops_on_one_pack_load_once.
In nguyên văn ngoại lệ gốc phát sinh trong model_factory.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import tempfile
import threading
import time
import traceback
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))


def _burn():
    x = 0
    while True:
        x += 1


def _hold_memory(fraction: float, ready):
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in
                    ("tp", "ap", "tpf", "apf", "tv", "av", "ae")]

    status = Status()
    status.l = ctypes.sizeof(Status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    free = status.ap
    blocks = []
    target = int(free * fraction)
    step = 64 * 1024 * 1024
    got = 0
    while got < target:
        blocks.append(bytearray(step))
        got += step
    ready.set()
    time.sleep(3600)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--load", choices=("none", "cpu", "mem", "threads"), default="none")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--mem-fraction", type=float, default=0.9)
    parser.add_argument("--loaders", type=int, default=8)
    args = parser.parse_args()

    from tt_support import EN_VI, VI_EN, begin_payload, hop, make_config, request_payload, unwrap, FakeEventLog
    from workflows.translate_text.adapters import Ct2Translator
    from workflows.translate_text.routers import TranslateTextRouter

    packs = os.environ["LT_PACKS_DIR"]
    root = Path(tempfile.mkdtemp(prefix="e024_pack_"))
    with zipfile.ZipFile(Path(packs) / "mt-envit5-1.0.0.zip") as archive:
        archive.extractall(root)
    (files_dir,) = [p for p in root.iterdir() if p.is_dir()]
    manifest = json.loads((files_dir / "manifest.json").read_text(encoding="utf-8"))
    keys = ("pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode",
            "needs_punctuation", "recommended_threads", "glossary_file")
    pack_info = {**{k: manifest[k] for k in keys}, "files_dir": str(files_dir)}

    raw_errors: list[str] = []

    def factory(pack, required, threads, config):
        try:
            return Ct2Translator.load(pack, required, threads, config.beam_size, config.max_decoding_length)
        except Exception:
            raw_errors.append(traceback.format_exc())
            raise

    helpers = []
    stop = threading.Event()
    if args.load == "cpu":
        for _ in range(os.cpu_count() or 8):
            p = mp.Process(target=_burn, daemon=True)
            p.start()
            helpers.append(p)
    elif args.load == "mem":
        ready = mp.Event()
        p = mp.Process(target=_hold_memory, args=(args.mem_fraction, ready), daemon=True)
        p.start()
        helpers.append(p)
        ready.wait(300)
    elif args.load == "threads":
        def loader():
            while not stop.is_set():
                try:
                    factory(_ns(pack_info), _required(), 1, make_config())
                except Exception:
                    pass
        for _ in range(args.loaders):
            t = threading.Thread(target=loader, daemon=True)
            t.start()

    failures = []
    try:
        for run in range(1, args.runs + 1):
            router = TranslateTextRouter(make_config(), FakeEventLog(), lambda d: (200, {"direction": d, "entries": []}),
                                         lambda: (200, {"glossary_enabled": True}), model_factory=factory)
            result = router.begin_translation(begin_payload([hop(VI_EN, pack_info), hop(EN_VI, pack_info)]))
            if result[0] != 200:
                failures.append((run, result))
                print(f"run {run}: {result}", flush=True)
            else:
                code, body = unwrap(router.translate_sentence(request_payload("Xin chào các bạn.", 1)))
                if code != 200:
                    failures.append((run, (code, body)))
                    print(f"run {run} translate: {code} {body}", flush=True)
                router.end_translation({"session_id": begin_payload([hop(VI_EN, pack_info)])["session_id"], "lane_id": 1})
    finally:
        stop.set()
        for p in helpers:
            p.terminate()
    print(f"RESULT load={args.load} failures={len(failures)}/{args.runs}")
    for text in raw_errors[:3]:
        print("RAW:", text)


def _required():
    from workflows.translate_text.entities import ENGINE_CT2_SEQ2SEQ
    return make_config_layout()


def make_config_layout():
    from tt_support import make_config
    return make_config().pack_file_layouts["ct2_seq2seq"]["required_files"]


class _ns:
    def __init__(self, info):
        self.__dict__.update(info)


if __name__ == "__main__":
    mp.freeze_support()
    main()
