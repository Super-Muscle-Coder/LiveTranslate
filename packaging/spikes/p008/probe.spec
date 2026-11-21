# -*- mode: python ; coding: utf-8 -*-
# P-008 spike spec (throwaway). onedir, no UPX, no collect-all. Probe imports sherpa_onnx, soxr, numpy and (full variant) onnxruntime + tokenizers.
from pathlib import Path
a = Analysis([str(Path(SPECPATH) / "probe.py")], pathex=[], binaries=[], datas=[], hiddenimports=[], hookspath=[], runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="probe", debug=False, strip=False, upx=False, console=True)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="probe")
