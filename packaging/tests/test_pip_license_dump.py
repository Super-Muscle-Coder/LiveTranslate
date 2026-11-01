# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P002
# last_updated_at: 2026-10-31T22:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Test P-002b F1 cho pip_license_dump.describe: gói không nêu giấy phép trong METADATA nhưng có dist-info/licenses/LICENSE (như clr_loader)
#       lấy nhãn từ dòng đầu của tệp; không có tệp hoặc dòng đầu là cả đoạn văn thì giữ None (-> "không tra được"); METADATA có nhãn thì thắng.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import importlib.metadata as md
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pip_license_dump as pld  # noqa: E402


def make_dist(root: Path, metadata_extra: str = "", license_file: tuple[str, str] | None = None) -> md.Distribution:
    info = root / "fake_pkg-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.4\nName: fake_pkg\nVersion: 1.0\n" + metadata_extra, encoding="utf-8")
    record = ["fake_pkg-1.0.dist-info/METADATA,,"]
    if license_file:
        rel, text = license_file
        (info / rel).parent.mkdir(parents=True, exist_ok=True)
        (info / rel).write_text(text, encoding="utf-8")
        record.append(f"fake_pkg-1.0.dist-info/{rel},,")
    (info / "RECORD").write_text("\n".join(record) + "\n", encoding="utf-8")
    return md.PathDistribution(info)


class DescribeLicense(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_label_from_license_file_in_licenses_folder(self) -> None:
        d = pld.describe(make_dist(self.root, license_file=("licenses/LICENSE", "MIT License\n\nCopyright (c) 2020 X\n")))
        self.assertIn("MIT License", d["license"])
        self.assertIn("LICENSE", d["license"])
        self.assertEqual(len(d["license_files"]), 1)

    def test_no_license_file_stays_unresolved(self) -> None:
        self.assertIsNone(pld.describe(make_dist(self.root))["license"])

    def test_long_first_line_is_not_used_as_a_label(self) -> None:
        d = pld.describe(make_dist(self.root, license_file=("LICENSE", "Permission is hereby granted, free of charge, to any person obtaining a copy of this\n")))
        self.assertIsNone(d["license"])
        self.assertEqual(len(d["license_files"]), 1)

    def test_metadata_label_wins_over_file(self) -> None:
        d = pld.describe(make_dist(self.root, "License: Apache-2.0\n", ("LICENSE", "MIT License\n")))
        self.assertEqual(d["license"], "Apache-2.0")

    def test_license_expression_means_no_file_label(self) -> None:
        d = pld.describe(make_dist(self.root, "License-Expression: BSD-3-Clause\n", ("LICENSE", "MIT License\n")))
        self.assertEqual(d["license_expression"], "BSD-3-Clause")
        self.assertIsNone(d["license"])

    def test_notice_file_is_not_a_license_title(self) -> None:
        d = pld.describe(make_dist(self.root, license_file=("NOTICE", "Some Product\n")))
        self.assertIsNone(d["license"])


if __name__ == "__main__":
    unittest.main()
