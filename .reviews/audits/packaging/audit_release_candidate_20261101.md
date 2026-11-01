# Audit - release candidate LiveTranslate-Setup-70147a1-20261101.exe (owner manual check, 01/11/2026)

Orchestrator. Verdict: **Đạt có điều kiện** (accepted for hand-over to ITM / volunteer users). Evidence = owner's pasted output, screenshots and the Inno uninstall log; the owner ran the steps on the dev machine (Windows 11, build 10.0.26300).

## Build and automated checks (reviewed)
- Release build from clean tree: `release=true`, `dirty_tree=false`, git_head 70147a1, 4 packs (SHA-256 unchanged), VC++ DLLs unified to 14.52.37025.0 (C1 closed), notices unresolved=0. Installer SHA-256 `6a9056771d2814ebba763ed28c859d0fa330f3005fd0efb7c489145549f60c1a`, 1069.6 MB.
- Smoke installer 77 OK / 0 FAIL (incl. C2 a/b/c); `unittest discover packaging/tests` 117 OK.

## Manual check (common_cases section D)
| # | Case | Result | Evidence |
|---|---|---|---|
| 1 | Install without admin, shortcut, packs progress | Ok | owner statement |
| 5 | Packs bundled, usable at first launch (4 packs "Toàn vẹn") | Ok | owner statement |
| 3 | One window, no cmd | Ok | owner statement. Note: "subtitles-only window" opens in the default browser (to confirm as design, U-006) |
| 4 | Second launch -> "đang chạy" dialog, no second window | Ok | screenshot |
| 9/10 | vi->en and en->vi sessions, direction change | Ok | owner statement; engine logs show normal final/translate events |
| 14 | Non-pack zip rejected with clear message | Ok | owner statement |
| 16 | Diagnostics export with "Lưu thành" dialog | Ok | owner statement; bundle read by Orchestrator (no recognised/translated text in logs) |
| 17 | Mic permission off -> clear message + path to Settings, self-recovers after granting | Ok | owner statement |
| 18 | Unplug/replug mic -> "mất micro", auto-recover | Ok | owner statement |
| 13 | Close window mid-session -> no LiveTranslate/engine process left | Ok | tasklist: only `rsEngineSvc.exe` (antivirus, unrelated) |
| 7 | Overwrite install keeps settings, packs, marker | Ok | owner: fast, nothing lost; marker unchanged (mtime 09:51 before the overwrite) |
| 6 | Uninstall: data question, "No" keeps data | Ok | screenshot of dialog (Yes default, flag=1); Inno log: `User chose No` / `Data root kept`; settings.json (font scale 3.0) intact after uninstall and after reinstall; app folder removed; shortcuts removed |
| 20 | Sleep/wake mid-session | **Finding F-1** | below |

## Findings
- **F-1 (low, owner decision: not blocking).** After sleep/wake the Subtitle tab shows the mic-permission guide although the mic works. Cause (code + diagnostics read): engine emits `mic_silent` after >=2000 ms of exact digital zeros (`capture_audio` `digital_silence_notice_ms`); Windows returns zeros right after resume; when audio returns the engine only resets its counter and sends no recovery notice, and the UI keeps the notice until another notice or "Xóa phụ đề". Confirmed afterwards from the diagnostics: notices ARE logged as `publish.message_sent` with detail `notice:<code>`; session `s20261101T020549-3de6` shows `notice:mic_silent` at 09:07:14.719, 1.8 s after wake, and no notice after it while two sentences were recognised and translated. Proposed fix (deferred): engine emits existing `mic_recovered` when non-zero audio returns after `mic_silent`; UI clears `mic_silent` on `mic_recovered` or on a later subtitle of the same session; (notice logging already exists, no change needed). Fix scheduled as E-011, wave 17.
- **F-2 (closed, my error).** Earlier doubt that settings/exports/webview2 were lost by "keep data" is not reproduced: controlled run with `/LOG` keeps settings. The earlier loss happened before 09:52 during an uninstall/reinstall sequence run before the corrected instructions (most likely "Yes" = delete). Doubt about the installer rewriting the marker on overwrite also withdrawn (marker mtime unchanged by the overwrite).
- **F-3 (note).** My statement that the dev machine already had `%LOCALAPPDATA%\LiveTranslate` was wrong: the folder was created by the installer, so flag `=1` is correct. The `created_by_installer=0` path on the real default root stays source-checked + tested on test dirs only.

## Not verified (carried as "chưa kiểm")
Clean machine without WebView2, Defender/SmartScreen behaviour, Windows 10, real min-tier hardware (8 GB), `created_by_installer=0` on the real default root, hang of subtitles-only browser window design, sleep banner fix (F-1), pack check tab not auto-running (U-006 polish).

## Conditions for the verdict
1. Hand the exact file with the SHA-256 above; any rebuild is a new candidate.
2. Users send diagnostics (export) with bug reports; first reports decide the next session.
