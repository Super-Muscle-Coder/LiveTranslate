# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P002
# last_updated_at: 2026-10-31T20:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       unittest cho installer_logic.py và launcher_desktop.py (P-002 Việc 8.1). Zip gói mẫu dựng trong thư mục tạm theo đúng cấu trúc thật
#       (một thư mục gốc <pack_id>-<version>/, manifest.json BOM tùy ý, tệp giấy phép); nguồn mẫu: manifest của bốn gói thật trong
#       E:\LiveTranslate_models\packs đã đọc bằng tay, rút gọn cỡ tệp. Chạy: py -3.11 -m unittest discover packaging\tests
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import installer_logic as il  # noqa: E402
import launcher_desktop as ld  # noqa: E402


def make_pack(directory: Path, pack_id: str, version: str, kind: str, *, languages=(), directions=(), license_text: str | None = "LICENSE BODY\nline 2",
              bom: bool = False, folder: str | None = None, file_name: str | None = None) -> Path:
    manifest = {
        "manifest_version": 1, "pack_id": pack_id, "version": version, "kind": kind, "languages": list(languages),
        "directions": [{"source_lang": a, "target_lang": b} for a, b in directions],
        "files": [{"path": "model.bin", "sha256": "0" * 64, "size_bytes": 1000}, {"path": "LICENSE.txt", "sha256": "1" * 64, "size_bytes": 20}],
        "license": {"name": "Example-1.0", "attribution_text": "by Example", "license_text_file": "LICENSE.txt",
                    "upstream_url": "https://example.test/model", "upstream_revision": "r1"},
    }
    root = folder or f"{pack_id}-{version}"
    path = directory / (file_name or f"{pack_id}-{version}.zip")
    raw = json.dumps(manifest).encode("utf-8")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(f"{root}/manifest.json", (b"\xef\xbb\xbf" if bom else b"") + raw)
        z.writestr(f"{root}/model.bin", b"x" * 1000)
        if license_text is not None:
            z.writestr(f"{root}/LICENSE.txt", license_text)
    return path


def make_full_set(directory: Path) -> None:
    make_pack(directory, "vad-silero", "1.0.0", "vad")
    make_pack(directory, "asr-vi-zipformer", "1.0.0", "asr", languages=["vi"], bom=True)
    make_pack(directory, "asr-en-parakeet", "1.0.0", "asr", languages=["en"])
    make_pack(directory, "mt-envit5", "1.0.0", "mt", languages=["en", "vi"], directions=[("vi", "en"), ("en", "vi")])
    make_pack(directory, "asr-ru-vosk", "1.0.0", "asr", languages=["ru"])
    make_pack(directory, "mt-opus-en-ru", "1.0.0", "mt", languages=["en", "ru"], directions=[("en", "ru")])
    make_pack(directory, "mt-opus-ru-en", "1.0.0", "mt", languages=["en", "ru"], directions=[("ru", "en")])
    make_pack(directory, "asr-de-fastconformer", "1.0.0", "asr", languages=["de"])
    make_pack(directory, "mt-opus-de-en", "1.0.0", "mt", languages=["de", "en"], directions=[("de", "en")])
    make_pack(directory, "mt-opus-en-de", "1.0.0", "mt", languages=["en", "de"], directions=[("en", "de")])


class ScanPacksTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_full_set_is_accepted_and_hashed(self) -> None:
        make_full_set(self.dir)
        records = il.scan_packs_dir(self.dir)
        self.assertEqual([r["pack_id"] for r in records], ["asr-de-fastconformer", "asr-en-parakeet", "asr-ru-vosk", "asr-vi-zipformer", "mt-envit5", "mt-opus-de-en", "mt-opus-en-de", "mt-opus-en-ru", "mt-opus-ru-en", "vad-silero"])
        self.assertTrue(all(len(r["sha256"]) == 64 for r in records))
        self.assertEqual(records[0]["unpacked_bytes"], 1020)
        self.assertEqual(records[0]["license_text"], "LICENSE BODY\nline 2")

    def test_missing_asr_language_is_refused(self) -> None:
        make_full_set(self.dir)
        (self.dir / "asr-en-parakeet-1.0.0.zip").unlink()
        with self.assertRaisesRegex(il.PackSetError, "asr.*'en'"):
            il.scan_packs_dir(self.dir)

    def test_missing_asr_de_is_refused(self) -> None:
        """P-009: de is a required language, read from pack_set.toml (bite: remove 'de' from the toml and this goes red)."""
        make_full_set(self.dir)
        (self.dir / "asr-de-fastconformer-1.0.0.zip").unlink()
        with self.assertRaisesRegex(il.PackSetError, "asr.*'de'"):
            il.scan_packs_dir(self.dir)

    def test_missing_de_mt_route_is_refused(self) -> None:
        make_full_set(self.dir)
        (self.dir / "mt-opus-en-de-1.0.0.zip").unlink()
        with self.assertRaisesRegex(il.PackSetError, r"en->de"):
            il.scan_packs_dir(self.dir)

    def test_required_languages_come_from_the_shipped_config_and_include_de(self) -> None:
        cfg = il.load_pack_set_config()
        self.assertIn("de", cfg["required_languages"])
        self.assertEqual(cfg["required_languages"][:3], ("vi", "en", "ru"))
        self.assertFalse(hasattr(il, "REQUIRED_LANGUAGES"), "required languages must not be hard-coded in code")

    def test_config_drives_the_check_and_missing_keys_are_refused(self) -> None:
        cfg_file = self.dir / "cfg.toml"
        cfg_file.write_text('required_languages = ["vi", "en"]\npivot_language = "en"\noptional_kinds = []\n', encoding="utf-8")
        records = [{"kind": "vad", "pack_id": "v", "file": "v", "languages": [], "directions": []},
                   {"kind": "asr", "pack_id": "a", "file": "a", "languages": ["vi", "en"], "directions": []},
                   {"kind": "mt", "pack_id": "m", "file": "m", "languages": [], "directions": [("vi", "en"), ("en", "vi")]}]
        self.assertEqual(il.check_pack_coverage(records, il.load_pack_set_config(cfg_file)), [])
        self.assertNotEqual(il.check_pack_coverage(records), [])  # shipped config also needs ru and de
        cfg_file.write_text('required_languages = ["vi"]\n', encoding="utf-8")
        with self.assertRaises(il.PackSetError):
            il.load_pack_set_config(cfg_file)

    def test_punct_pack_is_optional_but_validated_when_present(self) -> None:
        make_full_set(self.dir)
        self.assertEqual(il.check_pack_coverage(il.scan_packs_dir(self.dir)), [])  # no punct: fine
        make_pack(self.dir, "punct-horizon-small", "1.0.0", "punct", languages=["vi", "en", "ru", "de"])
        self.assertEqual([r["pack_id"] for r in il.scan_packs_dir(self.dir) if r["kind"] == "punct"], ["punct-horizon-small"])
        make_pack(self.dir, "punct-bad", "1.0.0", "punct", languages=["fr"])
        with self.assertRaisesRegex(il.PackSetError, r"punct.*\['fr'\].*no 'asr'"):
            il.scan_packs_dir(self.dir)

    def test_punct_pack_without_languages_is_refused(self) -> None:
        make_full_set(self.dir)
        make_pack(self.dir, "punct-empty", "1.0.0", "punct", languages=[])
        with self.assertRaisesRegex(il.PackSetError, "declares no language"):
            il.scan_packs_dir(self.dir)

    def test_missing_asr_ru_is_refused(self) -> None:
        make_full_set(self.dir)
        (self.dir / "asr-ru-vosk-1.0.0.zip").unlink()
        with self.assertRaisesRegex(il.PackSetError, "asr.*'ru'"):
            il.scan_packs_dir(self.dir)

    def test_missing_ru_to_en_is_refused(self) -> None:
        make_full_set(self.dir)
        (self.dir / "mt-opus-ru-en-1.0.0.zip").unlink()
        with self.assertRaisesRegex(il.PackSetError, r"ru->en"):
            il.scan_packs_dir(self.dir)

    def test_vi_ru_is_reachable_through_english_only(self) -> None:
        problems = il.check_pack_coverage([
            {"kind": "vad", "pack_id": "v", "file": "v", "languages": [], "directions": []},
            {"kind": "asr", "pack_id": "a", "file": "a", "languages": ["vi", "en", "ru", "de"], "directions": []},
            {"kind": "mt", "pack_id": "m", "file": "m", "languages": [], "directions": [("vi", "en"), ("en", "vi"), ("en", "ru"), ("ru", "en"), ("en", "de"), ("de", "en")]}])
        self.assertEqual(problems, [])

    def test_missing_vad_is_refused(self) -> None:
        make_full_set(self.dir)
        (self.dir / "vad-silero-1.0.0.zip").unlink()
        with self.assertRaisesRegex(il.PackSetError, "vad"):
            il.scan_packs_dir(self.dir)

    def test_missing_translation_direction_is_refused(self) -> None:
        make_full_set(self.dir)
        (self.dir / "mt-envit5-1.0.0.zip").unlink()
        make_pack(self.dir, "mt-oneway", "1.0.0", "mt", languages=["en", "vi"], directions=[("vi", "en")])
        with self.assertRaisesRegex(il.PackSetError, r"en->vi"):
            il.scan_packs_dir(self.dir)

    def test_two_versions_of_asr_en_are_refused(self) -> None:
        make_full_set(self.dir)
        make_pack(self.dir, "asr-en-parakeet", "2.0.0", "asr", languages=["en"])
        with self.assertRaisesRegex(il.PackSetError, "pack_id 'asr-en-parakeet' appears in"):
            il.scan_packs_dir(self.dir)

    def test_same_pack_id_twice_is_refused(self) -> None:
        make_full_set(self.dir)
        make_pack(self.dir, "vad-silero", "1.1.0", "vad")
        with self.assertRaisesRegex(il.PackSetError, "pack_id 'vad-silero' appears in"):
            il.scan_packs_dir(self.dir)

    def test_empty_or_missing_folder_is_refused(self) -> None:
        with self.assertRaises(il.PackSetError):
            il.scan_packs_dir(self.dir / "nope")
        with self.assertRaises(il.PackSetError):
            il.scan_packs_dir(self.dir)

    def test_folder_name_must_match_manifest(self) -> None:
        make_pack(self.dir, "vad-silero", "1.0.0", "vad", folder="vad-silero-2.0.0")
        with self.assertRaisesRegex(il.PackSetError, "folder 'vad-silero-2.0.0' does not match manifest"):
            il.read_pack_zip(self.dir / "vad-silero-1.0.0.zip")

    def test_file_name_must_match_manifest(self) -> None:
        make_pack(self.dir, "vad-silero", "1.0.0", "vad", file_name="renamed.zip")
        with self.assertRaisesRegex(il.PackSetError, "file name"):
            il.read_pack_zip(self.dir / "renamed.zip")

    def test_corrupt_zip_is_refused(self) -> None:
        (self.dir / "broken-1.0.0.zip").write_bytes(b"not a zip")
        with self.assertRaisesRegex(il.PackSetError, "unreadable"):
            il.read_pack_zip(self.dir / "broken-1.0.0.zip")

    def test_missing_license_file_gives_none_not_a_guess(self) -> None:
        make_pack(self.dir, "vad-silero", "1.0.0", "vad", license_text=None)
        self.assertIsNone(il.read_pack_zip(self.dir / "vad-silero-1.0.0.zip")["license_text"])


