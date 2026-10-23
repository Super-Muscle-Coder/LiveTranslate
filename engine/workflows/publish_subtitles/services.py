# ===WCA-CHECKPOINT-START===
# workflow: publish_subtitles
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-23#006
# last_updated_at: 2026-10-23T18:35:00+07:00
#
# EXPERIENCES:
#   - id: publish_subtitles-EXP-001
#     content: >
#       Một khóa duy nhất bao việc đánh số seq, ghi lịch sử, đẩy tới người nhận và ghi message_sent: nhờ vậy seq không trùng,
#       không nhảy và thứ tự dòng message_sent trong nhật ký đúng thứ tự seq dù nhiều luồng phát. Người nhận có khóa riêng
#       (Condition) và không bao giờ lấy khóa chung nên người nhận chậm không chặn người phát.
#   - id: publish_subtitles-EXP-002
#     content: >
#       Hàng đợi người nhận giới hạn chỉ áp cho chữ tạm: khi đầy bỏ chữ tạm cũ của cùng câu trước, không có thì chữ tạm cũ nhất;
#       nếu không còn chữ tạm nào để bỏ mà bản tin vào là chữ tạm thì bỏ chính nó. Câu chốt, bản dịch, thông báo luôn được thêm
#       (hàng đợi vượt giới hạn). Mỗi lần bỏ ghi queue_replaced với count = số bị bỏ.
#   - id: publish_subtitles-EXP-003
#     content: >
#       message_sent mang text khi phiên bật log_text: Services không biết cờ, nên thử emit kèm text rồi lùi về không text nếu
#       event_log từ chối, và nhớ kết quả theo session_id (một lần thử mỗi phiên). Lỗi ghi nhật ký không bao giờ làm hỏng việc
#       phát (cảnh báo stderr một lần).
#   - id: publish_subtitles-EXP-004
#     content: >
#       Nối lại (subscribe(client_id, last_seq)): last_seq=0 chỉ bản tin mới; còn trong lịch sử thì gửi từ last_seq+1 bỏ chữ
#       tạm đã chốt hoặc đã bị chữ tạm mới hơn thay; quá cũ hoặc lớn hơn seq hiện có (giao diện nhớ từ lần chạy engine trước)
#       thì chỉ gửi câu chốt và bản dịch còn trong lịch sử. Đăng ký lại cùng client_id đóng người nhận cũ.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test publish_subtitles (hình dạng, thứ tự seq, nhiều người nhận, ba trường hợp nối lại, người nhận chậm, 8 luồng x 250
#       bản tin với switchinterval 1e-6, message_sent cho mọi bản tin, lỗi nhật ký) xanh và các phép cắn bị bắt.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\publish_subtitles engine\tests\contract\test_publish_subtitles_contract.py -q
#     result: >
#       Trong 192 passed của cả làn, 3 lần liên tiếp (23/10/2026). Phép cắn đều đỏ: bỏ khóa seq (test 8 luồng), bỏ câu chốt khi
#       đầy, không giới hạn chữ tạm, không ghi queue_replaced, giữ chữ tạm đã bị thay khi nối lại, quá cũ gửi cả chữ tạm,
#       message_sent chỉ ghi khi có người nhận.
#     recorded_at: 2026-10-23T18:32:00+07:00
#
# NOTES:
#   - content: >
#       P1-P4 hiện thực. Chọn thêm: bản tin là đối tượng dùng chung giữa lịch sử và mọi người nhận (bên nhận không được sửa);
#       lịch sử nối lại không bị giới hạn bởi subscriber_queue_max; subscribe/unsubscribe/last_seq là API nội bộ (không phải điểm
#       hợp đồng) cho E-007; Router chỉ kiểm hình dạng (ValueError vì hợp đồng không có 400) và áp luật stable_prefix_chars: số
#       với source_partial, null với loại khác.
#     written_at: 2026-10-23
#   - content: >
#       Cần từ làn khác (E-007): bọc subscriber thành WebSocket (đọc Subscriber.get trong luồng riêng hoặc executor, gọi
#       unsubscribe khi ngắt), render_ack -> sự kiện ui_rendered và probe_clock chưa làm; kiểm token/Host/Origin ở lớp máy chủ.
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import sys
import threading
from collections import deque

from .entities import (
    CHANNEL_NOTICE,
    CHANNEL_SUBTITLE,
    KIND_FINAL,
    KIND_PARTIAL,
    KIND_TRANSLATION,
    PublishSubtitlesConfig,
    make_stream_message,
)

STAGE_PUBLISH = "publish"
NOTICE_DETAIL_PREFIX = "notice:"


def _warn(message: str) -> None:
    print(f"publish_subtitles: {message}", file=sys.stderr)


def _partial_key(message: dict) -> tuple:
    subtitle = message["subtitle"]
    return subtitle["session_id"], subtitle["segment_id"]


def _is_partial(message: dict) -> bool:
    return message["subtitle"] is not None and message["subtitle"]["kind"] == KIND_PARTIAL


