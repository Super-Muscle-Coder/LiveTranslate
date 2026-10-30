"""S-002 Viec 3: translation quality on the correct source text (isolates MT from ASR errors).

  python s002_mt.py run      # translate everything, score chrF++ (sacrebleu) and COMET, write results/survey/s002_mt.jsonl

envit5 comes from the B-001 pack `mt-envit5` (extracted to a temp dir, sha256 checked against its manifest, prefix
rules read from ct2_options.json as the engine does). OPUS-MT from E:\\LiveTranslate_models\\opus_mt_*_ct2_int8.
COMET: bench's own scorer script run in bench's COMET venv as a child process (read-only reuse; CPU only, offline,
data never leaves the machine). The survey venv cannot hold unbabel-comet (numpy 1.26 vs 2.x).
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402

ENVIT5 = "envit5"
OPUS = "opus_mt"
DIRECTIONS = (("vi", "en"), ("en", "vi"))
ENVIT5_FORMS = {("vi", "en"): ("a", "b", "c"), ("en", "vi"): ("a", "c")}   # doc 02 section 4.5 (+ en->vi for reference)
FORM_DATASET = C.MAIN_DATASET       # b and c only on the main set (punctuation question, 60 clips per direction)


def verify_pack(pack_dir: Path) -> None:
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        digest = hashlib.sha256((pack_dir / entry["path"]).read_bytes()).hexdigest()
        if digest != entry["sha256"]:
            raise RuntimeError(f"pack file {entry['path']} sha256 mismatch")


def extract_envit5(target: Path) -> Path:
    with zipfile.ZipFile(C.ENVIT5_PACK_ZIP) as archive:
        archive.extractall(target)
    pack_dir = next(p for p in target.iterdir() if p.is_dir())
    verify_pack(pack_dir)
    return pack_dir


class Translator:
    def __init__(self, model, source_lang, target_lang, pack_dir):
        import ctranslate2
        import sentencepiece as spm
        self.model, self.source_lang, self.target_lang = model, source_lang, target_lang
        if model == ENVIT5:
            options = json.loads((pack_dir / "ct2_options.json").read_text(encoding="utf-8"))
            self.prefix = options["source_prefix_template"]
            self.output_templates = options["strip_output_prefix_templates"]
            ct2_dir, src_spm, tgt_spm = pack_dir, pack_dir / "source.spm", pack_dir / "target.spm"
        else:
            tag = f"{source_lang}_{target_lang}"
            self.prefix, self.output_templates = "", []
            ct2_dir = C.MODELS_DIR / f"opus_mt_{tag}_ct2_int8"
            src_spm = C.MODELS_DIR / f"opus_mt_{tag}_hf" / "source.spm"
            tgt_spm = C.MODELS_DIR / f"opus_mt_{tag}_hf" / "target.spm"
        self.translator = ctranslate2.Translator(str(ct2_dir), device="cpu", compute_type="int8",
                                                 intra_threads=C.MT_THREADS, inter_threads=1)
        self.sp_src = spm.SentencePieceProcessor(model_file=str(src_spm))
        self.sp_tgt = spm.SentencePieceProcessor(model_file=str(tgt_spm))

    def translate(self, text):
        source = C.envit5_source_text(text, self.source_lang, self.prefix) if self.prefix else text
        tokens = self.sp_src.encode(source, out_type=str) + ["</s>"]
        result = self.translator.translate_batch([tokens], beam_size=C.BEAM_SIZE,
                                                 max_decoding_length=C.MT_MAX_DECODING_LENGTH)
        out = self.sp_tgt.decode_pieces(result[0].hypotheses[0])
        return C.strip_output_prefix(out, self.source_lang, self.target_lang, self.output_templates)


def collect_jobs():
    """(dataset, clip, direction, model, form) tuples. Only `selection` clips with a reference translation."""
    jobs, dropped_total = [], {}
    for dataset in C.QUALITY_DATASETS:
        try:
            clips, dropped = C.load_clips(dataset, (C.SELECTION,))
        except FileNotFoundError:
            print("dataset not available:", dataset, flush=True)
            continue
        for split, count in dropped.items():
            dropped_total[split] = dropped_total.get(split, 0) + count
        for clip in clips:
            if clip.reference_translation is None or clip.expect_silence:
                continue
            direction = (clip.language, clip.translation_target_lang)
            if direction not in ENVIT5_FORMS:
                continue
            forms = ENVIT5_FORMS[direction] if dataset == FORM_DATASET else ("a",)
            for form in forms:
                jobs.append((dataset, clip, direction, ENVIT5, form))
            jobs.append((dataset, clip, direction, OPUS, "a"))
    return jobs, dropped_total


def score_chrf(hypothesis, reference):
    from sacrebleu.metrics import CHRF
    return CHRF(word_order=C.CHRF_WORD_ORDER).sentence_score(hypothesis, [reference]).score


def run_comet(items):
    """items: list of {src, mt, ref}. Returns scores in order (bench COMET venv, child process, CPU)."""
    with tempfile.TemporaryDirectory() as tmp:
        job_path, out_path = Path(tmp) / "job.json", Path(tmp) / "out.json"
        job_path.write_text(json.dumps({"comet_dir": str(C.COMET_DIR), "batch_size": C.COMET_BATCH_SIZE,
                                        "threads": C.COMET_THREADS, "items": items}, ensure_ascii=False),
                            encoding="utf-8")
        result = subprocess.run([str(C.BENCH_COMET_PYTHON), str(C.BENCH_COMET_SCRIPT), str(job_path), str(out_path)],
                                capture_output=True, text=True, timeout=C.COMET_TIMEOUT_S)
        if result.returncode != 0:
            raise RuntimeError("COMET child failed: " + result.stderr[-800:])
        return json.loads(out_path.read_text(encoding="utf-8"))["scores"]


def run():
    jobs, dropped = collect_jobs()
    print("jobs:", len(jobs), "test clips dropped by the loader:", dropped.get(C.FORBIDDEN_SPLIT, 0), flush=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        pack_dir = extract_envit5(Path(tmp))
        for direction in DIRECTIONS:
            for model in (ENVIT5, OPUS):
                subset = [j for j in jobs if j[2] == direction and j[3] == model]
                if not subset:
                    continue
                try:
                    translator = Translator(model, direction[0], direction[1], pack_dir)
                except Exception as error:  # noqa: BLE001
                    print("load_failed", model, direction, repr(error)[:200], flush=True)
                    rows.append({"kind": "load_failed", "model": model, "direction": "-".join(direction),
                                 "error": repr(error)[:500]})
                    continue
                for dataset, clip, _, _, form in subset:
                    source = C.source_forms(clip.reference_text, direction)[form]
                    started = time.perf_counter()
                    hypothesis = translator.translate(source)
                    seconds = time.perf_counter() - started
                    rows.append({"session": C.SESSION, "kind": "clip", "dataset_id": dataset, "clip_id": clip.clip_id,
                                 "speaker_id": clip.speaker_id, "split": clip.split, "model": model,
                                 "direction": "-".join(direction), "source_form": form, "source_text": source,
                                 "reference_text": clip.reference_text, "hypothesis": hypothesis,
                                 "reference_translation": clip.reference_translation,
                                 "chrf": round(score_chrf(hypothesis, clip.reference_translation), 4),
                                 "translate_seconds": round(seconds, 4), "num_threads": C.MT_THREADS,
                                 "ctranslate2_version": C.lib_version("ctranslate2"), "recorded_at": C.now_iso()})
                print("translated", model, direction, len(subset), flush=True)
                del translator
    clip_rows = [r for r in rows if r["kind"] == "clip"]
    scores = run_comet([{"src": r["reference_text"], "mt": r["hypothesis"], "ref": r["reference_translation"]}
                        for r in clip_rows])
    for row, score in zip(clip_rows, scores):
        row["comet"] = round(score, 5)
        row["comet_model"] = "Unbabel/wmt22-comet-da"
    rows.append({"session": C.SESSION, "kind": "run_summary", "test_clips_dropped": dropped.get(C.FORBIDDEN_SPLIT, 0),
                 "test_clips_loaded": 0, "jobs": len(jobs), "recorded_at": C.now_iso()})
    C.MT_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print("wrote", C.MT_OUT, len(rows), "rows", flush=True)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "run":
        print(__doc__)
        sys.exit(2)
    sys.exit(run())
