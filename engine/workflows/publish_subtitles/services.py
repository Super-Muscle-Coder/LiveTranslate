# ===WCA-CHECKPOINT-START===
# workflow: publish_subtitles
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-05#E014b
# last_updated_at: 2026-11-05T11:00:00+07:00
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
#   - id: publish_subtitles-EXP-005
#     content: >
#       Subscriber đếm số chữ tạm đang chờ (_partials): push vào hàng đầy toàn câu chốt/bản dịch không quét cả hàng đợi trong lúc giữ khóa
#       toàn cục. Đo F4 (E-007b): trước khi sửa, 8 người nhận (4 chậm) p50 0,446 ms so với 0,169 ms khi cả 8 nhanh; sau sửa 0,129 ms.
#       Người nhận chậm vẫn có thể làm hàng đợi riêng của nó dài bằng câu chốt (hợp đồng: câu chốt không bao giờ bị bỏ); lớp WebSocket
#       đóng người nhận treo sau ws_send_timeout_s nên hàng đợi đó không sống lâu.
#   - id: publish_subtitles-EXP-006
#     content: >
#       acknowledge_render và probe_clock không giữ khóa toàn cục và không đụng lịch sử. probe_clock không truyền session_id cho event_log:
#       event_log tự gắn phiên đang mở hoặc null. render_ack mang session_id của chính bản tin. Sai hình dạng: render_ack là ValueError
#       (hợp đồng chỉ có nhãn 200, lớp WebSocket bỏ và ghi một dòng), probe_clock là (400, ERR_VALIDATION).
#   - id: publish_subtitles-EXP-007
#     content: >
#       E-012 (hợp đồng 1.3.0): kho nội dung phiên _transcript riêng với _history (_history gồm chữ tạm, 2000 bản tin, chung mọi phiên).
#       Chỉ câu chốt + bản dịch của _transcript_session; bản tin (kể cả notice) của session_id khác xóa kho; dừng phiên không xóa.
#       Cập nhật trong _publish (cùng khóa với _seq) nên get_transcript chụp messages và last_seq nhất quán. Giới hạn transcript_max_messages
#       (deque maxlen): đầy thì bỏ cũ nhất và truncated = true. Chỉ RAM, không vào nhật ký (quy ước 6); message_sent không đổi.
#   - id: publish_subtitles-EXP-E014b
#     content: >
#       E-014b: display_item mang lane_id (kiểm số nguyên >= 1 ở Routers), notice_code thêm lane_ready, lane_switched. Khóa chống chữ tạm/chốt vẫn là (session_id, segment_id) vì segment_id duy nhất toàn phiên; transcript giữ mọi làn.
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
#   - claim: >
#       render_ack và clock_probe đúng hình dạng, ghi đúng sự kiện và trường; đo F4.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\publish_subtitles -q ; engine\.venv\Scripts\python engine\tests\publish_subtitles\measure_f4.py
#     result: >
#       test_ui_endpoints 38 passed. F4 sau sửa (2000 câu chốt, nhật ký thật, 12 nhân logic): trong tiến trình 8 người nhận (4 chậm)
#       p50 0,129 / p99 0,299 / max 0,860 ms; WebSocket 8 người nhận (4 chậm) p50 0,164 / p99 0,783 / max 3,271 ms.
#     recorded_at: 2026-10-24T11:30:00+07:00
#
# NOTES:
#   - content: >
#       P1-P4 hiện thực. Chọn thêm: bản tin là đối tượng dùng chung giữa lịch sử và mọi người nhận (bên nhận không được sửa);
#       lịch sử nối lại không bị giới hạn bởi subscriber_queue_max; subscribe/unsubscribe/last_seq là API nội bộ (không phải điểm
#       hợp đồng) cho E-007; Router chỉ kiểm hình dạng (ValueError vì hợp đồng không có 400) và áp luật stable_prefix_chars: số
#       với source_partial, null với loại khác.
#     written_at: 2026-10-23
#   - content: >
#       E-007b đã làm: WebSocket (cross_cutting/web_server/subtitles_ws.py gọi subscribe/unsubscribe/acknowledge_render), render_ack, probe_clock.
#       Cho giao diện (U-001): F5, không giả định session_ready đến trước source_ended với tệp rất ngắn; client_id 1..64 ký tự a-z0-9-.
#     written_at: 2026-10-24
#   - content: >
#       E-009b R5: wait_for_subscriber(timeout_ms) cho engine replay-web: _connected (client_id -> (thứ tự kết nối, người nhận)) theo
#       subscribe/unsubscribe, _probed_offsets (lượt hỏi giờ gần nhất theo client_id) theo probe_clock; Condition riêng _ui_cond,
#       KHÔNG dùng khóa toàn cục (đường phát giữ khóa đó). Điều kiện: vừa đang kết nối vừa đã hỏi giờ (thứ tự bất kỳ); trả giao diện
#       kết nối sớm nhất thỏa điều kiện; hết hạn -> 503. notice_code thêm session_stopped. Lượt hỏi giờ trước phiên ghi
#       clock_offset_estimated với session_id null.
#     written_at: 2026-10-27
#   - content: >
#       E-014b (cloud, Linux, Python 3.13.18): mọi thay đổi theo plan session022; test mới nằm cạnh test của workflow. Chưa kiểm trên Windows, chưa kiểm với gói và mô hình thật.
#     written_at: 2026-11-05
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
MS_PER_SECOND = 1000.0
STAGE_UI = "ui"
STAGE_SESSION = "session"
EVENT_UI_RENDERED = "ui_rendered"
EVENT_CLOCK_OFFSET = "clock_offset_estimated"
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
        self._partials = 0  # số chữ tạm đang chờ: để push không quét cả hàng đợi (toàn finals) khi hàng đầy, trong lúc giữ khóa toàn cục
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
            if not self._items:
                return None
            message = self._items.popleft()
            self._partials -= _is_partial(message)
            return message

    def drain(self) -> list:
        with self._cond:
            items = list(self._items)
            self._items.clear()
            self._partials = 0
            return items

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()

    def prefill(self, messages: list) -> None:
        with self._cond:
            self._items.extend(messages)
            self._partials += sum(_is_partial(message) for message in messages)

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
            self._partials += _is_partial(message)
            self._cond.notify()
            return dropped

    def _drop_one_partial(self, incoming: dict) -> bool:
        if self._partials == 0:
            return False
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
        self._partials -= 1
        return True


