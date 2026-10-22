import csv
import json
import re
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
import yaml

import dt
from conftest import FakeConsole, FakeRecorder, tone, write_consent

CONTRACT = dt.REPO_ROOT / ".contracts" / "data_schema.yaml"


def run(argv, cfg, console=None, factory=None, player=None):
    console = console or FakeConsole()
    code = dt.main(argv, console=console, recorder_factory=factory, player=player or (lambda s, r: None),
                   cfg=cfg, sleep=lambda s: None)
    return code, console


def contract_keys(type_name):
    types = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["clause_a_common"]["types"]
    body = types[type_name]
    inner = body[body.index("{") + 1: body.rindex("}")]
    keys, depth, token = [], 0, ""
    for ch in inner:
        if ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == "," and depth == 0:
            keys.append(token)
            token = ""
        else:
            token += ch
    keys.append(token)
    return [k.split(":")[0].strip() for k in keys]


# ------------------------------------------------------------------ kịch bản

def test_example_script_ok(example_script, cfg):
    code, con = run(["check-script", "--script", str(example_script)], cfg)
    out = json.loads(con.lines[-1])
    assert code == 0 and out["ok"] is True
    assert out["sentences"] == 6 and out["by_language"] == {"vi": 3, "en": 3} and out["terms"] == 2


def test_bad_script_reports_each_line(tmp_path, cfg):
    good = {"sentence_id": "a-1", "language": "vi", "genre": "work", "text": "x",
            "reference_translation": "y", "translation_target_lang": "en", "terms": []}
    lines = [
        json.dumps(good),
        json.dumps({**good, "sentence_id": "a-1"}),                       # 2: trùng
        json.dumps({**good, "sentence_id": "A B"}),                       # 3: sai mã
        json.dumps({**good, "sentence_id": "a-4", "genre": "meeting"}),   # 4: thể loại
        json.dumps({**good, "sentence_id": "a-5", "extra": 1}),           # 5: thừa trường
        json.dumps({k: v for k, v in good.items() if k != "text"}),       # 6: thiếu
        json.dumps({**good, "sentence_id": "a-7", "translation_target_lang": "vi"}),  # 7: sai chiều
        json.dumps({**good, "sentence_id": "a-8", "reference_translation": None}),    # 8: có đích, không dịch
        json.dumps({**good, "sentence_id": "a-9", "terms": [{"term": "t", "acceptable_translations": []}]}),  # 9
        "{không phải json",                                                # 10
        json.dumps({**good, "sentence_id": "a-11", "language": "fr"}),     # 11
    ]
    p = tmp_path / "bad.jsonl"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    code, con = run(["check-script", "--script", str(p)], cfg)
    out = json.loads(con.lines[-1])
    assert code == 1 and out["ok"] is False
    by_line = {i["line"]: i["code"] for i in out["issues"]}
    assert by_line[2] == "duplicate_id"
    assert by_line[3] == "bad_id"
    assert by_line[4] == "bad_genre"
    assert by_line[5] == "extra_field"
    assert by_line[6] == "missing_field"
    assert by_line[7] == "target_lang_mismatch"
    assert by_line[8] == "target_lang_mismatch"
    assert by_line[9] == "bad_term"
    assert by_line[10] == "bad_json"
    assert by_line[11] == "bad_language"
    assert 1 not in by_line


def test_id_format():
    for ok in ("vi-001-spk01", "a.b_c-d", "x" * 64):
        assert dt.is_valid_id(ok)
    for bad in ("", "x" * 65, "Vi-1", "a b", "a/b", "é", "a\n"):
        assert not dt.is_valid_id(bad)


# ------------------------------------------------------------------ chia câu

def _synthetic_sentences():
    out = []
    n = 0
    for lang in ("vi", "en"):
        for genre in dt.GENRES:
            for k in range(7):
                n += 1
                terms = [{"term": "t", "acceptable_translations": ["u"]}] if k % 3 == 0 else []
                out.append({"sentence_id": f"s{n:03d}", "language": lang, "genre": genre, "text": "x",
                            "reference_translation": None, "translation_target_lang": None, "terms": terms})
    return out


