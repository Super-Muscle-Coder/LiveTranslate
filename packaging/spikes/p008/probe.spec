# -*- mode: python ; coding: utf-8 -*-
# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: spike
# last_updated_by: coding-agent@2026-11-27#P013
# last_updated_at: 2026-11-27T16:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: [results/packaging/p008_report.md]
#
# NOTES:
#   - content: >
#       Tệp spec PyInstaller (onedir, không UPX) của probe P-008; chỉ dùng cho spike, không vào bộ cài. Giữ nguyên nội dung dưới khối này.
#     written_at: 2026-11-27
# ===WCA-CHECKPOINT-END===
# P-008 spike spec (throwaway). onedir, no UPX, no collect-all. Probe imports sherpa_onnx, soxr, numpy and (full variant) onnxruntime + tokenizers.
from pathlib import Path
a = Analysis([str(Path(SPECPATH) / "probe.py")], pathex=[], binaries=[], datas=[], hiddenimports=[], hookspath=[], runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="probe", debug=False, strip=False, upx=False, console=True)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="probe")
