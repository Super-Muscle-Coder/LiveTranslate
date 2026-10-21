"""Append one environment record to results/survey/s001_env.jsonl (Viec 1).

Run with the survey venv: scripts\\survey\\.venv\\Scripts\\python scripts\\survey\\env_report.py
All values are measured at run time; `deviations` lists differences against the
"Thong tin da chot" table of the S-001 plan.
"""
import datetime
import json
import platform
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).parent))
from cpu_topology import derive_sets, read_topology  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "survey" / "s001_env.jsonl"
AV_NAMES = {"aswengsrv", "avgsvc", "rsengine svc", "rsenginesvc", "avgui", "avastsvc", "avgwdsvc",
            "msmpeng", "avgidsagent", "wsc_proxy", "avastui"}
LIBS = ["sherpa-onnx", "ctranslate2", "sentencepiece", "numpy", "soundfile", "soxr", "psutil",
        "huggingface_hub", "transformers", "torch", "jiwer"]
GUID_BEST_PERF = "ded574b5-45a0-4f42-8737-46345c09c238"


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True)
    return r.stdout.strip()


def lib_versions():
    out = {}
    for name in LIBS:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    return out


def power_mode():
    scheme = ps("powercfg /getactivescheme")
    overlay = None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes") as k:
            overlay, _ = winreg.QueryValueEx(k, "ActiveOverlayAcPowerScheme")
    except OSError as e:
        overlay = f"unreadable: {e}"
    return scheme, overlay


def main():
    deviations = []
    cpu_name = ps("(Get-CimInstance Win32_Processor).Name")
    phys = psutil.cpu_count(logical=False)
    logi = psutil.cpu_count(logical=True)
    mem = json.loads(ps("Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,"
                        "ConfiguredClockSpeed,Manufacturer | ConvertTo-Json -Compress") or "[]")
    if isinstance(mem, dict):
        mem = [mem]
    sticks = [{"capacity_gb": round(int(m["Capacity"]) / 2**30, 1), "speed_mts": m.get("Speed"),
               "configured_mts": m.get("ConfiguredClockSpeed"), "maker": (m.get("Manufacturer") or "").strip()}
              for m in mem]
    ram_total_gb = round(psutil.virtual_memory().total / 2**30, 2)
    os_info = ps("(Get-CimInstance Win32_OperatingSystem | % { $_.Caption + ' | ' + $_.Version })")
    scheme, overlay = power_mode()
    batt = psutil.sensors_battery()
    plugged = None if batt is None else batt.power_plugged
    procs = sorted({p.info["name"] for p in psutil.process_iter(["name"])
                    if p.info["name"] and p.info["name"].lower().removesuffix(".exe") in AV_NAMES})
    topo = read_topology()
    sets, verified = derive_sets(topo)
    drive = psutil.disk_usage("E:\\")
    py_path = sys.executable

    if "12450HX" not in cpu_name:
        deviations.append(f"cpu_name differs: {cpu_name}")
    if (phys, logi) != (8, 12):
        deviations.append(f"cores differ: physical={phys} logical={logi}")
    if len(sticks) != 2 or any(s["capacity_gb"] != 16 for s in sticks):
        deviations.append(f"ram sticks differ: {sticks}")
    if not sys.version.startswith("3.11"):
        deviations.append(f"python differs: {sys.version}")
    if str(overlay).lower() != GUID_BEST_PERF:
        deviations.append(f"power overlay is {overlay}, not Best performance ({GUID_BEST_PERF})")
    if plugged is not True:
        deviations.append(f"power_plugged={plugged}")
    if not procs:
        deviations.append("no antivirus process found (plan expected Avast/AVG)")
    if sets != {"E4": [8, 9, 10, 11], "P4": [0, 2, 4, 6], "full": list(range(12))}:
        deviations.append(f"affinity sets differ from plan table: {sets}")
    if drive.free < 10 * 2**30:
        deviations.append(f"E: free {drive.free/2**30:.1f} GB < 10 GB")

    rec = {
        "session": "S-001",
        "recorded_at": datetime.datetime.now().astimezone().isoformat(),
        "python": sys.version, "python_exe": py_path, "libs": lib_versions(),
        "cpu_name": cpu_name, "cpu_physical_cores": phys, "cpu_logical_threads": logi,
        "ram_total_gb": ram_total_gb, "ram_sticks": sticks,
        "os": os_info, "platform": platform.platform(),
        "power_scheme": scheme, "power_overlay_ac": overlay,
        "power_plugged": plugged,
        "av_present": bool(procs), "av_processes": procs,
        "cpu_topology": topo, "topology_verified": verified, "affinity_sets": sets,
        "disk_E_free_gb": round(drive.free / 2**30, 1),
        "monotonic_clock_resolution": time.get_clock_info("perf_counter").resolution,
        "deviations": deviations,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps({k: rec[k] for k in ("cpu_name", "av_processes", "power_overlay_ac",
                                          "power_plugged", "affinity_sets", "deviations")}, indent=1))


if __name__ == "__main__":
    main()
