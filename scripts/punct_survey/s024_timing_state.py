"""S-024 step 4, part 2: which machine states reproduce E-025's ~2x slower numbers? Same call as s024_timing (W=64, 1 ORT thread, fresh windows, 3 languages
rotating). Conditions: pinned to each logical CPU in turn (P-core vs E-core), and with N busy background processes. Also records power plan,
battery status and CPU clock. Numbers only.
  scripts\survey\.venv\Scripts\python scripts\punct_survey\s024_timing_state.py
Writes results/survey/s024_timing_state_<UTC stamp>.json (never overwrites)."""
import datetime
import json
import multiprocessing as mp
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s024_timing as T  # noqa: E402

CALLS, DROP = 60, 10


def busy(stop_at):
    x = 0
    while time.time() < stop_at:
        x += 1


def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()


def main():
    import psutil
    from models import HorizonRunner
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    corpus = {l: T.ref_words(l) for l in ("vi", "en", "ru")}
    r = HorizonRunner("horizon_small", threads=1)
    for w in T.fresh_windows(32, 5, corpus):
        r.predict_marks(w)
    proc = psutil.Process()
    all_cpus = list(range(psutil.cpu_count()))
    res = {"power_plan": ps("powercfg /getactivescheme"),
           "battery": ps("Get-CimInstance Win32_Battery | Select-Object BatteryStatus,EstimatedChargeRemaining | ConvertTo-Json -Compress"),
           "cpu_clock_mhz_now_max": ps("Get-CimInstance Win32_Processor | Select-Object CurrentClockSpeed,MaxClockSpeed | ConvertTo-Json -Compress"),
           "pinned": {}, "load": []}
    ws = T.fresh_windows(64, CALLS, corpus)
    for cpu in all_cpus:
        proc.cpu_affinity([cpu])
        time.sleep(0.5)
        ts = T.time_calls(r, ws)[DROP:]
        res["pinned"][str(cpu)] = T.summ(ts)
        print("cpu", cpu, res["pinned"][str(cpu)], flush=True)
    proc.cpu_affinity(all_cpus)
    for nb in (0, 4, 8):
        bg0 = T.bg_cpu(3)
        stop = time.time() + 60
        procs = [mp.Process(target=busy, args=(stop,)) for _ in range(nb)]
        [p.start() for p in procs]
        time.sleep(2)
        bg_during = T.bg_cpu(3)
        ts = T.time_calls(r, ws)[DROP:]
        [p.terminate() for p in procs]
        [p.join() for p in procs]
        res["load"].append({"busy_processes": nb, **T.summ(ts), "bg_cpu_before": bg0, "bg_cpu_with_load": bg_during})
        print(res["load"][-1], flush=True)
    path = T.OUT_DIR / f"s024_timing_state_{stamp}.json"
    assert not path.exists()
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    mp.freeze_support()
    main()
