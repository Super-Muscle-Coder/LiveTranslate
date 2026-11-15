"""S-017 Viec 0: record machine and library versions to results/survey/s017_env.txt (plain text, overwritten)."""
import datetime
import platform
import shutil
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "survey" / "s017_env.txt"
LIBRARIES = ("sherpa-onnx", "jiwer", "soundfile", "soxr", "psutil", "numpy", "pytest")
DISKS = (r"E:\\", r"C:\\")
BYTES_PER_GB = 2**30


def library_version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "NOT INSTALLED"


def cpu_name():
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_Processor).Name"], capture_output=True, text=True, timeout=30)
        return out.stdout.strip() or "unknown"
    except Exception as error:  # noqa: BLE001
        return f"unknown ({error!r})"


def main():
    lines = [f"S-017 environment, recorded {datetime.datetime.now().astimezone().isoformat()}",
             f"cpu: {cpu_name()}",
             f"physical cores: {psutil.cpu_count(logical=False)}  logical: {psutil.cpu_count(logical=True)}",
             f"ram total GB: {psutil.virtual_memory().total / BYTES_PER_GB:.1f}  available GB: "
             f"{psutil.virtual_memory().available / BYTES_PER_GB:.1f}",
             f"os: {platform.platform()}",
             f"python: {sys.version}", f"python executable: {sys.executable}",
             "decode mode: CPU only, num_threads=1 per recognizer (as the engine), greedy search"]
    lines += [f"{name}: {library_version(name)}" for name in LIBRARIES]
    lines.append(f"torch importable in this venv: {library_version('torch') != 'NOT INSTALLED'}")
    for disk in DISKS:
        usage = shutil.disk_usage(disk)
        lines.append(f"disk {disk} free GB: {usage.free / BYTES_PER_GB:.1f} of {usage.total / BYTES_PER_GB:.1f}")
    battery = psutil.sensors_battery()
    lines.append(f"battery: {'none' if battery is None else f'plugged={battery.power_plugged} percent={battery.percent}'}")
    lines.append(f"cpu percent over 5 s (machine quietness): {psutil.cpu_percent(interval=5)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