def test_assign_coverage_balance_reproducible():
    sentences = _synthetic_sentences()
    speakers = ["spk01", "spk02", "spk03", "spk04", "spk05"]
    pairs = dt.assign_sentences(sentences, speakers, seed=7)
    assert sorted(p[1] for p in pairs) == sorted(s["sentence_id"] for s in sentences)  # phủ đủ, không trùng
    lang = {s["sentence_id"]: s["language"] for s in sentences}
    for language in ("vi", "en"):
        counts = Counter(p[0] for p in pairs if lang[p[1]] == language)
        assert set(counts) == set(speakers)
        assert max(counts.values()) - min(counts.values()) <= 1
    assert dt.assign_sentences(sentences, speakers, seed=7) == pairs
    assert dt.assign_sentences(sentences, speakers, seed=8) != pairs


def test_assign_spreads_genres_and_terms():
    sentences = _synthetic_sentences()
    speakers = ["spk01", "spk02", "spk03"]
    pairs = dt.assign_sentences(sentences, speakers, seed=1)
    by_id = {s["sentence_id"]: s for s in sentences}
    for lang in ("vi", "en"):
        for genre in dt.GENRES:
            for has_terms in (True, False):
                counts = Counter(p[0] for p in pairs
                                 if by_id[p[1]]["language"] == lang and by_id[p[1]]["genre"] == genre
                                 and bool(by_id[p[1]]["terms"]) == has_terms)
                vals = [counts.get(s, 0) for s in speakers]
                assert max(vals) - min(vals) <= 1


def test_assign_command_writes_csv(tmp_path, example_script, cfg):
    out = tmp_path / "a.csv"
    code, _ = run(["assign", "--script", str(example_script), "--speakers", "spk01,spk02",
                   "--seed", "3", "--out", str(out)], cfg)
    assert code == 0
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert [list(r) for r in rows][0] == ["speaker_id", "sentence_id"]
    assert len(rows) == 6


# ------------------------------------------------------------------ chặn kho, phiếu

def test_reject_data_root_inside_repo(cfg, example_script):
    inside = dt.REPO_ROOT / "scripts" / "dataset_tools" / "_khong_duoc_tao"
    called = []
    for argv in (
        ["record", "--data-root", str(inside), "--dataset-id", "d", "--speaker", "spk01",
         "--script", str(example_script), "--assignment", "x.csv"],
        ["record-noise", "--data-root", str(inside), "--dataset-id", "d", "--label", "n1"],
        ["build-manifest", "--data-root", str(inside), "--dataset-id", "d", "--kind", "scripted_speech"],
        ["record-noise", "--data-root", str(dt.REPO_ROOT), "--dataset-id", "d", "--label", "n1"],
    ):
        code, con = run(argv, cfg, factory=lambda dev: called.append(dev))
        assert code == 1 and "nằm trong kho" in con.text
    assert called == [] and not inside.exists()


def _assignment(tmp_path, example_script, speakers, cfg):
    out = tmp_path / "assign.csv"
    run(["assign", "--script", str(example_script), "--speakers", ",".join(speakers), "--seed", "1",
         "--out", str(out)], cfg)
    return out


@pytest.mark.parametrize("row,reason", [
    (None, "chưa có trong sổ"),
    (("spk01", "consent-01", "2026-10-25", "yes", "yes"), "đã rút lui"),
])
def test_record_blocks_without_consent_and_never_opens_mic(tmp_path, data_root, example_script, cfg, row, reason):
    write_consent(data_root, [row] if row else [("spk09", "consent-09", "2026-10-25", "no", "no")])
    assign = _assignment(tmp_path, example_script, ["spk01"], cfg)
    opened = []

    def factory(dev):
        opened.append(dev)
        return FakeRecorder([])

    code, con = run(["record", "--data-root", str(data_root), "--dataset-id", "d1", "--speaker", "spk01",
                     "--script", str(example_script), "--assignment", str(assign)], cfg, factory=factory)
    assert code == 1 and reason in con.text
    assert opened == []
    assert not (data_root / "datasets").exists()


def test_record_blocks_when_register_missing(tmp_path, example_script, cfg):
    root = tmp_path / "root"
    root.mkdir()
    assign = _assignment(tmp_path, example_script, ["spk01"], cfg)
    opened = []
    code, con = run(["record", "--data-root", str(root), "--dataset-id", "d1", "--speaker", "spk01",
                     "--script", str(example_script), "--assignment", str(assign)], cfg,
                    factory=lambda d: opened.append(d))
    assert code == 1 and opened == []


