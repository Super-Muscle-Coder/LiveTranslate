"""S-014: does previous-sentence context (as a forced decoder prefix) help envit5 on the dev set?

Runs envit5 (CTranslate2 int8, CPU, greedy, one sentence per call) over a text_eval_sentence file and writes a run
directory in the exact shape of `bench text-eval`, so `bench text-score` can score it unchanged.

  X0  no context                                    source = "<src>: " + cur
  X1  one previous sentence of the same language    source = "<src>: " + prev + " " + cur
                                                    decoder target_prefix = tokens("<tgt>: " + X0(prev))
  X2  two previous sentences                        as X1 with both (oldest first)

"Previous" = earlier sentence of the same language in the same topic (sentence_id prefix t<n>-), file order; none for
the first one of a topic. The output is the text generated AFTER the forced prefix. Reads scripts/core_survey (not modified).

  python context_runner.py --variant x1 --sentences <eval_sentences.jsonl> --direction vi:en --label envit5-x1-b1-t2-vi \
      --out-dir <dir> --x0-result <x0 text_translation_result.json>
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
sys.path.insert(0, str(HERE.parent / "core_survey"))
import core_baseline as cb  # noqa: E402  (read-only reuse: sentence loading, environment report, memory, file shapes)

CFG = tomllib.loads((HERE / "context_config.toml").read_text(encoding="utf-8"))
FILES, KEYS = cb.FILES, cb.KEYS
_LABEL_RE = re.compile(CFG["label_pattern"])
_TOPIC_RE = re.compile(r"^(t\d+)-")


class RunnerError(cb.CoreError):
    """Input problem; main() prints it and exits 2."""


# ------------------------------------------------------------------ context selection
def topic_of(sentence_id: str) -> str:
    m = _TOPIC_RE.match(sentence_id)
    if not m:
        raise RunnerError(f"sentence_id {sentence_id!r} has no topic prefix t<n>-")
    return m.group(1)


def previous_indices(selected: list[dict], count: int) -> list[list[int]]:
    """For each sentence (already one language, file order): indices of up to `count` previous sentences of the SAME topic,
    oldest first. The first sentence of a topic has none."""
    out = []
    for i, row in enumerate(selected):
        topic = topic_of(row["sentence_id"])
        same = [j for j in range(i) if topic_of(selected[j]["sentence_id"]) == topic]
        out.append(same[-count:] if count > 0 else [])
    return out


# ------------------------------------------------------------------ request building (pure; tokenizers injected)
def expand(template: str, source: str, target: str) -> str:
    return template.replace("{source_lang}", source).replace("{target_lang}", target)


def strip_output_prefix(text: str, templates: tuple, max_strips: int) -> str:
    """Same rule as the engine (entities.strip_output_prefix): cut up to max_strips leading prefixes, then trim."""
    text = text.strip()
    for _ in range(max_strips):
        for template in templates:
            if template and text.startswith(template):
                text = text[len(template):].lstrip()
                break
        else:
            break
    return text.strip()


def build_request(sp_source, sp_target, *, source: str, target: str, text: str, context_sources: list[str],
                  context_translations: list[str], source_prefix_template: str, target_prefix_template: str,
                  end_of_sequence: str):
    """Returns (source_tokens, forced_prefix_tokens or None). With no context there is no forced prefix (X0)."""
    if len(context_sources) != len(context_translations):
        raise RunnerError("context sources and translations differ in length")
    joined = " ".join(context_sources + [text])
    tokens = sp_source.encode(expand(source_prefix_template, source, target) + joined, out_type=str) + [end_of_sequence]
    if not context_sources:
        return tokens, None
    prefix_text = expand(target_prefix_template, source, target) + " ".join(context_translations)
    return tokens, sp_target.encode(prefix_text, out_type=str)


def generated_after_prefix(hypothesis: list[str], prefix: list[str] | None) -> list[str]:
    """CT2 returns the forced prefix inside the hypothesis; drop it. A hypothesis that does not start with it is an error."""
    if not prefix:
        return list(hypothesis)
    if list(hypothesis[:len(prefix)]) != list(prefix):
        raise RunnerError("hypothesis does not start with the forced prefix")
    return list(hypothesis[len(prefix):])


class ContextTranslator:
    """envit5 through CTranslate2 with optional forced prefix. translator / sp_* injected (fakes in tests)."""

    def __init__(self, translator, sp_source, sp_target, options: dict, beam_size: int, max_decoding_length: int,
                 end_of_sequence: str, max_prefix_strips: int):
        self._t, self._sp_s, self._sp_t = translator, sp_source, sp_target
        self._src_tpl = options["source_prefix_template"]
        self._strip = tuple(options["strip_output_prefix_templates"])
        # envit5 emits "<target>: " at the start of its output (probed); the forced prefix starts the same way.
        self._tgt_tpl = options.get("target_prefix_template", "{target_lang}: ")
        self._beam, self._max_len, self._eos, self._max_strips = beam_size, max_decoding_length, end_of_sequence, max_prefix_strips

    @classmethod
    def load(cls, model_dir: str, options_path: str, threads: int, beam_size: int) -> "ContextTranslator":
        import ctranslate2
        import sentencepiece
        proto = Path(model_dir, CFG["spm_file"]).read_bytes()  # bytes: sentencepiece cannot open non-ASCII paths on Windows
        sp = sentencepiece.SentencePieceProcessor(model_proto=proto)
        translator = ctranslate2.Translator(model_dir, device="cpu", compute_type="int8", intra_threads=threads,
                                            inter_threads=1)
        options = json.loads(Path(options_path).read_text(encoding="utf-8"))
        return cls(translator, sp, sp, options, beam_size, CFG["max_decoding_length"], CFG["end_of_sequence"],
                   CFG["max_prefix_strips"])

    def translate(self, text: str, source: str, target: str, context_sources=(), context_translations=()) -> str:
        tokens, prefix = build_request(
            self._sp_s, self._sp_t, source=source, target=target, text=text, context_sources=list(context_sources),
            context_translations=list(context_translations), source_prefix_template=self._src_tpl,
            target_prefix_template=self._tgt_tpl, end_of_sequence=self._eos)
        kwargs = {"target_prefix": [prefix]} if prefix else {}
        # The forced prefix counts inside max_decoding_length: add its length so the budget for the current sentence equals X0's.
        max_len = self._max_len + (len(prefix) if prefix else 0)
        out = self._t.translate_batch([tokens], beam_size=self._beam, max_decoding_length=max_len, **kwargs)
        generated = generated_after_prefix(out[0].hypotheses[0], prefix)
        decoded = self._sp_t.decode(generated)
        return strip_output_prefix(decoded, tuple(expand(t, source, target) for t in self._strip), self._max_strips)


# ------------------------------------------------------------------ run
def load_x0_translations(path: str | None, n_expected: int) -> list[str] | None:
    if path is None:
        return None
    try:
        items = json.loads(Path(path).read_text(encoding="utf-8"))["items"]
    except (OSError, ValueError, KeyError):
        raise RunnerError("x0 result cannot be read") from None
    if len(items) != n_expected:
        raise RunnerError("x0 result has a different number of items than the selected sentences")
    return [i["translation"] for i in items]


def run(translator, rows: list[dict], *, variant: str, source: str, target: str, label: str, sentences_path: str,
        out_dir: str, engine_version: str, pack_id: str, load_ms: int, environment_fn, x0_translations: list[str] | None,
        now: datetime.datetime | None = None, slow_run_minutes: float | None = None, peak_fn=None,
        peak_stop_mb: int | None = None) -> dict:
    count = CFG["variants"][variant]
    if not _LABEL_RE.match(label):
        raise RunnerError("label does not match " + CFG["label_pattern"])
    if source == target:
        raise RunnerError("source and target language must differ")
    selected = cb.select_sentences(rows, source, target)
    contexts = previous_indices(selected, count)
    if count > 0 and x0_translations is None:
        raise RunnerError("a context variant needs the X0 translations of the same direction")
    if x0_translations is not None and len(x0_translations) != len(selected):
        raise RunnerError("x0 translations and selected sentences differ in length")
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%dT%H%M%S")
    run_id = f"{label}-r0-{stamp}"
    run_dir = os.path.abspath(os.path.join(out_dir, run_id))
    os.makedirs(run_dir)  # an existing directory is an error: never overwrite a run
    shutil.copyfile(sentences_path, os.path.join(run_dir, FILES["sentences_copy"]))
    try:
        translator.translate(CFG["warmup_text"], source, target)  # cold start paid here, never recorded
        if count > 0:
            translator.translate(CFG["warmup_text"], source, target, [CFG["warmup_text"]], [CFG["warmup_text"]])
        started_wall_ms = int(time.time() * 1000)
        items = []
        for index, row in enumerate(selected):
            ctx = contexts[index]
            t0 = time.monotonic_ns()
            translation = translator.translate(row["text"], source, target,
                                               [selected[j]["text"] for j in ctx],
                                               [x0_translations[j] for j in ctx])
            elapsed_ms = int(round((time.monotonic_ns() - t0) / 1_000_000))
            items.append({"index": index, "source": row["text"], "translation": translation, "translate_ms": elapsed_ms})
            if (index + 1) == cb.PROBE_SENTENCES and slow_run_minutes is not None:
                projected = sum(i["translate_ms"] for i in items) / len(items) * len(selected) / 60000
                if projected > slow_run_minutes:
                    raise cb.TooSlowError(f"projected {projected:.1f} min > {slow_run_minutes} min")
            if peak_fn is not None and peak_stop_mb is not None and (index + 1) % cb.PROBE_SENTENCES == 0:
                if peak_fn() > peak_stop_mb:
                    raise cb.PeakRamError(f"peak working set {peak_fn()} MB > {peak_stop_mb} MB")
    except (cb.TooSlowError, cb.PeakRamError):
        shutil.rmtree(run_dir, ignore_errors=True)  # partial run: never leave a directory text-score could pick up
        raise
    pack_ids = [pack_id]
    result_path = os.path.join(run_dir, FILES["result"])
    result = {"items": items, "engine_version": engine_version, "pack_ids": pack_ids, "load_ms": load_ms}
    assert list(result) == KEYS["result"]
    cb._write(result_path, result)
    environment = dict(environment_fn(), warmup_sentence_translated_before_timing=True, variant=variant,
                       context_sentences=count)
    cb._write(os.path.join(run_dir, FILES["environment"]), environment, indent=2)
    manifest = {
        "run_id": run_id, "label": label, "direction": {"source_lang": source, "target_lang": target},
        "sentences_path": os.path.join(run_dir, FILES["sentences_copy"]), "sentence_ids": [r["sentence_id"] for r in selected],
        "result_path": result_path, "engine_version": engine_version, "pack_ids": pack_ids, "load_ms": load_ms,
        "started_wall_ms": started_wall_ms,
    }
    assert list(manifest) == KEYS["manifest"]
    cb._write(os.path.join(run_dir, FILES["manifest"]), manifest, indent=2)
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=sorted(CFG["variants"]))
    ap.add_argument("--sentences", required=True)
    ap.add_argument("--direction", required=True, help="vi:en or en:vi")
    ap.add_argument("--label", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--x0-result", help="text_translation_result.json of the X0 run of the same direction")
    ap.add_argument("--threads", type=int, default=CFG["threads"])
    ap.add_argument("--beam-size", type=int, default=CFG["beam_size"])
    a = ap.parse_args(argv)
    try:
        source, target = a.direction.split(":")
        rows = cb.load_sentences(a.sentences)
        selected = cb.select_sentences(rows, source, target)
        x0 = load_x0_translations(a.x0_result, len(selected))
        t0 = time.monotonic_ns()
        translator = ContextTranslator.load(CFG["model_dir"], CFG["ct2_options"], a.threads, a.beam_size)
        load_ms = int(round((time.monotonic_ns() - t0) / 1_000_000))
        manifest = run(translator, rows, variant=a.variant, source=source, target=target, label=a.label,
                       sentences_path=a.sentences, out_dir=a.out_dir, load_ms=load_ms, pack_id=CFG["pack_id"],
                       engine_version=f"{CFG['pack_id']}-{a.variant}-{CFG['engine_version_suffix']}",
                       environment_fn=lambda: cb.environment_report(a.threads, a.beam_size, CFG["model_dir"], load_ms),
                       x0_translations=x0, slow_run_minutes=CFG["slow_run_minutes"], peak_fn=cb.peak_working_set_mb,
                       peak_stop_mb=CFG["peak_ram_stop_mb"])
    except cb.CoreError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except cb.TooSlowError as exc:
        print(f"too_slow: {exc}", file=sys.stderr)
        return 3
    except cb.PeakRamError as exc:
        print(f"peak_ram: {exc}", file=sys.stderr)
        return 4
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
