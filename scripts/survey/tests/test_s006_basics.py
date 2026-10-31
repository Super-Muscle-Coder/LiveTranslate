"""S-006: MD5 check, FLAC reading, symmetric contraction expansion, resume bookkeeping."""
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s002_common as C  # noqa: E402
import s006_common as S  # noqa: E402

GOOD_MD5 = "d41d8cd98f00b204e9800998ecf8427e"      # md5 of empty input


def test_md5_match_and_mismatch(tmp_path):
    target = tmp_path / "test-clean.tar.gz"
    target.write_bytes(b"")
    text = f"{GOOD_MD5}  test-clean.tar.gz\n{'0' * 32}  dev-clean.tar.gz\n"
    assert S.verify_md5(target, text)["match"] is True
    bad = f"{'1' * 32}  test-clean.tar.gz\n"
    result = S.verify_md5(target, bad)
    assert result["match"] is False and result["expected"] == "1" * 32 and result["actual"] == GOOD_MD5


def test_md5_missing_line_is_not_a_match(tmp_path):
    target = tmp_path / "test-clean.tar.gz"
    target.write_bytes(b"x")
    result = S.verify_md5(target, f"{GOOD_MD5}  other.tar.gz\n")
    assert result["expected"] is None and result["match"] is False


def test_md5_star_binary_marker_accepted():
    assert S.expected_md5(f"{GOOD_MD5} *a.tar.gz\n", "a.tar.gz") == GOOD_MD5


def test_flac_reading_and_transcripts(tmp_path):
    chapter = tmp_path / "1089" / "134686"
    chapter.mkdir(parents=True)
    tone = (0.1 * np.sin(2 * np.pi * 440 * np.arange(16000) / 16000)).astype("float32")
    sf.write(chapter / "1089-134686-0000.flac", tone, 16000)
    sf.write(chapter / "1089-134686-0001.flac", tone[:8000], 16000)
    (chapter / "1089-134686-0000-0001.trans.txt").write_text(
        "1089-134686-0001 HE'S HERE\n1089-134686-0000 HELLO WORLD\n", encoding="utf-8")
    items = S.read_transcripts(tmp_path)
    assert [i[0] for i in items] == ["1089-134686-0000", "1089-134686-0001"]      # sorted by utterance id
    assert items[0][1:4] == ("1089", "134686", "HELLO WORLD")
    samples, rate = S.read_flac_16k(items[0][4])
    assert rate == 16000 and samples.dtype == np.float32 and len(samples) == 16000
    assert np.allclose(samples, tone, atol=1e-3)


def test_flac_resampled_to_16k(tmp_path):
    path = tmp_path / "a.flac"
    sf.write(path, np.zeros(44100, dtype="float32"), 44100)
    samples, rate = S.read_flac_16k(path)
    assert rate == 44100 and abs(len(samples) - 16000) <= 2


def test_contraction_expansion_cases():
    assert S.expand_contractions("i'll go and don't stop") == "i will go and do not stop"
    assert S.expand_contractions("it's here and we've left") == "it is here and we have left"
    assert S.expand_contractions("won't can't cannot let's") == "will not can not can not let us"
    assert S.expand_contractions("the dog's bone") == "the dog's bone"        # possessive untouched


def test_contraction_expansion_is_symmetric():
    """'I'll' in the reference and 'I will' in the hypothesis (and vice versa) both count as no error."""
    for ref, hyp in (("I'll go", "I will go"), ("I will go", "I'll go")):
        pair = S.count_errors_pair(ref, hyp)
        assert pair["errors"] == 2          # official S3 sees a difference ("i'll" vs "i" + "will")
        assert pair["errors_expanded"] == 0
    same = S.count_errors_pair("I'll go", "I'll go")
    assert same["errors"] == 0 and same["errors_expanded"] == 0
    assert same["ref_words_expanded"] == same["ref_words"] + 1


def test_official_count_is_exactly_s002_normalisation():
    pair = S.count_errors_pair("HELLO, World!", "hello world")
    assert pair["errors"] == 0 and pair["ref_words"] == 2
    direct = C.count_errors(C.normalize_text("A B C", "en"), C.normalize_text("a x c", "en"))
    assert S.count_errors_pair("A B C", "a x c")["errors"] == direct["errors"] == 1


def test_parse_published_wer():
    card = ("dataset:\n      name: LibriSpeech (clean)\n      type: librispeech_asr\n      split: test\n"
            "    metrics:\n    - name: Test WER\n      type: wer\n      value: 1.69\n")
    assert S.parse_published_wer(card) == 1.69
    assert S.parse_published_wer("nothing") is None


def test_resume_skips_done_utterances(tmp_path):
    out = tmp_path / "asr.jsonl"
    C.append_jsonl(out, [{"kind": "utterance", "utt_id": "a-1-0"}, {"kind": "run", "utt_id": "zzz"}])
    assert S.done_utterances(out) == {"a-1-0"}
    C.append_jsonl(out, [{"kind": "utterance", "utt_id": "a-1-1"}])
    assert S.done_utterances(out) == {"a-1-0", "a-1-1"}
    assert S.done_utterances(tmp_path / "missing.jsonl") == set()


def test_pooled_percent_not_mean_of_sentences():
    rows = [{"e": 1, "w": 1}, {"e": 1, "w": 99}]
    assert S.pooled_percent(rows, "e", "w") == pytest.approx(2.0)
