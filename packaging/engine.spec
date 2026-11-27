# -*- mode: python ; coding: utf-8 -*-
# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-20#C003
# last_updated_at: 2026-11-20T12:00:00+07:00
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
#       datas: configs/, calibration/ và configs.toml của MỌI workflow có tệp đó (quét thư mục). Không collect-all, không UPX,
#       không onefile (điều cấm 6); hiddenimports chỉ có các tên nêu ở đoạn P-002 bên dưới. Console exe: đóng cmd là tắt engine (chủ ý với bản chạy thử).
#       P-002: thêm LiveTranslate.exe (console=False, điểm vào packaging/launcher_desktop.py, mặc định --mode desktop) cùng một Analysis
#       và một _internal với engine.exe. pywebview/pythonnet/clr_loader khai ở hiddenimports (desktop_shell import webview muộn nên
#       Analysis không thấy); hook webview/__pyinstaller của pywebview lấy DLL WebView2. 'main' khai để launcher import được.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
import os
from pathlib import Path

SRC = Path(os.environ["LT_ENGINE_SRC"]).resolve()

datas = [(str(SRC / "configs"), "configs"), (str(SRC / "calibration"), "calibration")]
for toml in sorted((SRC / "workflows").glob("*/configs.toml")):
    datas.append((str(toml), "workflows/" + toml.parent.name))

ICON = Path(SPECPATH) / "installer" / "livetranslate.ico"  # biểu tượng logo (P-011); thiếu thì dừng, không dựng exe không biểu tượng
if not ICON.is_file():
    raise SystemExit(f"icon missing: {ICON}")

LAUNCHER = Path(SPECPATH) / "launcher_desktop.py"  # SPECPATH: thư mục chứa spec (PyInstaller cấp; __file__ không có trong spec)

a = Analysis(
    [str(SRC / "main.py"), str(LAUNCHER)],
    pathex=[str(SRC)],
    binaries=[],
    datas=datas,
    hiddenimports=["main", "webview", "webview.platforms.edgechromium", "webview.platforms.winforms", "clr_loader", "pythonnet", "clr"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# a.scripts = móc chạy của PyInstaller + hai điểm vào; mỗi EXE giữ móc chạy và đúng một điểm vào của nó.
def scripts_for(entry: str):
    return [s for s in a.scripts if s[0] not in ("main", "launcher_desktop") or s[0] == entry]


exe = EXE(
    pyz,
    scripts_for("main"),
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
    icon=str(ICON),
)
app_exe = EXE(
    pyz,
    scripts_for("launcher_desktop"),
    [],
    exclude_binaries=True,
    name="LiveTranslate",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=True,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON),
)
coll = COLLECT(
    exe,
    app_exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="engine",
)
