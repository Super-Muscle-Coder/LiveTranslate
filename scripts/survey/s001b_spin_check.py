"""S-001b Viec 2 (phan C): check whether busy-wait (spin) can be switched off. Read-only inspection.

  python s001b_spin_check.py       # writes results/survey/s001b_spin_api_check.json

Everything is inspection of installed files / loaded DLLs; nothing is changed, no model downloaded.
"""
import datetime
import inspect
import json
import re
import sys
from importlib import metadata
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).parent))
import s001b_common as B  # noqa: E402

OUT = B.RESULTS / "s001b_spin_api_check.json"
CT2_MODEL = B.C.MODELS / "envit5_ct2_int8"
ORT_KEYS = ["session.intra_op.allow_spinning", "session.inter_op.allow_spinning",
            "session.intra_op_thread_affinities"]
OMP_KEYS = ["KMP_BLOCKTIME", "OMP_WAIT_POLICY", "KMP_LIBRARY", "GOMP_SPINCOUNT"]


def find_strings(path, needles):
    """Needle -> {ascii: bool, utf16: bool} (binary read only)."""
    data = Path(path).read_bytes()
    return {n: {"ascii": n.encode() in data, "utf16": n.encode("utf-16-le") in data} for n in needles}


def pe_version(path):
    data = Path(path).read_bytes()
    m = re.search(rb"(?:onnxruntime[^\x00]{0,40}?)(\d+\.\d+\.\d+)", data)
    return m.group(1).decode() if m else None


def sherpa_part():
    import sherpa_onnx as so
    root = Path(so.__file__).parent
    sigs = {n: str(inspect.signature(getattr(so.OfflineRecognizer, n)))
            for n in ("from_transducer", "from_moonshine")}
    spin_params = {n: [p for p in inspect.signature(getattr(so.OfflineRecognizer, n)).parameters
                       if re.search(r"spin|wait|affinit|session", p, re.I)] for n in sigs}
    hits = []
    for p in root.rglob("*.py"):
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if re.search(r"spin|allow_spinning|session_option|intra_op", line, re.I):
                hits.append(f"{p.relative_to(root)}:{i}: {line.strip()[:120]}")
    pyd = next(root.rglob("_sherpa_onnx*.pyd"))
    c_api = root / "lib" / "sherpa-onnx-c-api.dll"
    ort = root / "lib" / "onnxruntime.dll"
    needles = ORT_KEYS + ["intra_op_num_threads", "num_threads"]
    return {
        "sherpa_onnx_version": metadata.version("sherpa-onnx"),
        "sherpa_onnx_core_version": metadata.version("sherpa-onnx-core"),
        "python_signatures": sigs,
        "python_params_matching_spin_wait_affinity_session": spin_params,
        "python_package_text_hits_spin_session_intra_op": hits,
        "strings_in_binaries": {p.name: find_strings(p, ORT_KEYS) for p in (pyd, c_api)},
        "how": "inspect.signature of OfflineRecognizer.from_transducer / from_moonshine; regex over "
               "sherpa_onnx/**/*.py; byte search (ascii + utf-16-le) in _sherpa_onnx*.pyd and sherpa-onnx-c-api.dll",
        "ort_dll": str(ort), "ort_dll_size_bytes": ort.stat().st_size,
        "ort_dll_file_version": pe_version(ort),
        "ort_version_strings_in_dll": sorted({m.decode() for m in re.findall(rb"1\.\d{2}\.\d{1,2}", ort.read_bytes())}),
        "ort_dll_contains_config_keys": find_strings(ort, ORT_KEYS),
    }


def ct2_part():
    import ctranslate2
    tr = ctranslate2.Translator(str(CT2_MODEL), device="cpu", compute_type="int8", intra_threads=2, inter_threads=1)
    omp = sorted({Path(m.path).name for m in psutil.Process().memory_maps()
                  if re.search(r"iomp|vcomp|gomp|omp", Path(m.path).name, re.I)})
    all_dlls = sorted({Path(m.path).name for m in psutil.Process().memory_maps() if m.path.lower().endswith(".dll")})
    pkg = Path(ctranslate2.__file__).parent
    runtime_paths = [p for p in pkg.glob("*.dll") if re.search(r"iomp|vcomp|gomp", p.name, re.I)]
    del tr
    return {
        "ctranslate2_version": metadata.version("ctranslate2"),
        "omp_dlls_loaded_in_process_after_Translator": omp,
        "how_loaded": "psutil.Process().memory_maps() after creating ctranslate2.Translator (envit5_ct2_int8)",
        "dlls_in_ctranslate2_package_dir": sorted(p.name for p in pkg.glob("*.dll")),
        "runtime_binary_contains_env_names": {p.name: find_strings(p, OMP_KEYS) for p in runtime_paths},
        "loaded_dll_count": len(all_dlls),
    }


def main():
    sh = sherpa_part()
    ct = ct2_part()
    omp = ct["omp_dlls_loaded_in_process_after_Translator"]
    reachable = bool(sh["python_params_matching_spin_wait_affinity_session"]["from_transducer"]
                     or sh["python_package_text_hits_spin_session_intra_op"])
    rt_env = {}
    for name, found in next(iter(ct["runtime_binary_contains_env_names"].values()), {}).items():
        rt_env[name] = found["ascii"] or found["utf16"]
    applicable = [k for k in ("OMP_WAIT_POLICY", "KMP_BLOCKTIME") if rt_env.get(k)]
    doc = {
        "session": B.SESSION, "recorded_at": datetime.datetime.now().astimezone().isoformat(),
        "torch_imported": "torch" in sys.modules,
        "sherpa": sh, "ct2": ct,
        "sherpa_spin_option_reachable_from_python": reachable,
        "ort_has_allow_spinning_key": any(v["ascii"] or v["utf16"] for v in sh["ort_dll_contains_config_keys"].values()),
        "ct2_openmp_runtime": omp,
        "ct2_env_names_found_in_runtime_binary": rt_env,
        "ct2_env_variants_applicable": applicable,
        "doc_sources_to_cite": [
            "onnxruntime: include/onnxruntime/core/session/onnxruntime_session_options_config_keys.h "
            "(kOrtSessionOptionsConfigAllowIntraOpSpinning = session.intra_op.allow_spinning)",
            "Intel OpenMP runtime: KMP_BLOCKTIME and OMP_WAIT_POLICY documented in the OpenMP spec and Intel oneAPI docs",
        ],
        "notes": "A string found in a binary shows the runtime knows the name; it does not show the effect. "
                 "The effect is measured by the MT sweep (S-001b-2).",
    }
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("sherpa_spin_option_reachable_from_python", "ort_has_allow_spinning_key",
                                          "ct2_openmp_runtime", "ct2_env_variants_applicable")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