# ------------------------------------------------------------------ WAV

def test_wav_roundtrip_via_part(tmp_path):
    x = tone(0.1, rate=44100)
    p = tmp_path / "thư mục" / "a.wav"
    dt.write_wav(p, x, 44100)
    assert not p.with_name("a.wav.part").exists()
    rate, y = dt.read_wav(p)
    assert rate == 44100 and np.array_equal(x, y)


def test_read_wav_rejects_garbage(tmp_path):
    p = tmp_path / "x.wav"
    p.write_bytes(b"not a wav")
    with pytest.raises(dt.DtError):
        dt.read_wav(p)


def test_level_stats(cfg):
    quiet = dt.level_stats(tone(0.1, amp=100), cfg)
    assert quiet.too_quiet and not quiet.clipped
    clipped = dt.level_stats(np.full(1000, 32767, dtype="<i2"), cfg)
    assert clipped.clipped and clipped.peak_dbfs <= 0
    ok = dt.level_stats(tone(0.1, amp=8000), cfg)
    assert not ok.too_quiet and not ok.clipped
    assert dt.level_stats(np.zeros(0, dtype="<i2"), cfg).too_quiet


# ------------------------------------------------------------------ thu và tiếp tục

def _setup_record(tmp_path, data_root, example_script, cfg):
    write_consent(data_root, [("spk01", "consent-01", "2026-10-25", "yes", "no"),
                              ("spk02", "consent-02", "2026-10-25", "no", "no")])
    return _assignment(tmp_path, example_script, ["spk01", "spk02"], cfg)


def _record_argv(data_root, example_script, assign, speaker="spk01"):
    return ["record", "--data-root", str(data_root), "--dataset-id", "d1", "--speaker", speaker,
            "--script", str(example_script), "--assignment", str(assign)]


def test_record_accept_edit_retake_and_resume(tmp_path, data_root, example_script, cfg):
    assign = _setup_record(tmp_path, data_root, example_script, cfg)
    sentences, _ = dt.load_script(example_script)
    mine = [sid for spk, sid in dt.read_assignment(assign) if spk == "spk01"]
    assert len(mine) == 3
    rec = FakeRecorder([tone()] * 4, rate=44100)
    # tiền kiểm: Enter. Câu 1: Enter, Enter(dừng), k. Câu 2: Enter,dừng, r, Enter,dừng, e,<chữ>, k. Câu 3: s.
    answers = ["",
               "", "", "k",
               "", "", "r", "", "", "e", "mình nói khác một chút", "k",
               "s"]
    code, con = run(_record_argv(data_root, example_script, assign), cfg, FakeConsole(answers),
                    factory=lambda d: rec)
    assert code == 0, con.text
    d = data_root / "datasets" / "d1" / "audio" / "spk01"
    metas = {}
    for sid in mine[:2]:
        wav, js = d / f"{sid}-spk01.wav", d / f"{sid}-spk01.json"
        assert wav.is_file() and js.is_file()
        assert not list(d.glob("*.part"))
        metas[sid] = json.loads(js.read_text(encoding="utf-8"))
        assert dt.read_wav(wav)[0] == 44100
    assert not (d / f"{mine[2]}-spk01.json").exists()
    m1, m2 = metas[mine[0]], metas[mine[1]]
    assert m1["spoken_text"] == m1["script_text"] and m1["text_edited"] is False and m1["retakes"] == 0
    assert m2["spoken_text"] == "mình nói khác một chút" and m2["text_edited"] is True and m2["retakes"] == 1
    s2 = next(s for s in sentences if s["sentence_id"] == mine[1])
    assert m2["translation_needs_review"] is (s2["reference_translation"] is not None)
    assert m1["translation_needs_review"] is False
    expected = {"clip_id", "sentence_id", "speaker_id", "language", "genre", "script_text", "spoken_text",
                "text_edited", "reference_translation", "translation_target_lang", "terms",
                "translation_needs_review", "device_name", "sample_rate_hz", "duration_ms", "peak_dbfs",
                "retakes", "recorded_at", "status"}
    assert set(m1) == expected and m1["status"] == "ok" and m1["sample_rate_hz"] == 44100
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", m1["recorded_at"])

    # chạy tiếp: chỉ còn câu 3; hai câu đã xong bị bỏ qua
    rec2 = FakeRecorder([tone(), tone()], rate=44100)
    con2 = FakeConsole(["", "", "", "k"])
    code, con2 = run(_record_argv(data_root, example_script, assign), cfg, con2, factory=lambda d: rec2)
    assert code == 0 and rec2.started == 2  # 1 lần tiền kiểm + 1 câu
    assert (d / f"{mine[2]}-spk01.json").is_file()
    assert "đã có 2" in con2.text


