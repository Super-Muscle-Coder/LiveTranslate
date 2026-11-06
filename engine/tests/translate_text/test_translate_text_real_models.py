"""translate_text với gói dịch thật. Bỏ qua mặc định; bật bằng LT_PACKS_DIR=<thư mục chứa mt-envit5-1.0.0.zip> và -m models.

Ngôn ngữ trong test chỉ là dữ liệu mẫu; câu thử do agent E-005 tự viết, không lấy từ bộ dữ liệu thử D-1.
"""
from __future__ import annotations

import json
import os
import statistics
import zipfile
from pathlib import Path

import pytest

from tt_support import (
    EN_VI,
    VI_EN,
    FakeClock,
    FakeEventLog,
    Harness,
    SESSION_ID,
    begin_payload,
    unwrap,
    hop,
    make_config,
    request_payload,
)
from workflows.translate_text.routers import TranslateTextRouter

PACKS_DIR = os.environ.get("LT_PACKS_DIR")
PACK_ZIP = "mt-envit5-1.0.0.zip"

pytestmark = [
    pytest.mark.models,
    pytest.mark.skipif(not PACKS_DIR or not (Path(PACKS_DIR or ".") / PACK_ZIP).is_file(),
                       reason=f"set LT_PACKS_DIR to the folder that holds {PACK_ZIP}"),
]

VI_SENTENCES = [
    "Hôm nay trời đẹp và chúng tôi đi dạo ở công viên.",
    "Xin hãy cho tôi biết cuộc họp bắt đầu lúc mấy giờ.",
    "Cảm ơn các bạn đã lắng nghe bài trình bày của tôi.",
    "Chúng ta cần kiểm tra lại số liệu trước khi gửi báo cáo.",
    "Em có thể giải thích lại phần cuối của bài giảng được không?",
]
EN_SENTENCES = [
    "The weather is nice today and we walked in the park.",
    "Please tell me what time the meeting starts.",
    "Thank you all for listening to my presentation.",
    "We need to check the numbers again before we send the report.",
    "Could you explain the last part of the lecture again?",
]


@pytest.fixture(scope="module")
def pack_info(tmp_path_factory):
    root = tmp_path_factory.mktemp("real_pack")
    with zipfile.ZipFile(Path(PACKS_DIR) / PACK_ZIP) as archive:
        archive.extractall(root)
    (files_dir,) = [p for p in root.iterdir() if p.is_dir()]
    manifest = json.loads((files_dir / "manifest.json").read_text(encoding="utf-8"))
    keys = ("pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode",
            "needs_punctuation", "recommended_threads", "glossary_file")
    return {**{k: manifest[k] for k in keys}, "files_dir": str(files_dir)}


class Real:
    def __init__(self, user_glossary=None):
        self.log = FakeEventLog()
        self.clock = FakeClock()
        self.user_glossary = user_glossary or {}
        self.router = TranslateTextRouter(
            make_config(), self.log, self.lookup, lambda: (200, {"glossary_enabled": True}),
        )

    def lookup(self, direction):
        pairs = self.user_glossary.get((direction["source_lang"], direction["target_lang"]), [])
        return 200, {"direction": direction,
                     "entries": [{"source_term": s, "target_term": t} for s, t in pairs]}

    def begin(self, hops, **kwargs):
        return self.router.begin_translation(begin_payload(hops, **kwargs))

    def say(self, text, segment_id=1):
        return unwrap(self.router.translate_sentence(request_payload(text, segment_id)))

    def end(self):
        return self.router.end_translation({"session_id": SESSION_ID, "lane_id": 1})


@pytest.mark.parametrize("direction,sentences", [(VI_EN, VI_SENTENCES), (EN_VI, EN_SENTENCES)])
def test_translates_five_sentences_deterministically(pack_info, direction, sentences, capsys):
    real = Real()
    assert real.begin([hop(direction, pack_info)], log_text=True) == (200, None)
    outputs = []
    with capsys.disabled():
        print()
        for index, sentence in enumerate(sentences, start=1):
            first = real.say(sentence, index)
            second = real.say(sentence, index)
            assert first[0] == 200 and first == second          # greedy: hai lần cho cùng kết quả
            text = first[1]["text"]
            # ascii(): console-encoding independent (cp1258 cannot encode every Vietnamese letter)
            print(f"  {direction['source_lang']}->{direction['target_lang']}: {ascii(sentence)} => {ascii(text)}")
            assert text and not text.startswith(("vi: ", "en: "))
            assert first[1]["target_lang"] == direction["target_lang"]
            outputs.append(text)
    assert len(set(outputs)) == len(outputs)
    real.end()


@pytest.mark.parametrize("direction,sentence,term,target", [
    (VI_EN, "Hôm nay chúng ta học về học máy trong y tế.", "học máy", "machine learning"),
    (EN_VI, "Today we study machine learning in healthcare.", "machine learning", "học máy"),
])
def test_user_term_appears_exactly_in_the_translation(pack_info, direction, sentence, term, target):
    real = Real(user_glossary={(direction["source_lang"], direction["target_lang"]): [(term, target)]})
    real.begin([hop(direction, pack_info)])
    code, body = real.say(sentence)
    assert code == 200 and target in body["text"]
    assert real.log.of("placeholder_broken") == []
    assert "TERM" not in body["text"]


def test_two_hops_on_one_pack_load_once_and_log_the_time(pack_info, capsys):
    real = Real()
    assert real.begin([hop(VI_EN, pack_info), hop(EN_VI, pack_info)]) == (200, None)
    assert len(real.log.of("pack_loaded")) == 1
    code, body = real.say(VI_SENTENCES[0])
    assert code == 200 and body["text"] and body["target_lang"] == "vi"
    (done,) = real.log.of("translate_done")
    assert done["value_ms"] is not None and done["count"] == 2 and done["text"] is None
    assert capsys.readouterr().err == ""


def test_median_translation_time_for_the_notes(pack_info, capsys):
    """Số tham khảo cho NOTES: thời gian trung vị một câu, một chặng, không giới hạn nhân."""
    import time

    real = Real()
    real.begin([hop(VI_EN, pack_info)])
    times = []
    for index, sentence in enumerate(VI_SENTENCES * 2, start=1):
        started = time.perf_counter()
        assert real.say(sentence, index)[0] == 200
        times.append((time.perf_counter() - started) * 1000)
    with capsys.disabled():
        print(f"\n  median one-sentence translation: {statistics.median(times):.0f} ms over {len(times)} sentences")
    assert statistics.median(times) > 0
