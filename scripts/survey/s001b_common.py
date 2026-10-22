"""Shared helpers for S-001b measurement scripts (reuses survey_common by import; S-001 files untouched).

Adds: CPU-time accounting (cpu_over_wall), five core sets, 10% baseline limit, child processes with env.
Must stay torch-free.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).parent))
import survey_common as C  # noqa: E402
from cpu_topology import read_topology  # noqa: E402

RESULTS = C.RESULTS
SESSION = "S-001b-1"
BASELINE_LIMIT_PCT = 10.0
BASELINE_RETRY_S = 10
BASELINE_MAX_WAIT_S = 120
EXPECTED_SETS = {"P2": [0, 2], "P2HT": [0, 1, 2, 3], "P4": [0, 2, 4, 6],
                 "P4HT": [0, 1, 2, 3, 4, 5, 6, 7], "E4": [8, 9, 10, 11]}


def derive_extra_sets(topo):
    """Five core sets from measured topology. Returns (sets, deviations)."""
    topo = sorted(topo, key=lambda t: t["logical"])
    classes = sorted({t["efficiency_class"] for t in topo})
    e_cls, p_cls = classes[0], classes[-1]
    cores = {}
    for t in topo:
        if t["efficiency_class"] == p_cls:
            cores.setdefault(t["core"], []).append(t["logical"])
    p_cores = [cores[k] for k in sorted(cores)]
    sets = {
        "P2": [c[0] for c in p_cores[:2]],
        "P2HT": [x for c in p_cores[:2] for x in c],
        "P4": [c[0] for c in p_cores[:4]],
        "P4HT": [x for c in p_cores[:4] for x in c],
        "E4": [t["logical"] for t in topo if t["efficiency_class"] == e_cls][:4],
    }
    dev = [f"{k}: measured {v} != plan {EXPECTED_SETS[k]}" for k, v in sets.items() if v != EXPECTED_SETS[k]]
    return sets, dev


_TOPO = read_topology()
SETS, SET_DEVIATIONS = derive_extra_sets(_TOPO) if _TOPO else (EXPECTED_SETS, ["topology API unavailable"])
_CORE_OF = {t["logical"]: t["core"] for t in (_TOPO or [])}


def extra_sets():
    return SETS


def apply_affinity(set_name):
    cpus = SETS[set_name]
    psutil.Process().cpu_affinity(cpus)
    return cpus


def physical_cores_in_set(cpus):
    return len({_CORE_OF.get(c, c) for c in cpus})


def baseline_cpu():
    """Mean system CPU% over 10 s; retry every 10 s up to 120 s while > 10%. Returns (mean, noisy)."""
    waited = 0
    while True:
        samples = [psutil.cpu_percent(interval=1) for _ in range(10)]
        mean = sum(samples) / len(samples)
        if mean <= BASELINE_LIMIT_PCT or waited >= BASELINE_MAX_WAIT_S:
            return round(mean, 2), mean > BASELINE_LIMIT_PCT
        time.sleep(BASELINE_RETRY_S)
        waited += BASELINE_RETRY_S + 10


def cpu_times_snapshot():
    """(process cpu seconds user+system, monotonic seconds)."""
    t = psutil.Process().cpu_times()
    return t.user + t.system, time.perf_counter()


def cpu_stats(start, end):
    cpu = end[0] - start[0]
    wall = end[1] - start[1]
    return {"cpu_seconds_total": round(cpu, 4), "wall_seconds_total": round(wall, 4),
            "cpu_over_wall": round(cpu / wall, 3) if wall > 0 else None}


def common_fields(set_name, cpus, threads, baseline, noisy):
    base = C.common_fields(set_name, cpus, threads, baseline, noisy)
    base.update(session=SESSION, logical_cpus_available=len(cpus),
                physical_cores_in_set=physical_cores_in_set(cpus), spin_disabled=False)
    return base


def run_child_env(args, env=None, timeout=3600):
    """Run `python script args` in a fresh process with extra env vars; returns last JSON stdout line."""
    import os
    full = {**os.environ, **(env or {})}
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True, timeout=timeout, env=full)
    if r.returncode != 0:
        raise RuntimeError(f"child failed rc={r.returncode}: {r.stderr[-800:]}")
    for line in reversed(r.stdout.strip().splitlines()):
        if line.startswith("{") or line.startswith("["):
            return json.loads(line)
    raise RuntimeError("no JSON from child: " + r.stdout[-400:])


def done_keys(path, key_fields):
    """Keys of configs already recorded with status ok (for resume)."""
    out = set()
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("status") == "ok":
                out.add(tuple(r.get(k) for k in key_fields))
    return out


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(RESULTS / "_s001b_run.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")