def test_quit_leaves_no_partial(tmp_path, data_root, example_script, cfg):
    assign = _setup_record(tmp_path, data_root, example_script, cfg)
    rec = FakeRecorder([tone(), tone()])
    run(_record_argv(data_root, example_script, assign), cfg, FakeConsole(["", "", "", "q"]),
        factory=lambda d: rec)
    d = data_root / "datasets" / "d1"
    assert not list(d.rglob("*.wav")) and not list(d.rglob("*.part"))


def test_record_warns_quiet_and_empty_not_accepted(tmp_path, data_root, example_script, cfg):
    assign = _setup_record(tmp_path, data_root, example_script, cfg)
    rec = FakeRecorder([tone(), tone(amp=50), np.zeros(0, dtype="<i2")])
    code, con = run(_record_argv(data_root, example_script, assign), cfg,
                    FakeConsole(["", "", "", "k", "q"]), factory=lambda d: rec)
    assert "QUÁ NHỎ" in con.text
    # câu quá nhỏ vẫn nhận được (chỉ cảnh báo)
    assert len(list((data_root / "datasets" / "d1").rglob("*.wav"))) == 1


def test_record_empty_take_rejected(tmp_path, data_root, example_script, cfg):
    assign = _setup_record(tmp_path, data_root, example_script, cfg)
    rec = FakeRecorder([tone(), np.zeros(0, dtype="<i2")])
    code, con = run(_record_argv(data_root, example_script, assign), cfg,
                    FakeConsole(["", "", "", "k", "q"]), factory=lambda d: rec)
    assert "Không có âm thanh" in con.text
    assert not list((data_root / "datasets").rglob("*.wav"))


# ------------------------------------------------------------------ im lặng và nhiễu

def _noise(data_root, cfg, label="phong-yen", rate=48000):
    rec = FakeRecorder([tone(0.3, rate=rate, amp=300)], rate=rate)
    return run(["record-noise", "--data-root", str(data_root), "--dataset-id", "noise1", "--label", label,
                "--seconds", "0.01"], cfg, factory=lambda d: rec)


def test_record_noise(data_root, cfg):
    code, con = _noise(data_root, cfg)
    assert code == 0, con.text
    d = data_root / "datasets" / "noise1" / "audio" / "none"
    meta = json.loads((d / "phong-yen.json").read_text(encoding="utf-8"))
    assert meta["expect_silence"] is True and meta["speaker_id"] == "none" and meta["language"] == "vi"
    assert dt.read_wav(d / "phong-yen.wav")[0] == 48000
    code, con = _noise(data_root, cfg)
    assert code == 1 and "--overwrite" in con.text
    code, con = run(["record-noise", "--data-root", str(data_root), "--dataset-id", "n", "--label", "Sai Nhan"], cfg,
                    factory=lambda d: FakeRecorder([]))
    assert code == 1


# ------------------------------------------------------------------ manifest

def _populate(tmp_path, data_root, example_script, cfg, answers_per_speaker=None):
    """Thu giả 2 người nói; dùng cho các test manifest."""
    write_consent(data_root, [("spk01", "consent-01", "2026-10-25", "yes", "no"),
                              ("spk02", "consent-02", "2026-10-25", "no", "no")])
    assign = _assignment(tmp_path, example_script, ["spk01", "spk02"], cfg)
    for spk in ("spk01", "spk02"):
        rec = FakeRecorder([tone(0.5, rate=48000)] * 4, rate=48000)
        run(_record_argv(data_root, example_script, assign, spk), cfg,
            FakeConsole(["", "", "", "k", "", "", "k", "", "", "k"]), factory=lambda d, r=rec: r)
    return assign