class HashDriftTests(unittest.TestCase):
    def test_drift_is_listed_only_for_same_file(self) -> None:
        now = [{"file": "a.zip", "sha256": "b" * 64}, {"file": "c.zip", "sha256": "d" * 64}]
        before = [{"file": "a.zip", "sha256": "a" * 64}, {"file": "c.zip", "sha256": "d" * 64}, {"file": "gone.zip", "sha256": "e" * 64}]
        drift = il.compare_pack_hashes(now, before)
        self.assertEqual(len(drift), 1)
        self.assertTrue(drift[0].startswith("a.zip"))

    def test_previous_hashes_come_from_last_installer_record(self) -> None:
        index = [{"kind": "installer", "packs": [{"file": "x"}]}, {"zip": "portable"}, {"kind": "installer", "packs": [{"file": "y"}]}]
        self.assertEqual(il.previous_pack_hashes(index), [{"file": "y"}])
        self.assertEqual(il.previous_pack_hashes([{"zip": "portable"}]), [])


class GeneratedIncTests(unittest.TestCase):
    PACKS = [{"file": "vad-silero-1.0.0.zip", "pack_id": "vad-silero", "version": "1.0.0", "zip_bytes": 5 * il.MB, "unpacked_bytes": 7 * il.MB}]

    def render(self, **over) -> str:
        args = dict(app_version="0.1.0", source_dir=r"E:\b\stage\app", packs_dir=r"E:\packs", out_dir=r"E:\b", out_name="LiveTranslate-Setup-x",
                    packs=self.PACKS, need=il.space_needed_mb(100 * il.MB, self.PACKS), build_stamp="abc", webview2_bootstrapper=r"E:\b\cache\w.exe",
                    welcome_languages="Vietnamese and English")
        args.update(over)
        return il.render_generated_inc(**args)

    def test_contains_pack_list_and_files_without_compression(self) -> None:
        text = self.render()
        self.assertIn('#define PackList "vad-silero-1.0.0.zip;vad-silero;1.0.0"', text)
        self.assertIn('Source: "E:\\packs\\vad-silero-1.0.0.zip"; DestDir: "{tmp}\\packs"; Flags: deleteafterinstall nocompression', text)
        self.assertIn("MicrosoftEdgeWebview2Setup.exe", text)

    def test_no_bootstrapper_line_when_none(self) -> None:
        self.assertNotIn("MicrosoftEdgeWebview2Setup", self.render(webview2_bootstrapper=None))

    def test_quote_in_path_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.render(packs_dir='E:\\pa"cks')

    def test_space_need_rounds_up_and_adds_headroom(self) -> None:
        need = il.space_needed_mb(100 * il.MB + 1, self.PACKS)
        self.assertEqual(need, {"app": 101 + 50, "temp": 5 + 50, "data": 7 + il.APP_HEADROOM_MB})


