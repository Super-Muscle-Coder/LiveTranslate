# Live Translate 5.0.0: release notes

Release date: 30/11/2026 · Build `a96f555`

Installer: `LiveTranslate-Setup-a96f555-20261129.exe`, 2 205 968 052 bytes.
SHA-256: `c49794daf17fdec1e92d5ef7b010574b2bbd0f056a87747de854e4410480e7d6`

Live Translate shows live subtitles and translates speech entirely on your computer. Audio and text are never sent anywhere. It runs on the CPU only, so it does not need a graphics card or an internet connection.

## What's new since 4.0.1

- **German.** German speech recognition is new in this release, with translation German → English and German → Vietnamese (through English), the directions measured for this release. The app now has four languages: Vietnamese, English, Russian and German.
- **Sentence assembly is on by default.**
  - Punctuation is restored by a dedicated model.
  - Sentences are committed by meaning instead of only at pauses, so subtitles read as whole, punctuated sentences.
  - If the punctuation pack cannot load, the app falls back to the 4.0.x behaviour instead of failing.
- **Light and dark themes.** Choose Light, Dark or Follow Windows in Settings.
- **Logo.** The new logo is used for the app, its shortcuts, the installer pages and the browser tab. The side navigation shows the logo, in blue on light and white on dark.
- **Conversation mode keeps the start of the sentence.** If you switch the listening language shortly after the other person has started speaking (up to about 0.6 s), their first words are no longer lost.
- **Language packs are checked automatically when the app starts.**
- Many fixes and clean-ups in the user interface and the engine.

## Installing

- Run the installer. Windows may show a SmartScreen warning because the installer is not code-signed. Choose **More info → Run anyway**.
- Google Drive may say it cannot scan the file for viruses because it is large. This is expected for a file over 2 GB.
- No administrator rights are needed. The installer installs for the current user only.
- Installing over 4.0.x keeps your settings and language packs.
- If the very first install of a new installer fails, close all installer windows and run it again.
- Start the app from the **Start Menu or Desktop shortcut**.

## Known limitations

| # | Limitation |
|---|---|
| 1 | Continuous English speech, including English spoken with a Vietnamese accent, commits sentences more slowly: about 5.6–7.2 s at the 95th percentile |
| 2 | English recognition is less accurate for accented speech |
| 3 | German was tested with male voices only |
| 4 | In conversation mode, if you switch language while the other person is already speaking, the previous language may show a few garbled words from the new speaker |
| 5 | If you switch language later than about 0.6 s after the other person starts speaking, their first words can still be lost. Switch as early as you can |
| 6 | The installer is not code-signed, so Windows shows a SmartScreen warning |
| 7 | Language packs do not update themselves. The installer is about 2.2 GB |
| 8 | Performance on the minimum target hardware (4–6 cores, 8 GB RAM) has not been measured. A 3-language session uses about 2.5 GB of working memory |
| 9 | If you install to a custom data folder from the command line (`/DataRoot`), start the app from its shortcut. Starting `LiveTranslate.exe` directly uses the default data folder |
