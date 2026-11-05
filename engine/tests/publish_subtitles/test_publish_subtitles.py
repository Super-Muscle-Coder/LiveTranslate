from __future__ import annotations

import sys
import threading

import pytest
from ps_support import SESSION_ID, FakeEventLog, item, make_router, notice, publish


def seqs(messages):
    return [m["seq"] for m in messages]


def test_seq_starts_at_one_and_messages_have_contract_shape():
    router, _ = make_router()
    sub = router.subscribe("web-1", 0)
    publish(router, notice())
    publish(router, item())
    first, second = sub.drain()
    assert (first["seq"], first["channel"], first["subtitle"]) == (1, "notice", None)
    assert first["notice"] == notice()
    assert (second["seq"], second["channel"], second["notice"]) == (2, "subtitle", None)
    assert second["subtitle"] == item()
    assert list(first) == ["seq", "channel", "engine_wall_ms", "subtitle", "notice"]
    assert second["engine_wall_ms"] > first["engine_wall_ms"]


def test_every_subscriber_receives_every_message_in_order():
    router, _ = make_router()
    subs = [router.subscribe(f"web-{i}", 0) for i in range(3)]
    for index in range(1, 6):
        publish(router, item("source_final", segment_id=index))
    for sub in subs:
        assert seqs(sub.drain()) == [1, 2, 3, 4, 5]


def test_last_seq_zero_means_only_new_messages():
    router, _ = make_router()
    publish(router, item(segment_id=1))
    sub = router.subscribe("web-1", 0)
    assert sub.drain() == []
    publish(router, item(segment_id=2))
    assert seqs(sub.drain()) == [2]


def _history_for_resume(router):
    publish(router, item("source_partial", 1, "xin"))        # 1
    publish(router, item("source_partial", 1, "xin chào"))   # 2
    publish(router, item("source_final", 1, "xin chào."))    # 3
    publish(router, item("translation", 1, "hello.", language="en"))  # 4
    publish(router, item("source_partial", 2, "tạm"))        # 5
    publish(router, item("source_partial", 2, "tạm biệt"))   # 6
    publish(router, notice("source_ended", detail=None))     # 7


def test_resume_inside_history_skips_superseded_partials():
    router, _ = make_router()
    _history_for_resume(router)
    sub = router.subscribe("web-1", 1)
    # partial 2 của câu 1 đã được chốt, partial 5 của câu 2 bị thay bởi 6.
    assert seqs(sub.drain()) == [3, 4, 6, 7]


def test_resume_from_the_middle_sends_only_what_follows():
    router, _ = make_router()
    _history_for_resume(router)
    assert seqs(router.subscribe("web-1", 4).drain()) == [6, 7]
    assert router.subscribe("web-2", 7).drain() == []


def test_resume_too_old_sends_finals_and_translations_still_in_history():
    router, _ = make_router(history_max=5)
    _history_for_resume(router)  # lịch sử còn 3..7
    sub = router.subscribe("web-1", 1)  # cần 2.. nhưng cũ nhất là 3
    assert seqs(sub.drain()) == [3, 4]
    # last_seq lớn hơn seq hiện có (giao diện nhớ từ lần chạy engine trước) cũng coi là quá cũ.
    assert seqs(router.subscribe("web-2", 999).drain()) == [3, 4]


def test_slow_subscriber_loses_only_old_partials_never_finals():
    router, log = make_router(subscriber_queue_max=5)
    slow = router.subscribe("slow", 0)
    fast = router.subscribe("fast", 0)
    expected_kept = []
    fast_seen = []
    for segment in range(1, 31):
        publish(router, item("source_partial", segment, "chữ tạm"))
        publish(router, item("source_partial", segment, "chữ tạm dài hơn"))
        publish(router, item("source_final", segment, "câu chốt"))
        publish(router, item("translation", segment, "final", language="en"))
        expected_kept += [("source_final", segment), ("translation", segment)]
        fast_seen += fast.drain()
    got = slow.drain()
    kept = [(m["subtitle"]["kind"], m["subtitle"]["segment_id"]) for m in got if m["subtitle"]["kind"] != "source_partial"]
    assert kept == expected_kept
    assert seqs(got) == sorted(seqs(got))
    assert sum(1 for m in got if m["subtitle"]["kind"] == "source_partial") <= 5
    assert len(fast_seen) == 120
    assert log.of("queue_replaced") and all(e["count"] >= 1 for e in log.of("queue_replaced"))
    assert sum(e["count"] for e in log.of("queue_replaced")) == 120 - len(got)


def test_full_queue_of_finals_drops_incoming_partial_but_not_finals():
    router, log = make_router(subscriber_queue_max=3)
    sub = router.subscribe("web-1", 0)
    for segment in range(1, 6):
        publish(router, item("source_final", segment))
    publish(router, item("source_partial", 6, "tạm"))
    publish(router, notice("mic_lost", "warn"))
    messages = sub.drain()
    assert [m["subtitle"]["kind"] if m["subtitle"] else m["notice"]["code"] for m in messages] == ["source_final"] * 5 + ["mic_lost"]
    assert [e["count"] for e in log.of("queue_replaced")] == [1]


