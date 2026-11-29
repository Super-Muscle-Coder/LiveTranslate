# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-29#P014
# last_updated_at: 2026-11-29T12:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       unittest P-014: ảnh logo trình cài (D20: .iss khai đủ tệp, tệp có thật và là BMP, build_installer dừng khi thiếu thư mục và chép vào stage),
#       câu chào sinh từ bộ gói (D21: đủ 4 ngôn ngữ, phép cắn bỏ gói de, mã lạ dừng dựng, không còn "Click Next to install"),
#       IconFilename của hai lối tắt app. Biên dịch .iss thật bằng ISCC nằm ở test_iss_data_root (đã có wizard\ và WelcomeLanguages).
#       Không dựng gì, không mạng.
#     written_at: 2026-11-29
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import contextlib
import io
import re
import sys
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
import build_installer as bi  # noqa: E402
import installer_logic as il  # noqa: E402

ISS_PATH = PKG / "installer" / "LiveTranslate.iss"
WIZARD = PKG / "installer" / "wizard"


def iss_text() -> str:
    return ISS_PATH.read_text(encoding="utf-8-sig")


def asr(pack_id: str, *langs: str) -> dict:
    return {"file": f"{pack_id}-1.0.0.zip", "pack_id": pack_id, "version": "1.0.0", "kind": "asr", "languages": list(langs), "directions": []}


RELEASE_SET = [
    {"file": "vad-silero-1.0.0.zip", "pack_id": "vad-silero", "version": "1.0.0", "kind": "vad", "languages": [], "directions": []},
    asr("asr-vi", "vi"), asr("asr-en", "en"), asr("asr-ru", "ru"), asr("asr-de", "de"),
    {"file": "punct-1.0.0.zip", "pack_id": "punct", "version": "1.0.0", "kind": "punct", "languages": ["en", "de"], "directions": []},
]


def setup_value(text: str, key: str) -> str:
    m = re.search(rf"^{key}=(.*)$", text, re.M)
    assert m, key
    return m.group(1).strip()


class WizardImages(unittest.TestCase):
    def test_iss_lists_every_declared_file_and_each_exists_as_bmp(self) -> None:
        text = iss_text()
        for key, prefix in (("WizardImageFile", "wizard_large_"), ("WizardSmallImageFile", "wizard_small_")):
            files = setup_value(text, key).split(",")
            self.assertGreaterEqual(len(files), 7, key)
            for f in files:
                self.assertTrue(f.startswith("wizard\\" + prefix), f)
                p = PKG / "installer" / f.replace("\\", "/")
                self.assertTrue(p.is_file(), f)
                self.assertEqual(p.read_bytes()[:2], b"BM", f)

    def test_every_bmp_in_the_folder_is_declared(self) -> None:
        text = iss_text()
        declared = set(setup_value(text, "WizardImageFile").split(",")) | set(setup_value(text, "WizardSmallImageFile").split(","))
        on_disk = {"wizard\\" + p.name for p in WIZARD.glob("*.bmp")}
        self.assertEqual(declared, on_disk)

    def test_file_name_size_matches_bitmap_size(self) -> None:
        for p in WIZARD.glob("*.bmp"):
            w, h = map(int, re.search(r"_(\d+)x(\d+)\.bmp$", p.name).groups())
            data = p.read_bytes()
            self.assertEqual((int.from_bytes(data[18:22], "little"), int.from_bytes(data[22:26], "little", signed=True)), (w, h), p.name)

    def test_build_installer_points_at_the_folder(self) -> None:
        self.assertEqual(bi.WIZARD_DIR.resolve(), WIZARD.resolve())

    def test_build_installer_stops_when_wizard_folder_is_missing(self) -> None:
        with unittest.mock.patch.object(bi, "WIZARD_DIR", PKG / "installer" / "no_such_wizard"), \
             unittest.mock.patch.object(bi.build_guard, "check_out_dir", return_value=PKG), \
             contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                bi.main(["--out", str(PKG)])
        self.assertNotEqual(cm.exception.code, 0)
        self.assertIn("wizard", err.getvalue())

    def test_build_installer_copies_the_folder_next_to_the_iss(self) -> None:
        src = (PKG / "build_installer.py").read_text(encoding="utf-8")
        self.assertIn("shutil.copytree(WIZARD_DIR, stage / WIZARD_DIR.name", src)


class WelcomeText(unittest.TestCase):
    def test_current_release_set_names_all_four_languages(self) -> None:
        self.assertEqual(il.welcome_languages(RELEASE_SET), "Vietnamese, English, Russian and German")

    def test_bite_dropping_de_removes_german(self) -> None:
        without_de = [p for p in RELEASE_SET if p["pack_id"] != "asr-de"]
        text = il.welcome_languages(without_de)
        self.assertNotIn("German", text)
        self.assertEqual(text, "Vietnamese, English and Russian")

    def test_unknown_language_code_stops_the_build(self) -> None:
        with self.assertRaisesRegex(il.PackSetError, "'xx'"):
            il.welcome_languages(RELEASE_SET + [asr("asr-xx", "xx")])

    def test_no_asr_language_stops_the_build(self) -> None:
        with self.assertRaises(il.PackSetError):
            il.welcome_languages([RELEASE_SET[0]])

    def test_punct_languages_do_not_add_names(self) -> None:
        only_en = [RELEASE_SET[0], asr("asr-en", "en"), {**RELEASE_SET[-1], "languages": ["en"]}]
        self.assertEqual(il.welcome_languages(only_en), "English")

    def test_generated_inc_carries_the_list_and_iss_uses_it(self) -> None:
        packs = [{"file": "vad-silero-1.0.0.zip", "pack_id": "vad-silero", "version": "1.0.0", "zip_bytes": il.MB, "unpacked_bytes": il.MB}]
        inc = il.render_generated_inc(app_version="1", source_dir="s", packs_dir="p", out_dir="o", out_name="n", packs=packs,
                                      need={"app": 1, "temp": 1, "data": 1}, build_stamp="b", webview2_bootstrapper=None,
                                      welcome_languages=il.welcome_languages(RELEASE_SET))
        self.assertIn('#define WelcomeLanguages "Vietnamese, English, Russian and German"', inc)
        label = setup_value_messages(iss_text(), "WelcomeLabel2")
        self.assertIn("{#WelcomeLanguages}", label)
        for name in il.LANGUAGE_NAMES.values():
            self.assertNotIn(name, label)  # không viết cứng tên ngôn ngữ trong .iss

    def test_duplicate_click_next_sentence_is_gone(self) -> None:
        self.assertNotIn("Click Next to install", iss_text())


def setup_value_messages(text: str, key: str) -> str:
    m = re.search(rf"^{key}=(.*)$", text, re.M)
    assert m, key
    return m.group(1)


class ShortcutIcons(unittest.TestCase):
    def test_both_app_shortcuts_have_explicit_icon_and_license_shortcut_does_not(self) -> None:
        lines = [ln for ln in iss_text().splitlines() if ln.startswith("Name:") and "{autoprograms}" in ln or ln.startswith("Name: \"{autodesktop}")]
        app = [ln for ln in lines if 'Filename: "{app}\\LiveTranslate.exe"' in ln]
        self.assertEqual(len(app), 2)
        for ln in app:
            self.assertIn('IconFilename: "{app}\\LiveTranslate.exe"', ln)
        lic = [ln for ln in lines if "THIRD_PARTY_NOTICES" in ln]
        self.assertEqual(len(lic), 1)
        self.assertNotIn("IconFilename", lic[0])


if __name__ == "__main__":
    unittest.main()
