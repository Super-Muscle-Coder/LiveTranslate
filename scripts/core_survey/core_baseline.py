"""S-013: run one candidate translation core (CTranslate2 int8, CPU) over a text_eval_sentence file and write a run
directory in the exact shape of `bench text-eval`, so `bench text-score` can score it unchanged.

Generalises scripts/baseline/nllb_baseline.py (S-012, not modified) with a per-family table in core_config.toml:
  nllb   -> direction by a target_prefix language token
  madlad -> direction by a source-side prefix token (<2vi> / <2en>)

One sentence at a time, never batched. Offline at run time. Exit codes: 0 ok, 2 input error, 3 too slow, 4 peak RAM over limit.

  python core_baseline.py --model vsl --model-key madlad3b --sentences <eval_sentences.jsonl> --direction vi:en \
      --label madlad3b-b1-t2-vi --out-dir <dir> --threads 2 --beam-size 1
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
CFG = tomllib.loads((HERE / "core_config.toml").read_text(encoding="utf-8"))
KEYS = CFG["keys"]
FILES = CFG["file_names"]
_LABEL_RE = re.compile(CFG["label_pattern"])
PROBE_SENTENCES = 10  # sentences timed before the "too slow" estimate


class CoreError(Exception):
    """Input problem; main() prints it and exits with a non-zero code."""


class TooSlowError(Exception):
    """The projected run time is over the time box."""


class PeakRamError(Exception):
    """Process peak working set is over the stop limit."""


# ------------------------------------------------------------------ sentences
def load_sentences(path: str) -> list[dict]:
    try:
        text = Path(path).read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise CoreError(f"sentences file cannot be read: {exc}") from None
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            raise CoreError(f"line {number}: not JSON") from None
        if not isinstance(row, dict) or set(row) != set(KEYS["sentence"]):
            raise CoreError(f"line {number}: wrong keys")
        if not isinstance(row["text"], str) or not row["text"].strip():
            raise CoreError(f"line {number}: empty text")
        rows.append(row)
    return rows


def select_sentences(rows: list[dict], source: str, target: str) -> list[dict]:
    """Only sentences of the source language, in file order; a reference for another target language is an error."""
    selected = [r for r in rows if r["language"] == source]
    for row in selected:
        if row["translation_target_lang"] is not None and row["translation_target_lang"] != target:
            raise CoreError(f"sentence {row['sentence_id']}: reference is for another target language")
    if not selected:
        raise CoreError("no sentence is in the source language of the direction")
    return selected


# ------------------------------------------------------------------ memory
def peak_working_set_mb() -> int:
    """Peak working set of this process in MB (psutil, else the Windows API through ctypes)."""
    try:
        import psutil
        return int(psutil.Process().memory_info().peak_wset / 2**20)
    except (ImportError, AttributeError):
        pass
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    counters = Counters()
    counters.cb = ctypes.sizeof(Counters)
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
        raise OSError("GetProcessMemoryInfo failed")
    return int(counters.PeakWorkingSetSize / 2**20)


def dir_size_bytes(path: str) -> int:
    return sum(p.stat().st_size for p in Path(path).rglob("*") if p.is_file())


# ------------------------------------------------------------------ run
def run(translator, rows: list[dict], *, source: str, target: str, label: str, sentences_path: str, out_dir: str,
        engine_version: str, pack_id: str, load_ms: int, environment_fn, now: datetime.datetime | None = None,
        slow_run_minutes: float | None = None, peak_fn=None, peak_stop_mb: int | None = None) -> dict:
    """environment_fn() is called AFTER the sentences so that it can record the peak working set of the run."""
    if not _LABEL_RE.match(label):
        raise CoreError("label does not match " + CFG["label_pattern"])
    if source == target:
        raise CoreError("source and target language must differ")
    selected = select_sentences(rows, source, target)
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%dT%H%M%S")
    run_id = f"{label}-r0-{stamp}"
    run_dir = os.path.abspath(os.path.join(out_dir, run_id))
    os.makedirs(run_dir)  # an existing directory is an error: never overwrite a run
    copy_path = os.path.join(run_dir, FILES["sentences_copy"])
    shutil.copyfile(sentences_path, copy_path)

    try:
        translator.translate(CFG["warmup_text"], source, target)  # cold start paid here, never recorded
        started_wall_ms = int(time.time() * 1000)
        items = []
        for index, row in enumerate(selected):
            t0 = time.monotonic_ns()
            translation = translator.translate(row["text"], source, target)
            elapsed_ms = int(round((time.monotonic_ns() - t0) / 1_000_000))
            items.append({"index": index, "source": row["text"], "translation": translation,
                          "translate_ms": elapsed_ms})
            if (index + 1) == PROBE_SENTENCES and slow_run_minutes is not None:
                projected_min = sum(i["translate_ms"] for i in items) / len(items) * len(selected) / 60000
                if projected_min > slow_run_minutes:
                    raise TooSlowError(f"projected {projected_min:.1f} min > {slow_run_minutes} min")
            if peak_fn is not None and peak_stop_mb is not None and (index + 1) % PROBE_SENTENCES == 0:
                if peak_fn() > peak_stop_mb:
                    raise PeakRamError(f"peak working set {peak_fn()} MB > {peak_stop_mb} MB")
    except (TooSlowError, PeakRamError):
        shutil.rmtree(run_dir, ignore_errors=True)  # partial run: never leave a directory text-score could pick up
        raise

    pack_ids = [pack_id]
    result_path = os.path.join(run_dir, FILES["result"])
    result = {"items": items, "engine_version": engine_version, "pack_ids": pack_ids, "load_ms": load_ms}
    assert list(result) == KEYS["result"]
    _write(result_path, result)
    environment = dict(environment_fn(), warmup_sentence_translated_before_timing=True)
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


# ------------------------------------------------------------------ families
class Family:
    """How one model family picks the translation direction. Pure: tokenizer and codes are injected."""

    def __init__(self, name: str, mode: str, codes: dict):
        if mode not in ("target_prefix", "source_prefix"):
            raise CoreError(f"unknown family mode {mode!r}")
        self.name, self.mode, self.codes = name, mode, codes

    def request(self, tok, text: str, source: str, target: str):
        """Returns (source_tokens, target_prefix or None)."""
        if self.mode == "target_prefix":
            tokens = tok.convert_ids_to_tokens(tok.encode(text))
            return tokens, [self.codes[target]]
        tokens = tok.convert_ids_to_tokens(tok.encode(f"{self.codes[target]} {text}"))
        return tokens, None

    def hypothesis(self, hyp: list[str]) -> list[str]:
        """NLLB: the first output token is the forced target language token; MADLAD: nothing to drop."""
        return hyp[1:] if self.mode == "target_prefix" else hyp


def family_from_config(name: str) -> Family:
    fam = CFG["families"][name]
    return Family(name, fam["mode"], fam["codes"])


class CoreTranslator:
    def __init__(self, model_dir: str, tokenizer_dir: str, family: Family, threads: int, beam_size: int):
        import ctranslate2
        from transformers import AutoTokenizer
        self._family = family
        self._tokenizer_dir = tokenizer_dir
        self._auto = AutoTokenizer
        self._tokenizers = {}
        self._beam = beam_size
        self._translator = ctranslate2.Translator(model_dir, device="cpu", compute_type="int8",
                                                  intra_threads=threads, inter_threads=1)

    def tokenizer(self, source: str):
        key = source if self._family.mode == "target_prefix" else ""
        if key not in self._tokenizers:
            if self._family.mode == "target_prefix":
                self._tokenizers[key] = self._auto.from_pretrained(self._tokenizer_dir,
                                                                   src_lang=self._family.codes[source])
            else:
                self._tokenizers[key] = self._auto.from_pretrained(self._tokenizer_dir)
        return self._tokenizers[key]

    def verify_prefix_tokens(self) -> None:
        """MADLAD: each direction token must exist in the vocabulary (not guessed)."""
        if self._family.mode != "source_prefix":
            return
        tok = self.tokenizer("")
        vocab = tok.get_vocab()
        for lang, code in self._family.codes.items():
            if code not in vocab:
                raise CoreError(f"direction token {code} ({lang}) is not in the vocabulary")

    def translate(self, text: str, source: str, target: str) -> str:
        tok = self.tokenizer(source)
        tokens, prefix = self._family.request(tok, text, source, target)
        kwargs = {"target_prefix": [prefix]} if prefix is not None else {}
        out = self._translator.translate_batch([tokens], beam_size=self._beam,
                                               max_decoding_length=CFG["max_decoding_length"], **kwargs)
        hyp = self._family.hypothesis(out[0].hypotheses[0])
        return tok.decode(tok.convert_tokens_to_ids(hyp), skip_special_tokens=True)


def environment_report(threads: int, beam_size: int, model_dir: str, load_ms: int, peak_fn=peak_working_set_mb) -> dict:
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
    size = dir_size_bytes(model_dir)
    return {"cpu": cpu, "logical_cores": os.cpu_count(), "physical_cores": physical, "ram_mb": ram_mb,
            "os": platform.platform(), "python": platform.python_version(), "libraries": libs,
            "model_dir": model_dir, "threads": threads, "beam_size": beam_size,
            "max_decoding_length": CFG["max_decoding_length"], "device": "cpu", "compute_type": "int8",
            "one_sentence_per_call": True, "peak_working_set_mb": int(peak_fn()), "model_load_ms": int(load_ms),
            "ct2_dir_bytes": int(size), "ct2_dir_mb": int(round(size / 2**20))}


def commit8(model_name: str) -> str:
    """Pinned commit (first 8 chars) from the download log; 'unknown' when the log is missing."""
    log = HERE.parents[1] / "results" / "survey" / "s013_models.jsonl"
    try:
        for line in log.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec.get("kind") == "hf_download" and rec.get("name") == model_name:
                return rec["revision"][:8]
    except OSError:
        pass
    return "unknown"


def main(argv=None) -> int:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-key", required=True, help="key under [models] in core_config.toml")
    ap.add_argument("--sentences", required=True)
    ap.add_argument("--direction", required=True, help="vi:en or en:vi")
    ap.add_argument("--label", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--beam-size", type=int, default=1)
    a = ap.parse_args(argv)
    try:
        model = CFG["models"].get(a.model_key)
        if model is None:
            raise CoreError(f"unknown model key {a.model_key!r}")
        family = family_from_config(model["family"])
        source, target = a.direction.split(":")
        if source not in family.codes or target not in family.codes:
            raise CoreError("direction languages must be in the configured code table")
        rows = load_sentences(a.sentences)
        select_sentences(rows, source, target)  # fail before the heavy load
        model_dir = str(Path(CFG["models_root"]) / model["ct2_name"])
        tokenizer_dir = str(Path(CFG["models_root"]) / model["model_name"])
        t0 = time.monotonic_ns()
        translator = CoreTranslator(model_dir, tokenizer_dir, family, a.threads, a.beam_size)
        translator.verify_prefix_tokens()
        load_ms = int(round((time.monotonic_ns() - t0) / 1_000_000))
        manifest = run(translator, rows, source=source, target=target, label=a.label, sentences_path=a.sentences,
                       out_dir=a.out_dir, load_ms=load_ms, pack_id=model["pack_id"],
                       engine_version=f"{model['pack_id']}-{CFG['engine_version_suffix']}@{commit8(model['model_name'])}",
                       environment_fn=lambda: environment_report(a.threads, a.beam_size, model_dir, load_ms),
                       slow_run_minutes=CFG["slow_run_minutes"], peak_fn=peak_working_set_mb,
                       peak_stop_mb=CFG["peak_ram_stop_mb"])
    except CoreError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except TooSlowError as exc:
        print(f"too_slow: {exc}", file=sys.stderr)
        return 3
    except PeakRamError as exc:
        print(f"peak_ram: {exc}", file=sys.stderr)
        return 4
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
