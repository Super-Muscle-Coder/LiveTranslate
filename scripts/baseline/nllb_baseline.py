"""S-012: run NLLB-200-distilled-600M (CTranslate2 int8, CPU) over a text_eval_sentence file and write a run
directory in the exact shape of `bench text-eval`, so `bench text-score` can score it unchanged.

Comparison-only model (CC-BY-NC-4.0). One sentence at a time, never batched. Offline: no network at run time.

  python nllb_baseline.py --model-dir <ct2_dir> --sentences <eval_sentences.jsonl> --direction vi:en \
      --label nllb600-g --out-dir <dir> --threads 2 --beam-size 1
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sys
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFG = tomllib.loads((HERE / "baseline_config.toml").read_text(encoding="utf-8"))
KEYS = CFG["keys"]
FILES = CFG["file_names"]
LANG_CODES = CFG["lang_codes"]
_LABEL_RE = re.compile(CFG["label_pattern"])


class BaselineError(Exception):
    """Input problem; main() prints it and exits with a non-zero code."""


# ------------------------------------------------------------------ sentences
def load_sentences(path: str) -> list[dict]:
    try:
        text = Path(path).read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise BaselineError(f"sentences file cannot be read: {exc}") from None
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            raise BaselineError(f"line {number}: not JSON") from None
        if not isinstance(row, dict) or set(row) != set(KEYS["sentence"]):
            raise BaselineError(f"line {number}: wrong keys")
        if not isinstance(row["text"], str) or not row["text"].strip():
            raise BaselineError(f"line {number}: empty text")
        rows.append(row)
    return rows


def select_sentences(rows: list[dict], source: str, target: str) -> list[dict]:
    """Only sentences of the source language, in file order; a reference for another target language is an error."""
    selected = [r for r in rows if r["language"] == source]
    for row in selected:
        if row["translation_target_lang"] is not None and row["translation_target_lang"] != target:
            raise BaselineError(f"sentence {row['sentence_id']}: reference is for another target language")
    if not selected:
        raise BaselineError("no sentence is in the source language of the direction")
    return selected


# ------------------------------------------------------------------ run
def run(translator, rows: list[dict], *, source: str, target: str, label: str, sentences_path: str, out_dir: str,
        engine_version: str, load_ms: int, environment: dict, now: datetime.datetime | None = None) -> dict:
    if not _LABEL_RE.match(label):
        raise BaselineError("label does not match " + CFG["label_pattern"])
    if source == target:
        raise BaselineError("source and target language must differ")
    selected = select_sentences(rows, source, target)
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%dT%H%M%S")
    run_id = f"{label}-r0-{stamp}"
    run_dir = os.path.abspath(os.path.join(out_dir, run_id))
    os.makedirs(run_dir)  # an existing directory is an error: never overwrite a run
    copy_path = os.path.join(run_dir, FILES["sentences_copy"])
    shutil.copyfile(sentences_path, copy_path)

    translator.translate(CFG["warmup_text"], source, target)  # cold start paid here, never recorded
    started_wall_ms = int(time.time() * 1000)
    items = []
    for index, row in enumerate(selected):
        t0 = time.monotonic_ns()
        translation = translator.translate(row["text"], source, target)
        elapsed_ms = int(round((time.monotonic_ns() - t0) / 1_000_000))
        items.append({"index": index, "source": row["text"], "translation": translation, "translate_ms": elapsed_ms})

    pack_ids = [CFG["pack_id"]]
    result_path = os.path.join(run_dir, FILES["result"])
    result = {"items": items, "engine_version": engine_version, "pack_ids": pack_ids, "load_ms": load_ms}
    assert list(result) == KEYS["result"]
    _write(result_path, result)
    environment = dict(environment, warmup_sentence_translated_before_timing=True)
    _write(os.path.join(run_dir, FILES["environment"]), environment, indent=2)
    manifest = {
        "run_id": run_id, "label": label, "direction": {"source_lang": source, "target_lang": target},
        "sentences_path": copy_path, "sentence_ids": [r["sentence_id"] for r in selected], "result_path": result_path,
        "engine_version": engine_version, "pack_ids": pack_ids, "load_ms": load_ms, "started_wall_ms": started_wall_ms,
    }
    assert list(manifest) == KEYS["manifest"]
    _write(os.path.join(run_dir, FILES["manifest"]), manifest, indent=2)
    return manifest


def _write(path: str, data: dict, indent: int | None = None) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=indent) + "\n")


# ------------------------------------------------------------------ real translator
class NllbTranslator:
    def __init__(self, model_dir: str, tokenizer_dir: str, threads: int, beam_size: int):
        import ctranslate2
        from transformers import AutoTokenizer
        self._tokenizers = {}
        self._tokenizer_dir = tokenizer_dir
        self._auto = AutoTokenizer
        self._beam = beam_size
        self._translator = ctranslate2.Translator(model_dir, device="cpu", compute_type="int8",
                                                  intra_threads=threads, inter_threads=1)

    def _tok(self, source: str):
        if source not in self._tokenizers:
            self._tokenizers[source] = self._auto.from_pretrained(self._tokenizer_dir, src_lang=LANG_CODES[source])
        return self._tokenizers[source]

    def translate(self, text: str, source: str, target: str) -> str:
        tok = self._tok(source)
        tokens = tok.convert_ids_to_tokens(tok.encode(text))
        out = self._translator.translate_batch([tokens], target_prefix=[[LANG_CODES[target]]],
                                               beam_size=self._beam, max_decoding_length=CFG["max_decoding_length"])
        hyp = out[0].hypotheses[0][1:]  # drop the target language token
        return tok.decode(tok.convert_tokens_to_ids(hyp), skip_special_tokens=True)


def environment_report(threads: int, beam_size: int, model_dir: str) -> dict:
    import platform
    from importlib import metadata
    libs = {}
    for name in CFG["required_libraries"]:
        try:
            libs[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            libs[name] = None
    cpu, physical, ram_mb = platform.processor(), None, None
    try:
        import psutil
        physical, ram_mb = psutil.cpu_count(logical=False), int(psutil.virtual_memory().total / 2**20)
    except ImportError:
        pass
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except (ImportError, OSError):
        pass
    return {"cpu": cpu, "logical_cores": os.cpu_count(), "physical_cores": physical, "ram_mb": ram_mb,
            "os": platform.platform(), "python": platform.python_version(), "libraries": libs,
            "model_dir": model_dir, "threads": threads, "beam_size": beam_size,
            "max_decoding_length": CFG["max_decoding_length"], "device": "cpu", "compute_type": "int8",
            "one_sentence_per_call": True}


def commit8() -> str:
    """Pinned commit (first 8 chars) from the download log; 'unknown' when the log is missing."""
    log = HERE.parents[1] / "results" / "survey" / "s012_models.jsonl"
    try:
        for line in log.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec.get("kind") == "hf_download":
                return rec["revision"][:8]
    except OSError:
        pass
    return "unknown"


def main(argv=None) -> int:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--sentences", required=True)
    ap.add_argument("--direction", required=True, help="vi:en or en:vi")
    ap.add_argument("--label", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--beam-size", type=int, default=1)
    ap.add_argument("--tokenizer-dir", default=str(Path(CFG["models_root"]) / CFG["model_name"]))
    a = ap.parse_args(argv)
    try:
        source, target = a.direction.split(":")
        if source not in LANG_CODES or target not in LANG_CODES:
            raise BaselineError("direction languages must be in the configured code table")
        rows = load_sentences(a.sentences)
        select_sentences(rows, source, target)  # fail before the heavy load
        t0 = time.monotonic_ns()
        translator = NllbTranslator(a.model_dir, a.tokenizer_dir, a.threads, a.beam_size)
        load_ms = int(round((time.monotonic_ns() - t0) / 1_000_000))
        manifest = run(translator, rows, source=source, target=target, label=a.label, sentences_path=a.sentences,
                       out_dir=a.out_dir, load_ms=load_ms,
                       engine_version=f"{CFG['engine_version_prefix']}@{commit8()}",
                       environment=environment_report(a.threads, a.beam_size, a.model_dir))
    except BaselineError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