class NoticesTests(unittest.TestCase):
    def render(self, pip, node, packs, unresolved):
        comps = il.runtime_components(python_version="3.11.9", pyinstaller_version="6.22.3",
                                      vc_dlls=[{"name": "MSVCP140.dll", "file_version": "14.52"}], inno_version="7.1.1")
        return il.render_notices(app_name="Live Translate", app_version="0.1.0", pip_packages=pip, node_packages=node, packs=packs,
                                 components=comps, unresolved=unresolved)

    def test_license_text_is_verbatim_and_unknown_is_marked(self) -> None:
        packs = [{"pack_id": "mt-x", "version": "1.0.0", "kind": "mt", "license": {"name": "CC-BY-4.0", "attribution_text": "Org", "upstream_url": "u"},
                  "license_text": "Line A\n  indented B"}]
        pip = [{"name": "known", "version": "1.0", "license_expression": "MIT", "home_page": "https://h", "license_files": [("LICENSE", "MIT text")]},
               {"name": "mystery", "version": "2.0", "license_expression": None, "license": None, "home_page": None, "license_files": []}]
        unresolved: list[str] = []
        text = self.render(pip, [{"name": "react", "version": "18", "license": "MIT"}, {"name": "odd", "version": "1", "license": None}], packs, unresolved)
        self.assertIn("      | Line A\n      |   indented B", text)
        self.assertIn("License: CC-BY-4.0", text)
        self.assertIn("* mystery 2.0\n    License: not found", text)
        self.assertIn("pip mystery: license", unresolved)
        self.assertIn("npm odd: license", unresolved)
        self.assertIn("pack mt-x: license.upstream_revision", unresolved)
        self.assertNotIn("pip known: license", unresolved)

    def test_pack_without_license_text_is_reported(self) -> None:
        unresolved: list[str] = []
        self.render([], [], [{"pack_id": "p", "version": "1", "kind": "vad", "license": {}, "license_text": None}], unresolved)
        self.assertIn("pack p: license text file", unresolved)
        self.assertIn("pack p: license.name", unresolved)