class Subscriber:
    """Hàng đợi của một người nhận (P3). Chữ tạm cũ có thể bị bỏ khi đầy; câu chốt, bản dịch, thông báo thì không.

    Bản tin là đối tượng dùng chung giữa các người nhận và lịch sử: bên nhận không được sửa.
    """

    def __init__(self, client_id: str, queue_max: int) -> None:
        self.client_id = client_id
        self._queue_max = queue_max
        self._cond = threading.Condition()
        self._items: deque = deque()
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    def pending(self) -> int:
        with self._cond:
            return len(self._items)

    def get(self, timeout_s: float | None = None) -> dict | None:
        """Bản tin kế tiếp theo thứ tự seq; None khi hết hạn chờ hoặc đã đóng và hết bản tin."""
        with self._cond:
            if not self._items and not self._closed:
                self._cond.wait(timeout_s)
            return self._items.popleft() if self._items else None

    def drain(self) -> list:
        with self._cond:
            items = list(self._items)
            self._items.clear()
            return items

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()

    def prefill(self, messages: list) -> None:
        with self._cond:
            self._items.extend(messages)

    def push(self, message: dict) -> int:
        """Đưa bản tin vào hàng đợi; trả số chữ tạm bị bỏ (kể cả chính bản tin nếu là chữ tạm mà hàng đầy chỉ có loại không được bỏ)."""
        with self._cond:
            if self._closed:
                return 0
            dropped = 0
            if len(self._items) >= self._queue_max:
                if self._drop_one_partial(message):
                    dropped = 1
                elif _is_partial(message):
                    return 1
            self._items.append(message)
            self._cond.notify()
            return dropped

    def _drop_one_partial(self, incoming: dict) -> bool:
        victim = None
        if _is_partial(incoming):
            key = _partial_key(incoming)
            for index, item in enumerate(self._items):
                if _is_partial(item) and _partial_key(item) == key:
                    victim = index
                    break
        if victim is None:
            for index, item in enumerate(self._items):
                if _is_partial(item):
                    victim = index
                    break
        if victim is None:
            return False
        del self._items[victim]
        return True


class PublishSubtitlesService:
    def __init__(self, config: PublishSubtitlesConfig, event_log, clock) -> None:
        self._config = config
        self._event_log = event_log
        self._clock = clock
        self._lock = threading.Lock()
        self._seq = 0
        self._history: deque = deque(maxlen=config.history_max)
        self._subscribers: dict[str, Subscriber] = {}
        self._text_state: tuple[str, bool] | None = None
        self._warned: set[str] = set()

    # ---- hai điểm giao tiếp trong tiến trình ----

    def publish_item(self, item: dict) -> None:
        self._publish(CHANNEL_SUBTITLE, item, None)

    def publish_notice(self, notice: dict) -> None:
        self._publish(CHANNEL_NOTICE, None, notice)

    # ---- API nội bộ cho E-007 (không phải điểm hợp đồng) ----

    def subscribe(self, client_id: str, last_seq: int) -> Subscriber:
        with self._lock:
            previous = self._subscribers.pop(client_id, None)
            if previous is not None:
                previous.close()
            subscriber = Subscriber(client_id, self._config.subscriber_queue_max)
            if last_seq > 0:
                subscriber.prefill(self._resume_messages(last_seq))
            self._subscribers[client_id] = subscriber
            return subscriber

    def unsubscribe(self, subscriber: Subscriber) -> None:
        with self._lock:
            if self._subscribers.get(subscriber.client_id) is subscriber:
                del self._subscribers[subscriber.client_id]
        subscriber.close()

    @property
    def last_seq(self) -> int:
        with self._lock:
            return self._seq

    # ---- nội bộ ----

    def _publish(self, channel: str, subtitle: dict | None, notice: dict | None) -> None:
        with self._lock:
            self._seq += 1
            message = make_stream_message(self._seq, channel, self._clock.wall_ms(), subtitle, notice)
            self._history.append(message)
            dropped = 0
            for client_id, subscriber in list(self._subscribers.items()):
                if subscriber.closed:
                    del self._subscribers[client_id]
                    continue
                dropped += subscriber.push(message)
            self._log_sent(message)
            if dropped:
                self._emit(message, "queue_replaced", count=dropped)

    def _resume_messages(self, last_seq: int) -> list:
        history = list(self._history)
        if not history or last_seq == self._seq:
            return []
        if last_seq < self._seq and last_seq + 1 >= history[0]["seq"]:
            window = [m for m in history if m["seq"] > last_seq]
            finalized = {_partial_key(m) for m in window if m["subtitle"] is not None and m["subtitle"]["kind"] == KIND_FINAL}
            latest_partial = {_partial_key(m): m["seq"] for m in window if _is_partial(m)}
            return [
                m for m in window
                if not _is_partial(m) or (_partial_key(m) not in finalized and latest_partial[_partial_key(m)] == m["seq"])
            ]
        return [
            m for m in history
            if m["subtitle"] is not None and m["subtitle"]["kind"] in (KIND_FINAL, KIND_TRANSLATION)
        ]

    def _log_sent(self, message: dict) -> None:
        subtitle, notice = message["subtitle"], message["notice"]
        item = subtitle if subtitle is not None else notice
        detail = subtitle["kind"] if subtitle is not None else NOTICE_DETAIL_PREFIX + notice["code"]
        fields = {
            "segment_id": subtitle["segment_id"] if subtitle is not None else None,
            "stream_ms": item["stream_ms"], "count": message["seq"], "detail": detail,
        }
        text = subtitle["text"] if subtitle is not None else None
        session_id = item["session_id"]
        known = self._text_state[1] if self._text_state and self._text_state[0] == session_id else None
        if text is not None and known is not False:
            try:
                self._event_log.emit(STAGE_PUBLISH, "message_sent", session_id=session_id, text=text, **fields)
                self._text_state = (session_id, True)
                return
            except Exception:
                self._text_state = (session_id, False)
        self._emit(message, "message_sent", **fields)

    def _emit(self, message: dict, event: str, **fields) -> None:
        item = message["subtitle"] if message["subtitle"] is not None else message["notice"]
        try:
            self._event_log.emit(STAGE_PUBLISH, event, session_id=item["session_id"], **fields)
        except Exception as exc:
            if "event_log" not in self._warned:
                self._warned.add("event_log")
                _warn(f"event log failed ({type(exc).__name__}); further failures are silent")