def _manifest(data_root, cfg, *extra, dataset="d1", kind="scripted_speech"):
    return run(["build-manifest", "--data-root", str(data_root), "--dataset-id", dataset, "--kind", kind, *extra], cfg)


def test_manifest_exact_keys_and_values(tmp_path, data_root, example_script, cfg):
    _populate(tmp_path, data_root, example_script, cfg)
    code, con = _manifest(data_root, cfg, "--test-speakers", "spk02")
    assert code == 0, con.text
    summary = json.loads(con.lines[-1])
    assert summary["clips"] == 6 and summary["speakers"] == 2
    assert summary["by_split"] == {"selection": 3, "test": 3, "none": 0}
    assert summary["total_minutes"] == pytest.approx(6 * 0.5 / 60, abs=0.01)
    manifest = json.loads((data_root / "datasets" / "d1" / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert list(manifest) == contract_keys("dataset_manifest") == list(dt.MANIFEST_KEYS)
    assert manifest["consent_ref"] == "register:consent_register.csv"
    assert contract_keys("dataset_clip") == list(dt.CLIP_KEYS)
    for clip in manifest["clips"]:
        assert list(clip) == contract_keys("dataset_clip")
        assert clip["mic_label"] is None and clip["expect_silence"] is False
        assert clip["audio_file"].startswith("audio/") and "\\" not in clip["audio_file"]
        assert clip["duration_ms"] == 500
        assert clip["split"] == ("test" if clip["speaker_id"] == "spk02" else "selection")
        for t in clip["terms"]:
            assert list(t) == ["term", "acceptable_translations"]
    # câu không có bản dịch: cả hai trường null
    en3 = next(c for c in manifest["clips"] if c["clip_id"].startswith("ex-en-003"))
    assert en3["reference_translation"] is None and en3["translation_target_lang"] is None


def test_manifest_uses_spoken_text(tmp_path, data_root, example_script, cfg):
    write_consent(data_root, [("spk01", "c1", "2026-10-25", "yes", "no")])
    assign = _assignment(tmp_path, example_script, ["spk01"], cfg)
    rec = FakeRecorder([tone()] * 7)
    run(_record_argv(data_root, example_script, assign), cfg,
        FakeConsole(["", "", "", "e", "câu thực nói", "k"] + ["", "", "", "q"]), factory=lambda d: rec)
    js = next((data_root / "datasets" / "d1" / "audio" / "spk01").glob("*.json"))
    meta = json.loads(js.read_text(encoding="utf-8"))
    if meta["translation_needs_review"]:
        code, con = _manifest(data_root, cfg)
        assert code == 1 and "translation_needs_review" in con.text
        assert not (data_root / "datasets" / "d1" / "dataset_manifest.json").exists()
        code, con = _manifest(data_root, cfg, "--allow-pending-review")
        assert code == 0 and "translation_needs_review" in json.loads(con.lines[-1])["warnings"][0]
    else:
        code, _ = _manifest(data_root, cfg)
        assert code == 0
    manifest = json.loads((data_root / "datasets" / "d1" / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert manifest["clips"][0]["reference_text"] == "câu thực nói"


def test_manifest_errors(tmp_path, data_root, example_script, cfg):
    _populate(tmp_path, data_root, example_script, cfg)
    audio = data_root / "datasets" / "d1" / "audio" / "spk01"
    wavs = sorted(audio.glob("*.wav"))
    wavs[0].unlink()                                    # thiếu WAV
    wavs[1].write_bytes(b"broken")                      # WAV hỏng
    code, con = _manifest(data_root, cfg)
    out = json.loads(con.lines[-1])
    assert code == 1 and out["ok"] is False
    joined = " ".join(out["errors"])
    assert "thiếu tệp WAV" in joined and "không đọc được" in joined
    assert not (data_root / "datasets" / "d1" / "dataset_manifest.json").exists()
    # người rút lui
    shutil.copy(example_script, tmp_path / "keep.jsonl")
    write_consent(data_root, [("spk01", "c1", "2026-10-25", "yes", "yes"),
                              ("spk02", "c2", "2026-10-25", "no", "no")])
    code, con = _manifest(data_root, cfg)
    assert "đã rút lui" in con.text


def test_manifest_test_speaker_must_exist(tmp_path, data_root, example_script, cfg):
    _populate(tmp_path, data_root, example_script, cfg)
    code, con = _manifest(data_root, cfg, "--test-speakers", "spk77")
    assert code == 1 and "spk77" in con.text


def test_terminology_filters_and_copies(tmp_path, data_root, example_script, cfg):
    _populate(tmp_path, data_root, example_script, cfg)
    code, con = _manifest(data_root, cfg, "--source-dataset", "d1", "--test-speakers", "spk02",
                          dataset="term1", kind="terminology")
    assert code == 0, con.text
    manifest = json.loads((data_root / "datasets" / "term1" / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert manifest["kind"] == "terminology" and len(manifest["clips"]) == 2
    assert all(c["terms"] for c in manifest["clips"])
    for c in manifest["clips"]:
        assert (data_root / "datasets" / "term1" / c["audio_file"]).is_file()
    # ghi đè manifest bộ gốc bị chặn
    code, con = _manifest(data_root, cfg, "--source-dataset", "d1", kind="terminology")
    assert code == 1 and "phải khác" in con.text
    code, con = _manifest(data_root, cfg, kind="terminology")
    assert code == 1


def test_calibration_requires_consent(tmp_path, data_root, example_script, cfg):
    _populate(tmp_path, data_root, example_script, cfg)
    sentences, _ = dt.load_script(example_script)
    ok_ids = [p.stem for p in sorted((data_root / "datasets" / "d1" / "audio" / "spk01").glob("*.wav"))][:2]
    code, con = _manifest(data_root, cfg, "--clip-ids", ",".join(ok_ids), dataset="cal1", kind="calibration")
    assert code == 0, con.text
    manifest = json.loads((data_root / "datasets" / "cal1" / "dataset_manifest.json").read_text(encoding="utf-8"))
    for c in manifest["clips"]:
        assert c["split"] == "none" and c["reference_text"] is None and c["terms"] == []
        assert c["reference_translation"] is None and c["translation_target_lang"] is None
    bad_id = next((data_root / "datasets" / "d1" / "audio" / "spk02").glob("*.wav")).stem
    code, con = _manifest(data_root, cfg, "--clip-ids", bad_id, "--source-dataset", "d1",
                          dataset="cal2", kind="calibration")
    assert code == 1 and "calibration_ok" in con.text
    assert not (data_root / "datasets" / "cal2" / "dataset_manifest.json").exists()


def test_silence_noise_manifest(data_root, cfg):
    _noise(data_root, cfg, "dieu-hoa")
    _noise(data_root, cfg, "go-phim")
    code, con = _manifest(data_root, cfg, dataset="noise1", kind="silence_noise")
    assert code == 0, con.text
    summary = json.loads(con.lines[-1])
    assert summary["clips"] == 2 and summary["speakers"] == 0 and summary["by_split"]["none"] == 2
    manifest = json.loads((data_root / "datasets" / "noise1" / "dataset_manifest.json").read_text(encoding="utf-8"))
    for c in manifest["clips"]:
        assert c["expect_silence"] is True and c["speaker_id"] == "none" and c["split"] == "none"
        assert c["reference_text"] is None and list(c) == list(dt.CLIP_KEYS)


def test_unsupported_kind(data_root, cfg):
    code, con = _manifest(data_root, cfg, kind="mic_variants")
    assert code == 1


def test_checkpoint_block_is_valid_yaml():
    text = (dt.TOOL_DIR / "dt.py").read_text(encoding="utf-8")
    m = re.search(r"# ===WCA-CHECKPOINT-START===\n(.*?)# ===WCA-CHECKPOINT-END===", text, re.S)
    body = "\n".join(line[2:] if line.startswith("# ") else line[1:] for line in m.group(1).splitlines())
    data = yaml.safe_load(body)
    assert data["workflow"] == "dataset_tools" and data["clause"] == "none" and data["component"] == "main"
    for k in ("EXPERIENCES", "UNSOLVED_PROBLEMS", "EVIDENCE", "NOTES"):
        assert k in data
