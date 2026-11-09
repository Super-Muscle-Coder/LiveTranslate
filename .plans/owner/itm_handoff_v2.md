# Live Translate 2.0 — notes for the IT test (ITM)

Version 2.0.0 · installer `LiveTranslate-Setup-1373a82-20261109.exe` · about 1.07 GB.
Checksum (SHA-256): `22891de1d9996d5e9a6ab20231039c6c3ad0ad3d4da078bfd37ff2a5eb5b7c06`

## What it is
Live subtitles and translation of speech, running entirely on this computer. Audio and text are not sent anywhere. English and Vietnamese language packs are included; no internet connection is needed. New in 2.0: **Conversation mode** (two people speaking different languages, one shared subtitle window).

## Requirements
Windows 10 or 11 (64-bit), a normal PC with no graphics card (4-6 cores, 8-16 GB RAM), a working microphone. No administrator rights needed. Keep several GB of disk space free (Setup checks and stops with a message, installing nothing, if there is not enough).

## Install
1. Check the checksum if you like: `certutil -hashfile LiveTranslate-Setup-1373a82-20261109.exe SHA256`.
2. Run the installer and click Next / Install. The language packs install automatically (it takes a minute or two).
3. The installer is **not code-signed**. Windows SmartScreen or your antivirus may warn about it or block it. If so, restore or allow the file, and compare the checksum above before running it.
4. Start Live Translate from the desktop icon or the Start menu.

Upgrading from version 1.0 works the same way (run the new installer over the old one).

## Uninstall
Settings → Apps → Live Translate → Uninstall. It asks whether to also delete your settings and language packs; "No" keeps them.

## What to try (about 15 minutes, with the microphone)
1. **Open session → Test microphone**, then choose your microphone.
2. **One way** mode: pick From/To languages, press **Start**, speak, check the subtitles and translation appear while you talk. Press **Stop**.
3. **Conversation** mode: open **Languages**, tick both languages (Start stays locked until two are ticked), press **Start**.
   - The first language listens at once; the second shows a short waiting circle, then is ready.
   - Speak in the listening language. A card appears in the Subtitles window: your sentence on top, the translation below.
   - Press **Space** (next language) or **1 / 2** (choose directly) to switch who is heard, then speak in the other language. Repeat for about 10 turns.
   - Switch language right after finishing a sentence: the last sentence must still appear complete and in order.
4. Click the copy button in the Subtitles window ("Copy everything") and paste into Notepad: each turn should read `[hh:mm:ss] <language>: <sentence>` followed by `→ <language>: <translation>`.
5. Resize the window and hide/show the left navigation bar (the small button). The page should not jump.
6. Settings: switch the interface language English ⇄ Vietnamese.
7. Stop the session and start it again a few times; then check memory use in Task Manager.

## What to send back
- Anything that looks wrong, with what you did just before it.
- Open **Diagnostics → Make a diagnostic bundle**, then **Download**, and send the file. It contains the engine log and settings only: **no audio and no recognized text**.
- Your machine: Windows version, CPU model, RAM, microphone model.
- If, after installing, the install folder shows **two files named `unins*.exe`**, please also send the Setup log (`Setup Log ... .txt` in `%TEMP%`) and tell us what you did just before installing.

## Known limits
- The installer is unsigned (see above).
- Quality was measured mainly on one speaker; very short or non-translatable phrases (for example "Bye, yeah") may come back untranslated.
- Two languages per conversation in this version.
