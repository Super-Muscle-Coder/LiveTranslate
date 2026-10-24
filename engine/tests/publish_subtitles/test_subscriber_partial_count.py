"""E-007b Việc 5 (F4): Subscriber đếm chữ tạm để push vào hàng đầy toàn câu chốt không quét cả hàng đợi trong lúc giữ khóa toàn cục."""
from __future__ import annotations

import random

from ps_support import item
from workflows.publish_subtitles import services
from workflows.publish_subtitles.entities import make_stream_message
from workflows.publish_subtitles.services import Subscriber, _is_partial


def message(seq: int, kind: str, segment_id: int = 1) -> dict:
    return make_stream_message(seq, "subtitle", 1, item(kind, segment_id, f"t{seq}"), None)


def count_partials(subscriber: Subscriber) -> int:
    return sum(_is_partial(m) for m in subscriber._items)


def test_counter_always_equals_the_partials_actually_queued():
    rng = random.Random(7)
    subscriber = Subscriber("web-1", 8)
    seq = 0
    for _ in range(4000):
        action = rng.choice(["push", "push", "push", "get", "drain", "prefill"])
        if action == "push":
            seq += 1
            subscriber.push(message(seq, rng.choice(["source_partial", "source_final", "translation"]), rng.randint(1, 3)))
        elif action == "get":
            subscriber.get(0)
        elif action == "drain":
            subscriber.drain()
        else:
            seq += 1
            subscriber.prefill([message(seq, rng.choice(["source_partial", "source_final"]))])
        assert subscriber._partials == count_partials(subscriber)


def test_pushing_to_a_full_queue_of_finals_never_scans_the_queue(monkeypatch):
    subscriber = Subscriber("web-1", 3)
    for seq in range(1, 4):
        subscriber.push(message(seq, "source_final", seq))
    scans = []
    original = services._is_partial
    monkeypatch.setattr(services, "_is_partial", lambda m: scans.append(1) or original(m))
    for seq in range(4, 60):  # hàng đầy, toàn câu chốt: bản mới vào hàng đợi vượt giới hạn
        subscriber.push(message(seq, "source_final", seq))
    # mỗi push chỉ hỏi _is_partial cho bản tin mới (một lần ở push), không cho từng phần tử đang chờ
    assert len(scans) <= 56 * 2
    assert subscriber.pending() == 59
