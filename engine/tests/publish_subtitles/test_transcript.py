"""E-012 (hợp đồng 1.3.0): kho nội dung phiên của publish_subtitles và GET /subtitles/transcript. Không cần mô hình."""
from __future__ import annotations

import json
import threading
import tracemalloc

from ps_support import OTHER_SESSION_ID, SESSION_ID, item, make_router, notice, publish

from workflows.publish_subtitles.entities import SESSION_TRANSCRIPT_KEYS


def _transcript(router) -> dict:
    label, body = router.get_transcript()
    assert label == 200
    assert list(body) == list(SESSION_TRANSCRIPT_KEYS)
    return body


def _kinds(body) -> list:
    return [(m["subtitle"]["kind"], m["subtitle"]["segment_id"]) for m in body["messages"]]


def test_empty_before_any_session():
    router, _ = make_router()
    assert _transcript(router) == {"session_id": None, "last_seq": 0, "truncated": False, "messages": []}


def test_long_session_keeps_every_final_and_translation_in_order_without_partials_or_notices():
    router, _ = make_router(history_max=50)  # _history nhỏ: kho riêng vẫn đủ
    publish(router, notice())
    for segment in range(1, 3001):
        publish(router, item("source_partial", segment, "x"))
        publish(router, item("source_final", segment, f"câu {segment}"))
        publish(router, item("translation", segment, f"sentence {segment}", language="en"))
        publish(router, notice("mic_silent", "warn"))
    body = _transcript(router)
    assert body["session_id"] == SESSION_ID and body["truncated"] is False
    assert len(body["messages"]) == 6000
    assert all(m["channel"] == "subtitle" for m in body["messages"])
    seqs = [m["seq"] for m in body["messages"]]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
    assert _kinds(body)[:2] == [("source_final", 1), ("translation", 1)]
    assert body["last_seq"] == 1 + 3000 * 4 == router.last_seq
    json.dumps(body)  # tuần tự hóa được


def test_new_session_clears_the_store_and_a_notice_of_a_new_session_does_too():
    router, _ = make_router()
    publish(router, item("source_final", 1))
    publish(router, item("translation", 1, language="en"))
    publish(router, notice(session_id=OTHER_SESSION_ID))
    body = _transcript(router)
    assert body["session_id"] == OTHER_SESSION_ID and body["messages"] == []
    publish(router, item("source_final", 1, "mới", session_id=OTHER_SESSION_ID))
    assert len(_transcript(router)["messages"]) == 1


def test_stopping_a_session_keeps_the_store():
    router, _ = make_router()
    publish(router, item("source_final", 1))
    publish(router, notice("session_stopped"))
    body = _transcript(router)
    assert body["session_id"] == SESSION_ID and len(body["messages"]) == 1


def test_limit_drops_oldest_and_sets_truncated():
    router, _ = make_router(transcript_max_messages=10)
    for segment in range(1, 8):
        publish(router, item("source_final", segment))
        publish(router, item("translation", segment, language="en"))
    body = _transcript(router)
    assert body["truncated"] is True and len(body["messages"]) == 10
    assert _kinds(body)[0] == ("source_final", 3)
    publish(router, notice(session_id=OTHER_SESSION_ID))
    assert _transcript(router)["truncated"] is False


def test_snapshot_is_consistent_with_seq_under_concurrent_publishing():
    # Mọi bản tin ở đây là câu chốt: chụp nhất quán <=> last_seq đúng bằng seq cuối của messages.
    import sys

    router, _ = make_router()
    stop = threading.Event()
    interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)

    def writer():
        segment = 0
        while not stop.is_set():
            segment += 1
            publish(router, item("source_final", segment))

    thread = threading.Thread(target=writer)
    thread.start()
    try:
        for _ in range(3000):
            body = _transcript(router)
            if body["messages"]:
                assert body["last_seq"] == body["messages"][-1]["seq"]
    finally:
        stop.set()
        thread.join()
        sys.setswitchinterval(interval)


def test_snapshot_then_subscribe_with_returned_last_seq_has_no_gap_and_no_duplicate():
    router, _ = make_router()
    stop = threading.Event()
    published = []

    def writer():
        segment = 0
        while not stop.is_set():
            segment += 1
            publish(router, item("source_final", segment))
            published.append(segment)

    thread = threading.Thread(target=writer)
    thread.start()
    try:
        while len(published) < 50:
            pass
        for index in range(20):
            body = _transcript(router)
            subscriber = router.subscribe(f"c{index}", body["last_seq"])
            seen = [m["seq"] for m in body["messages"]]
            tail = []
            while True:
                message = subscriber.get(0.05)
                if message is None:
                    break
                tail.append(message["seq"])
                if len(tail) >= 20:
                    break
            router.unsubscribe(subscriber)
            assert not set(tail) & set(seen), "duplicate"
            merged = sorted(seen + tail)
            assert merged == list(range(merged[0], merged[0] + len(merged))), "gap"
    finally:
        stop.set()
        thread.join()


def test_store_adds_no_event_and_no_new_text_to_the_event_log():
    router, log = make_router()
    secret = "BÍ-MẬT-12345"
    publish(router, item("source_final", 1, secret))
    publish(router, item("translation", 1, secret, language="en"))
    count = len(log.events)
    router.get_transcript()
    assert len(log.events) == count
    assert {e["event"] for e in log.events} == {"message_sent"}


def test_log_scan_after_a_session_finds_no_text_when_log_text_is_off():
    from ps_support import FakeEventLog

    log = FakeEventLog(allow_text=False)  # log_text=false: event_log thật từ chối trường text
    router, log = make_router(log=log)
    secret = "BÍ-MẬT-67890"
    publish(router, notice())
    for segment in range(1, 30):
        publish(router, item("source_final", segment, f"{secret} {segment}"))
        publish(router, item("translation", segment, f"{secret} en {segment}", language="en"))
    router.get_transcript()
    assert log.events and all(secret not in json.dumps(e, ensure_ascii=False) for e in log.events)
    assert all(e["text"] is None for e in log.events)


def test_ram_for_10000_messages_is_measured_and_bounded():
    router, _ = make_router(history_max=1, transcript_max_messages=20000)
    tracemalloc.start()
    before = tracemalloc.take_snapshot()
    for segment in range(1, 5001):
        publish(router, item("source_final", segment, "một câu nói tiếng Việt khá dài để đo bộ nhớ thật " * 2))
        publish(router, item("translation", segment, "a fairly long English sentence used to measure real memory " * 2, language="en"))
    after = tracemalloc.take_snapshot()
    tracemalloc.stop()
    grown = sum(stat.size_diff for stat in after.compare_to(before, "filename"))
    print(f"E012_RAM_10000_MESSAGES_BYTES={grown}")
    assert len(_transcript(router)["messages"]) == 10000
    assert grown < 40 * 1024 * 1024
