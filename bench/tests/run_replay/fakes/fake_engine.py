"""DỤNG CỤ TEST — engine giả cho test của run_replay. KHÔNG PHẢI engine, không bao giờ được bench/main.py chọn.

Bắt chước đúng giao diện dòng lệnh trong hợp đồng 1.2.0:
    <python> fake_engine.py --mode cli --data-root <d> import-pack --archive_path <zip>
    <python> fake_engine.py --mode cli --data-root <d> replay --input <tệp file_session_request>
    <python> fake_engine.py --mode cli --data-root <d> replay-web --input <tệp web_replay_order> --ready-file <đường dẫn>
`replay` đọc WAV ghép, tìm các khoảng có tiếng (biên độ vượt ngưỡng; âm thanh test là sóng sin tổng hợp), ghi vào
<d>/logs/<session_id>.jsonl các sự kiện log_event có hình dạng đúng hợp đồng và in một dòng session_summary. Không nhận
dạng, không dịch: chữ "synthetic" là chữ giữ chỗ, không phải kết quả đo. Không đầu ra nào của nó được lưu ngoài thư mục
tạm của pytest.

Điều khiển bằng biến môi trường (test đặt):
    FAKE_ENGINE_MODE        ok (mặc định) | import_fail | replay_fail | replay_fail_second | hang
    FAKE_ENGINE_CALLS       tệp JSONL ghi mỗi lời gọi: {"argv", "pid", "request"}
    FAKE_ENGINE_COPY_WAV    đường dẫn để sao WAV ghép nhận được (móc của test: WAV thật bị bench xóa sau lần chạy)
    FAKE_ENGINE_SPEED       hệ số rút ngắn thời gian ngủ (mặc định 1000)
    FAKE_ENGINE_MIN_RUN_S   thời gian chạy tối thiểu (mặc định 0)
    FAKE_ENGINE_RELATIVE_LOG  '1' thì log_path trong session_summary tương đối so với data_root
    FAKE_ENGINE_VERSION_DETAIL  chuỗi detail của session_start (mặc định 'engine_version=0.0.0-fake')

Riêng `replay-web` (B-004; mô phỏng mục "Giao diện với engine replay-web" của plan, KHÔNG phải engine thật):
    FAKE_WEB_MODE           ok (mặc định) | ready_slow | no_ready | ready_bad_json | ready_bad_keys | ready_bad_url |
                            exit_before_ready | exit_503 | clients_none | clients_two | hang
    FAKE_WEB_STDERR_TOKEN   '1' thì in 'token=SECRETTOKEN123' ra stderr (để test việc che token)
    FAKE_WEB_EXIT_MARKER    tệp được tạo ngay trước khi thoát (để biết engine đã thoát chưa)
    FAKE_WEB_READY_DELAY_S  chờ trước khi ghi tệp sẵn sàng (mặc định 0; ready_slow mặc định 0,6)
Tệp sẵn sàng KHÔNG bị engine giả xóa (engine thật xóa nếu còn): để test thấy bench tự xóa. Engine giả ghi vào FAKE_ENGINE_CALLS
dòng cuối {"ready_file_present_after_linger", ...} để test biết bench đã xóa tệp trong lúc engine còn chạy.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ACTIVE_THRESHOLD = 500
BLOCK_MS = 10
MERGE_GAP_MS = 300
HANG_SECONDS = 600
EXIT_FAILURE = 7


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def emit(payload: dict, code: int = 0) -> int:
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()
    return code


def failure(code: str) -> int:
    return emit({"code": code, "message": "fake engine failure", "details": None}, EXIT_FAILURE)


def record_call(argv: list[str], request: dict | None) -> int:
    path = env("FAKE_ENGINE_CALLS")
    previous = 0
    if path:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                previous = sum(1 for line in handle if json.loads(line)["request"] is not None)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"argv": argv, "pid": os.getpid(), "request": request}) + "\n")
    return previous


def import_pack(data_root: Path, archive: str) -> int:
    record_call(sys.argv[1:], None)
    if env("FAKE_ENGINE_MODE") == "import_fail":
        return failure("ERR_FAKE_FAILURE")
    stem = Path(archive).stem
    (data_root / "packs" / stem).mkdir(parents=True)
    return emit({"pack_id": stem, "version": "1.0.0", "replaced_version": None, "files_verified": 1})


def active_spans(samples: np.ndarray, rate: int) -> list[tuple[int, int]]:
    block = rate * BLOCK_MS // 1000
    blocks = len(samples) // block
    loud = [bool(np.abs(samples[i * block:(i + 1) * block]).max() > ACTIVE_THRESHOLD) for i in range(blocks)]
    spans: list[list[int]] = []
    for index, flag in enumerate(loud):
        if not flag:
            continue
        start, end = index * BLOCK_MS, (index + 1) * BLOCK_MS
        if spans and start - spans[-1][1] <= MERGE_GAP_MS:
            spans[-1][1] = end
        else:
            spans.append([start, end])
    return [(a, b) for a, b in spans]


def event(session_id: str, name: str, stage: str, wall_ms: int, **fields) -> dict:
    row = {
        "v": 1, "wall_ms": wall_ms, "mono_ms": int(time.monotonic() * 1000), "session_id": session_id,
        "segment_id": None, "stage": stage, "event": name, "stream_ms": None, "value_ms": None, "count": None,
        "text": None, "detail": None, "peer_wall_ms": None, "clock_offset_ms": None, "client_id": None,
    }
    row.update(fields)
    return row


def replay(data_root: Path, request_path: str) -> int:
    with open(request_path, encoding="utf-8") as handle:
        request = json.load(handle)
    previous_replays = record_call(sys.argv[1:], request)
    mode = env("FAKE_ENGINE_MODE")
    if mode == "replay_fail" or (mode == "replay_fail_second" and previous_replays >= 1):
        return failure("ERR_FAKE_FAILURE")
    wav_path = request["source"]["file_path"]
    if env("FAKE_ENGINE_COPY_WAV"):
        shutil.copyfile(wav_path, env("FAKE_ENGINE_COPY_WAV"))
    with wave.open(wav_path, "rb") as handle:
        rate = handle.getframerate()
        samples = np.frombuffer(handle.readframes(handle.getnframes()), dtype="<i2")
    duration_ms = len(samples) * 1000 // rate
    if mode == "hang":
        time.sleep(HANG_SECONDS)
    time.sleep(max(duration_ms / 1000 / float(env("FAKE_ENGINE_SPEED", "1000")), float(env("FAKE_ENGINE_MIN_RUN_S", "0"))))
    stamp = datetime.now(timezone.utc)
    session_id = f"s{stamp:%Y%m%dT%H%M%S}-fa4e"
    wall = int(stamp.timestamp() * 1000)
    rows = [event(session_id, "session_start", "session", wall,
                  detail=env("FAKE_ENGINE_VERSION_DETAIL", "engine_version=0.0.0-fake"))]
    spans = active_spans(samples, rate)
    for number, (start, end) in enumerate(spans, 1):
        rows += [
            event(session_id, "speech_start", "vad", wall, segment_id=number, stream_ms=start),
            event(session_id, "speech_end", "vad", wall, segment_id=number, stream_ms=end),
            event(session_id, "final_emitted", "asr", wall, segment_id=number, stream_ms=end, text="synthetic"),
            event(session_id, "translate_done", "mt", wall, segment_id=number, stream_ms=end, text="synthetic"),
        ]
    import psutil

    rows.append(event(session_id, "session_end", "session", wall, count=len(psutil.Process().cpu_affinity()),
                      detail="count=affinity_cpu_count"))
    log_dir = data_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{session_id}.jsonl"
    log_file.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    log_path = str(log_file.relative_to(data_root)) if env("FAKE_ENGINE_RELATIVE_LOG") == "1" else str(log_file)
    return emit({
        "session_id": session_id, "ended_reason": "source_ended", "error_code": None, "audio_duration_ms": duration_ms,
        "final_segment_count": len(spans), "translated_segment_count": len(spans), "chunks_dropped": 0,
        "log_path": log_path,
    })


SECRET = "SECRETTOKEN123"
FAKE_CLIENT = "ui-fake-0001"
OTHER_CLIENT = "ui-fake-0002"
FAKE_OFFSET_MS = 750
WEB_KEYS = {"session", "ui_wait_ms", "ui_linger_ms"}


def write_ready(path: str, body: str) -> None:
    temp = path + ".tmp"
    Path(temp).write_text(body, encoding="utf-8")
    os.replace(temp, path)


def replay_web(data_root: Path, order_path: str, ready_path: str) -> int:
    with open(order_path, encoding="utf-8") as handle:
        order = json.load(handle)
    mode = env("FAKE_WEB_MODE", "ok")
    if set(order) != WEB_KEYS:
        return emit({"code": "ERR_VALIDATION", "message": "bad web order", "details": None}, 2)
    request = order["session"]
    previous = record_call(sys.argv[1:], {"web_order": order, "ready_file": ready_path})
    if env("FAKE_WEB_STDERR_TOKEN") == "1":
        sys.stderr.write(f"fake engine listening http://127.0.0.1:1/#api=x&token={SECRET} token={SECRET}\n")
        sys.stderr.flush()
    if mode == "exit_before_ready":
        return emit({"code": "ERR_VALIDATION", "message": "fake web failure", "details": None}, 2)
    if mode == "no_ready":
        time.sleep(HANG_SECONDS)
    delay = float(env("FAKE_WEB_READY_DELAY_S", "0.6" if mode == "ready_slow" else "0"))
    time.sleep(delay)
    url = f"http://127.0.0.1:54321/#api=http://127.0.0.1:54321&token={SECRET}"
    bodies = {
        "ready_bad_json": "not json at all", "ready_bad_keys": json.dumps({"ui_url": url, "extra": 1}),
        "ready_bad_url": json.dumps({"ui_url": "http://example.com/#token=x"}),
    }
    write_ready(ready_path, bodies.get(mode, json.dumps({"ui_url": url})))
    if mode in bodies:
        time.sleep(HANG_SECONDS)
    if mode == "exit_503":
        return emit({"code": "ERR_NOT_READY", "message": "no UI connected within ui_wait_ms", "details": None}, 8)
    if mode == "hang":
        time.sleep(HANG_SECONDS)
    wav_path = request["source"]["file_path"]
    if env("FAKE_ENGINE_COPY_WAV"):
        shutil.copyfile(wav_path, env("FAKE_ENGINE_COPY_WAV"))
    with wave.open(wav_path, "rb") as handle:
        rate = handle.getframerate()
        samples = np.frombuffer(handle.readframes(handle.getnframes()), dtype="<i2")
    duration_ms = len(samples) * 1000 // rate
    time.sleep(duration_ms / 1000 / float(env("FAKE_ENGINE_SPEED", "1000")))
    stamp = datetime.now(timezone.utc)
    session_id = f"s{stamp:%Y%m%dT%H%M%S}-fa4e"
    wall = int(stamp.timestamp() * 1000)
    log_dir = data_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    clients = {"clients_none": [], "clients_two": [FAKE_CLIENT, OTHER_CLIENT]}.get(mode, [FAKE_CLIENT])
    process_rows = [event(None, "clock_offset_estimated", "session", wall - 5, client_id=c, clock_offset_ms=FAKE_OFFSET_MS)
                    for c in clients[:1]]
    (log_dir / f"engine-{stamp:%Y%m%dT%H%M%S}.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in process_rows), encoding="utf-8")
    rows = [event(session_id, "session_start", "session", wall,
                  detail=env("FAKE_ENGINE_VERSION_DETAIL", "engine_version=0.0.0-fake"))]
    spans = active_spans(samples, rate)
    for number, (start, end) in enumerate(spans, 1):
        rows += [
            event(session_id, "speech_start", "vad", wall, segment_id=number, stream_ms=start),
            event(session_id, "speech_end", "vad", wall, segment_id=number, stream_ms=end),
            event(session_id, "final_emitted", "asr", wall, segment_id=number, stream_ms=end, value_ms=100.0,
                  text="synthetic", detail="decode_ms=40.0"),
            event(session_id, "message_sent", "publish", wall + 1, segment_id=number, stream_ms=end, count=number,
                  detail="source_final"),
        ]
        for client in clients:
            rows.append(event(session_id, "ui_rendered", "ui", wall + 30, count=number, client_id=client,
                              peer_wall_ms=wall + 30 + FAKE_OFFSET_MS))
    rows.append(event(session_id, "session_end", "session", wall))
    log_file = log_dir / f"{session_id}.jsonl"
    log_file.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    time.sleep(order["ui_linger_ms"] / 1000)
    with open(env("FAKE_ENGINE_CALLS"), "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"argv": ["linger-done"], "pid": os.getpid(), "request": None,
                                 "ready_file_present_after_linger": os.path.exists(ready_path)}) + "\n")
    if env("FAKE_WEB_EXIT_MARKER"):
        Path(env("FAKE_WEB_EXIT_MARKER")).write_text("done", encoding="utf-8")
    return emit({
        "session_id": session_id, "ended_reason": "source_ended", "error_code": None, "audio_duration_ms": duration_ms,
        "final_segment_count": len(spans), "translated_segment_count": 0, "chunks_dropped": 0, "log_path": str(log_file),
    })


def main(argv: list[str]) -> int:
    if argv[:2] != ["--mode", "cli"] or argv[2] != "--data-root":
        return emit({"code": "ERR_VALIDATION", "message": "fake engine needs --mode cli --data-root", "details": None}, 2)
    data_root, command = Path(argv[3]), argv[4]
    if command == "import-pack" and argv[5] == "--archive_path":
        return import_pack(data_root, argv[6])
    if command == "replay" and argv[5] == "--input":
        return replay(data_root, argv[6])
    if command == "replay-web" and argv[5] == "--input" and argv[7] == "--ready-file":
        return replay_web(data_root, argv[6], argv[8])
    return emit({"code": "ERR_VALIDATION", "message": "unknown fake command", "details": None}, 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