class NoticesEnglishTests(unittest.TestCase):
    """P-004: nhãn và tiêu đề THIRD_PARTY_NOTICES bằng tiếng Anh (dán lại chuỗi tiếng Việt thì đỏ)."""

    VI = re.compile("[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.IGNORECASE)

    def test_rendered_notices_have_no_vietnamese(self) -> None:
        comps = il.runtime_components(python_version="3.11.9", pyinstaller_version="6.22.3",
                                      vc_dlls=[{"name": "MSVCP140.dll", "file_version": "14.52"}], inno_version="7.1.1")
        packs = [{"pack_id": "p", "version": "1", "kind": "vad", "license": {}, "license_text": None}]
        pip = [{"name": "a", "version": "1", "license_expression": None, "license": None, "home_page": None, "license_files": []}]
        text = il.render_notices(app_name="Live Translate", app_version="2.0.0", pip_packages=pip,
                                 node_packages=[{"name": "n", "version": None, "license": None}],
                                 packs=packs, components=comps, unresolved=[])
        self.assertEqual([ln for ln in text.splitlines() if self.VI.search(ln)], [])
        self.assertIn("    Source archive: not found", text)
        self.assertIn("    Attribution: not found", text)

    def test_guard_detects_vietnamese(self) -> None:
        self.assertTrue(self.VI.search("Giấy phép"))


class ReleaseAndNameTests(unittest.TestCase):
    def test_release_refuses_dirty_tree(self) -> None:
        with self.assertRaises(il.ReleaseError):
            il.check_release(release=True, dirty_tree=True, source_mode="worktree")

    def test_release_refuses_head_mode(self) -> None:
        with self.assertRaises(il.ReleaseError):
            il.check_release(release=True, dirty_tree=False, source_mode="head")

    def test_release_accepts_clean_worktree_and_non_release_accepts_all(self) -> None:
        il.check_release(release=True, dirty_tree=False, source_mode="worktree")
        il.check_release(release=False, dirty_tree=True, source_mode="head")

    def test_installer_name_flags_dirty_and_never_overwrites(self) -> None:
        self.assertEqual(il.installer_name("a" * 40, True, "20261031", set()), "LiveTranslate-Setup-aaaaaaa-dirty-20261031.exe")
        taken = {"LiveTranslate-Setup-aaaaaaa-20261031.exe"}
        self.assertEqual(il.installer_name("a" * 40, False, "20261031", taken), "LiveTranslate-Setup-aaaaaaa-20261031-2.exe")


class LauncherTests(unittest.TestCase):
    def test_adds_desktop_mode_when_missing(self) -> None:
        self.assertEqual(ld.with_default_mode([]), ["--mode", "desktop"])
        self.assertEqual(ld.with_default_mode(["--data-root", "D"]), ["--mode", "desktop", "--data-root", "D"])

    def test_keeps_explicit_mode(self) -> None:
        self.assertEqual(ld.with_default_mode(["--mode", "web"]), ["--mode", "web"])
        self.assertEqual(ld.with_default_mode(["--mode=cli", "x"]), ["--mode=cli", "x"])


class IsccVersion(unittest.TestCase):
    def test_version_from_first_line_of_help(self) -> None:
        v, line = il.parse_iscc_version("Inno Setup 7 Command-Line Compiler\nCopyright (C) 1997-2026\n")
        self.assertEqual((v, line), ("7", "Inno Setup 7 Command-Line Compiler"))
        self.assertEqual(il.parse_iscc_version("\n  Inno Setup 6.2.2 Command-Line Compiler\n")[0], "6.2.2")

    def test_unrecognised_first_line_gives_none_but_keeps_line(self) -> None:
        self.assertEqual(il.parse_iscc_version("Something else\n"), (None, "Something else"))
        self.assertEqual(il.parse_iscc_version(""), (None, None))

    def test_zero_file_version_is_not_reported(self) -> None:
        self.assertEqual(il.pick_iscc_version("0.0.0.0", "7"), "7")
        self.assertEqual(il.pick_iscc_version(None, "7"), "7")
        self.assertEqual(il.pick_iscc_version("", None), None)

    def test_real_file_version_wins(self) -> None:
        self.assertEqual(il.pick_iscc_version("7.1.1.0", "7"), "7.1.1.0")


if __name__ == "__main__":
    unittest.main()