class PublishSubtitlesService:
    def __init__(self, config: PublishSubtitlesConfig, event_log, clock) -> None:
        self._config = config
        self._event_log = event_log
        self._clock = clock
        self._lock = threading.Lock()
        self._seq = 0
        self._history: deque = deque(maxlen=config.history_max)
        # Kho nội dung phiên (1.3.0): chỉ câu chốt + bản dịch của _transcript_session, chỉ RAM (quy ước 6). Cập nhật trong cùng khóa với _seq.
        self._transcript: deque = deque(maxlen=config.transcript_max_messages)
        self._transcript_session: str | None = None
        self._transcript_truncated = False
        self._subscribers: dict[str, Subscriber] = {}
        # engine replay-web (R5): giao diện đang kết nối (client_id -> (thứ tự kết nối, người nhận)) và lượt hỏi giờ gần nhất của từng client_id.
        # Điều kiện chờ riêng với khóa toàn cục: _publish giữ khóa toàn cục khi đẩy bản tin, người chờ không được làm chậm nó.
        self._ui_cond = threading.Condition()
        self._connected: dict[str, tuple[int, Subscriber]] = {}
        self._probed_offsets: dict[str, int] = {}
        self._connection_counter = 0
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
            with self._ui_cond:
                self._connection_counter += 1
                self._connected[client_id] = (self._connection_counter, subscriber)
                self._ui_cond.notify_all()
            return subscriber

    def unsubscribe(self, subscriber: Subscriber) -> None:
        with self._lock:
            if self._subscribers.get(subscriber.client_id) is subscriber:
                del self._subscribers[subscriber.client_id]
        with self._ui_cond:
            entry = self._connected.get(subscriber.client_id)
            if entry is not None and entry[1] is subscriber:
                del self._connected[subscriber.client_id]
                self._ui_cond.notify_all()
        subscriber.close()

    def wait_for_subscriber(self, timeout_ms: int) -> dict | None:
        """Chặn tới khi có một client_id đang kết nối VÀ đã hỏi giờ ít nhất một lần; trả giao diện kết nối sớm nhất thỏa điều kiện
        (clock_offset_ms = lượt hỏi gần nhất của nó). None khi hết hạn. Chờ bằng Condition, không vòng chờ bận."""
        with self._ui_cond:
            self._ui_cond.wait_for(lambda: self._ready_subscriber() is not None, timeout_ms / MS_PER_SECOND)
            return self._ready_subscriber()

    def _ready_subscriber(self) -> dict | None:
        ready = [(order, client_id) for client_id, (order, _) in self._connected.items() if client_id in self._probed_offsets]
        if not ready:
            return None
        _, client_id = min(ready)
        return {"client_id": client_id, "clock_offset_ms": self._probed_offsets[client_id]}

    @property
    def last_seq(self) -> int:
        with self._lock:
            return self._seq

    def get_transcript(self) -> dict:
        """GET /subtitles/transcript: chụp kho và _seq trong cùng một lần giữ khóa nên last_seq nhất quán với messages."""
        with self._lock:
            return {
                "session_id": self._transcript_session, "last_seq": self._seq,
                "truncated": self._transcript_truncated, "messages": list(self._transcript),
            }

    # ---- hai điểm giao tiếp của giao diện (WS-MSG render_ack, POST /clock/probe) ----

    def acknowledge_render(self, ack: dict) -> None:
        """Giao diện báo đã vẽ bản tin seq: ghi ui_rendered. Không giữ khóa toàn cục; lỗi nhật ký chỉ cảnh báo một lần."""
        self._safe_emit(
            STAGE_UI, EVENT_UI_RENDERED, session_id=ack["session_id"], count=ack["seq"],
            peer_wall_ms=ack["rendered_wall_ms"], client_id=ack["client_id"],
        )

    def probe_clock(self, probe: dict) -> dict:
        """Một lượt hỏi đáp đồng hồ. clock_offset_ms = client_wall_ms - engine_wall_ms (một chiều, gồm độ trễ gửi).
        session_id không truyền: event_log tự gắn phiên đang mở, hoặc null khi không có phiên."""
        engine_wall_ms = self._clock.wall_ms()
        offset = probe["client_wall_ms"] - engine_wall_ms
        self._safe_emit(STAGE_SESSION, EVENT_CLOCK_OFFSET, client_id=probe["client_id"], clock_offset_ms=offset)
        with self._ui_cond:
            self._probed_offsets[probe["client_id"]] = offset
            self._ui_cond.notify_all()
        return {"client_wall_ms": probe["client_wall_ms"], "engine_wall_ms": engine_wall_ms}

    # ---- nội bộ ----

    def _safe_emit(self, stage: str, event: str, **fields) -> None:
        try:
            self._event_log.emit(stage, event, **fields)
        except Exception as exc:
            if "event_log" not in self._warned:
                self._warned.add("event_log")
                _warn(f"event log failed ({type(exc).__name__}); further failures are silent")

    def _publish(self, channel: str, subtitle: dict | None, notice: dict | None) -> None:
        with self._lock:
            self._seq += 1
            message = make_stream_message(self._seq, channel, self._clock.wall_ms(), subtitle, notice)
            self._history.append(message)
            self._record_transcript(message)
            dropped = 0
            for client_id, subscriber in list(self._subscribers.items()):
                if subscriber.closed:
                    del self._subscribers[client_id]
                    continue
                dropped += subscriber.push(message)
            self._log_sent(message)
            if dropped:
                self._emit(message, "queue_replaced", count=dropped)

    def _record_transcript(self, message: dict) -> None:
        """Gọi trong khóa toàn cục. Bản tin của phiên khác (kể cả notice) xóa kho; chỉ câu chốt và bản dịch được giữ."""
        item = message["subtitle"] if message["subtitle"] is not None else message["notice"]
        if item["session_id"] != self._transcript_session:
            self._transcript.clear()
            self._transcript_session = item["session_id"]
            self._transcript_truncated = False
        subtitle = message["subtitle"]
        if subtitle is None or subtitle["kind"] not in (KIND_FINAL, KIND_TRANSLATION):
            return
        if len(self._transcript) == self._transcript.maxlen:
            self._transcript_truncated = True
        self._transcript.append(message)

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
