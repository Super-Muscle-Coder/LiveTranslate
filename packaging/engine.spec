# -*- mode: python ; coding: utf-8 -*-
# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P001a
# last_updated_at: 2026-10-31T10:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Spec PyInstaller onedir cho engine (P-001a). Nguồn engine do build_portable.py chép từ git ls-files vào LT_ENGINE_SRC.
#       datas: configs/, calibration/ và configs.toml của MỌI workflow có tệp đó (quét thư mục). Không hidden-import, không
#       collect-all, không UPX, không onefile (điều cấm 6). Console exe: đóng cmd là tắt engine (chủ ý với bản chạy thử).
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
import os
from pathlib import Path

SRC = Path(os.environ["LT_ENGINE_SRC"]).resolve()

datas = [(str(SRC / "configs"), "configs"), (str(SRC / "calibration"), "calibration")]
for toml in sorted((SRC / "workflows").glob("*/configs.toml")):
    datas.append((str(toml), "workflows/" + toml.parent.name))

a = Analysis(
    [str(SRC / "main.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="engine",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="engine",
)