def test_concurrent_publishers_get_unique_gapless_seq():
    router, log = make_router(subscriber_queue_max=100_000, history_max=100_000)
    sub = router.subscribe("web-1", 0)
    threads_n, per_thread = 8, 250
    barrier = threading.Barrier(threads_n)

    def worker(index):
        barrier.wait()
        for n in range(per_thread):
            router.publish_item(item("source_final", segment_id=index * per_thread + n + 1))

    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(threads_n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        sys.setswitchinterval(old)
    total = threads_n * per_thread
    got = seqs(sub.drain())
    assert got == list(range(1, total + 1))
    sent = log.of("message_sent")
    assert sorted(e["count"] for e in sent) == list(range(1, total + 1))
    assert router.last_seq == total


def test_message_sent_is_logged_for_every_message_even_without_subscribers():
    router, log = make_router()
    publish(router, item("source_partial", 1, "xin"))
    publish(router, item("source_final", 1, "xin chào.", stream_ms=900))
    publish(router, item("translation", 1, "hello.", stream_ms=900, language="en"))
    publish(router, notice("mic_lost", "warn", stream_ms=1500))
    sent = log.of("message_sent")
    assert [(e["stage"], e["session_id"], e["segment_id"], e["stream_ms"], e["count"], e["detail"], e["text"]) for e in sent] == [
        ("publish", SESSION_ID, 1, 1000, 1, "source_partial", "xin"),
        ("publish", SESSION_ID, 1, 900, 2, "source_final", "xin chào."),
        ("publish", SESSION_ID, 1, 900, 3, "translation", "hello."),
        ("publish", SESSION_ID, None, 1500, 4, "notice:mic_lost", None),
    ]


def test_text_is_not_logged_when_the_session_does_not_log_text():
    router, log = make_router(log=FakeEventLog(allow_text=False))
    publish(router, item("source_final", 1, "bí mật"))
    publish(router, item("translation", 1, "secret", language="en"))
    sent = log.of("message_sent")
    assert len(sent) == 2 and all(e["text"] is None for e in sent)
    assert [e["count"] for e in sent] == [1, 2]


def test_event_log_failure_does_not_break_publishing(capfd):
    router, _ = make_router(log=FakeEventLog(fail=True))
    sub = router.subscribe("web-1", 0)
    publish(router, item())
    publish(router, item(segment_id=2))
    assert seqs(sub.drain()) == [1, 2]
    assert capfd.readouterr().err.count("event log failed") == 1


def test_get_waits_for_a_message_and_close_wakes_the_waiter():
    router, _ = make_router()
    sub = router.subscribe("web-1", 0)
    assert sub.get(0.01) is None
    result = []
    waiter = threading.Thread(target=lambda: result.append(sub.get(5)))
    waiter.start()
    publish(router, item())
    waiter.join(5)
    assert result[0]["seq"] == 1
    closer = threading.Thread(target=lambda: result.append(sub.get(5)))
    closer.start()
    router.unsubscribe(sub)
    closer.join(5)
    assert result[1] is None and sub.closed


def test_resubscribing_with_the_same_client_id_closes_the_old_subscriber():
    router, _ = make_router()
    old = router.subscribe("web-1", 0)
    new = router.subscribe("web-1", 0)
    assert old.closed and not new.closed
    publish(router, item())
    assert old.drain() == [] and seqs(new.drain()) == [1]


@pytest.mark.parametrize("mutate", [
    lambda i: i.pop("text"),
    lambda i: i.update(extra=1),
    lambda i: i.update(kind="caption"),
    lambda i: i.update(segment_id=0),
    lambda i: i.update(language="vie"),
    lambda i: i.update(session_id="bad"),
    lambda i: i.update(stable_prefix_chars=3),       # source_final phải null
    lambda i: i.update(stream_ms=-1),
])
def test_malformed_display_item_is_a_value_error_and_not_numbered(mutate):
    router, log = make_router()
    bad = item()
    mutate(bad)
    with pytest.raises(ValueError):
        router.publish_item(bad)
    assert router.last_seq == 0 and log.events == []


def test_partial_needs_a_prefix_count():
    router, _ = make_router()
    bad = item("source_partial")
    bad["stable_prefix_chars"] = None
    with pytest.raises(ValueError):
        router.publish_item(bad)


@pytest.mark.parametrize("mutate", [
    lambda n: n.pop("detail"),
    lambda n: n.update(extra=1),
    lambda n: n.update(code="made_up"),
    lambda n: n.update(level="fatal"),
    lambda n: n.update(stream_ms=-5),
    lambda n: n.update(detail=5),
])
def test_malformed_notice_is_a_value_error(mutate):
    router, _ = make_router()
    bad = notice()
    mutate(bad)
    with pytest.raises(ValueError):
        router.publish_notice(bad)
    assert router.last_seq == 0


def test_invalid_subscribe_arguments_are_rejected():
    router, _ = make_router()
    for client_id, last_seq in (("", 0), ("UPPER", 0), ("a" * 65, 0), ("web-1", -1), ("web-1", True), ("web-1", "0")):
        with pytest.raises(ValueError):
            router.subscribe(client_id, last_seq)


def test_published_subtitle_only_carries_contract_keys():
    router, _ = make_router()
    sub = router.subscribe("web-1", 0)
    publish(router, item())
    (message,) = sub.drain()
    assert set(message["subtitle"]) == {"session_id", "lane_id", "kind", "segment_id", "language", "text", "stable_prefix_chars", "stream_ms"}
