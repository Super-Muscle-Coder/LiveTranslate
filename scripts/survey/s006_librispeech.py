# ===WCA-CHECKPOINT-START===
# workflow: survey
# clause: none
# component: s006_librispeech
# last_updated_by: coding-agent@2026-10-31#009
# last_updated_at: 2026-10-31T11:00:00+07:00
#
# EXPERIENCES:
#   - id: survey-EXP-S006-004
#     content: >
#       Giải mã đúng cấu hình S-002 (s002_asr.build/decode_function: cùng tệp mô hình, num_threads=2, greedy, cả câu,
#       không VAD, model_type=""). Chờ lệnh "chạy" của chủ dự án trước bước nặng (E-009f chạy cùng lúc). Ghi từng câu,
#       chạy lại thì bỏ qua câu đã có.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES: []
# ===WCA-CHECKPOINT-END===
"""S-006 Viec 3: decode LibriSpeech test-clean with Parakeet exactly as S-002 did, score with rule S3.

  python s006_librispeech.py [--approved] [--limit N]
Without --approved prints the gate line and waits for the project owner to type `chạy` on stdin.
--limit N decodes only the first N undone utterances (smoke check). Resumable.
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s002_asr as A  # noqa: E402
import s002_common as C  # noqa: E402
import s006_common as S  # noqa: E402


def wait_for_owner() -> bool:
    print(S.GATE_LINE, flush=True)
    answer = sys.stdin.readline().strip().lower()
    return answer == S.GATE_ANSWER


def run(limit: int | None) -> int:
    items = S.read_transcripts(S.SUBSET_DIR)
    if not items:
        print("S-006: STOP - no LibriSpeech utterances found; run s006_fetch.py first")
        return 2
    spec = A.MODELS[S.MODEL_KEY]
    started = time.perf_counter()
    recognizer = A.build(spec)
    load_seconds = time.perf_counter() - started
    decode = A.decode_function(spec, recognizer)
    done = S.done_utterances()
    todo = [item for item in items if item[0] not in done]
    if limit is not None:
        todo = todo[:limit]
    lib = C.lib_version(A.LIB_PACKAGES[spec["kind"]])
    print(f"utterances total {len(items)}, done {len(done)}, to do {len(todo)}", flush=True)
    for count, (utt_id, speaker, chapter, text, flac) in enumerate(todo, 1):
        samples, source_rate = S.read_flac_16k(flac)
        t0 = time.perf_counter()
        hypothesis, _ = decode(samples)
        seconds = time.perf_counter() - t0
        row = {"session": S.SESSION, "kind": "utterance", "utt_id": utt_id, "speaker_id": speaker, "chapter_id": chapter,
               "subset": S.SUBSET, "model": S.MODEL_KEY, "reference": text, "hypothesis": hypothesis,
               **S.count_errors_pair(text, hypothesis), "audio_seconds": round(len(samples) / C.SAMPLE_RATE, 3),
               "decode_seconds": round(seconds, 4), "source_sample_rate": source_rate, "num_threads": C.ASR_THREADS,
               "core_limit_simulated": False, "library": A.LIB_PACKAGES[spec["kind"]], "library_version": lib,
               "machine_note": "machine shared with another session: decode_seconds is NOT a speed measurement",
               "recorded_at": C.now_iso()}
        C.append_jsonl(S.ASR_OUT, [row])
        if count % 100 == 0:
            print(f"{count}/{len(todo)}", flush=True)
    C.append_jsonl(S.RESULTS / "s006_run_log.jsonl",
                   [{"session": S.SESSION, "step": "librispeech", "status": "ok", "model": S.MODEL_KEY,
                     "decoded_now": len(todo), "load_seconds": round(load_seconds, 3), "recorded_at": C.now_iso()}])
    print("done", len(todo), flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved", action="store_true", help="the owner already typed `chạy` in the chat")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    if not args.approved and not wait_for_owner():
        print("S-006: not approved, nothing decoded")
        return 1
    return run(args.limit)


if __name__ == "__main__":
    sys.exit(main())
