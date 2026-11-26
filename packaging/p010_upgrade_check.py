r"""P-010 upgrade check helper (runs an installed engine.exe in web mode on an isolated data_root).

    py -3.11 packaging\p010_upgrade_check.py before --app-dir <4.0.1 app> --data <data_root> --out <json>
        GET /settings, PUT some changed values, assess, run a short vi->en file session; writes what it saw.
    py -3.11 packaging\p010_upgrade_check.py after  --app-dir <5.0.0 app> --data <data_root> --out <json> [--before <json>]
        GET /settings and compare with the "before" run; list packs; open a vi->en session and (if the de/punct packs are present) a de lane.
Never overwrites --out. LOCALAPPDATA is pointed at a decoy so the real data folder is not touched.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p010_app_smoke as sm  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase", choices=["before", "after"])
    ap.add_argument("--app-dir", type=Path, required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--before", type=Path)
    args = ap.parse_args()
    assert not args.out.exists(), args.out
    decoy = args.out.parent / "decoy_localappdata"
    decoy.mkdir(exist_ok=True)
    wav = args.out.parent / "vi45.wav"
    if not wav.exists():
        sm.build_wav(wav, [(sm.clip("vi"), 45)])
    engine = sm.Engine(args.app_dir / "engine.exe", args.data, decoy)
    result: dict = {"phase": args.phase, "app_dir": str(args.app_dir)}
    try:
        status, settings = engine.call("GET", "/settings")
        result["settings_get_status"], result["settings_initial"] = status, settings
        if args.phase == "before":
            changed = dict(settings, subtitle_theme="dark", subtitle_font_scale=1.5, show_source_line=False)
            result["settings_put_status"] = engine.call("PUT", "/settings", changed)[0]
            result["settings_after_put"] = engine.call("GET", "/settings")[1]
        else:
            if args.before:
                saved = json.loads(args.before.read_text(encoding="utf-8"))["settings_after_put"]
                result["old_settings_kept"] = {k: (settings.get(k) == v) for k, v in saved.items()}
                result["new_keys_added"] = {k: settings[k] for k in settings if k not in saved}
            result["packs_listed"] = engine.call("GET", "/packs")
        began = time.monotonic()
        status, profile = engine.call("POST", "/machine/assess", {"force_recalibration": False}, timeout=900)
        result |= {"assess_status": status, "assess_seconds": round(time.monotonic() - began, 1), "tier": profile.get("tier") if isinstance(profile, dict) else profile}
        run = sm.session(engine, wav, sm.LANE_VI, sample_ram=False)
        result["session"] = {k: run.get(k) for k in ("start_status", "summary")}
        result["session_digest"] = sm.digest(run)
        if args.phase == "after":
            de_wav = args.out.parent / "de.wav"
            sm.build_wav(de_wav, [(sm.DE_WAV, None)])
            run = sm.session(engine, de_wav, [{"source_lang": "de", "target_langs": ["en"]}], sample_ram=False)
            result["session_de"] = {k: run.get(k) for k in ("start_status", "started", "summary")}
            result["session_de_digest"] = sm.digest(run)
    finally:
        engine.stop()
    result["engine_stderr_tail"] = engine.stderr[-10:]
    args.out.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("session_digest", "session_de_digest", "packs_listed")}, ensure_ascii=False)[:3500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
