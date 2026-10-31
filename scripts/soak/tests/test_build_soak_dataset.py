"""Test của build_soak_dataset: dữ liệu tổng hợp viết tay, không dùng bộ dữ liệu thật."""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build_soak_dataset as B  # noqa: E402


def clip(clip_id, split="selection", language="vi", duration=1000, silent=False):
    return {"clip_id": clip_id, "speaker_id": "none" if silent else "spk01", "split": split, "language": language,
            "audio_file": f"audio/spk01/{clip_id}.wav", "duration_ms": duration,
            "reference_text": None if silent else "tham chieu", "reference_translation": None,
            "translation_target_lang": None, "terms": [], "expect_silence": silent, "mic_label": None}


def write_set(root, name, clips, kind="scripted_speech"):
    os.makedirs(os.path.join(root, name, "audio", "spk01"))
    for c in clips:
        with open(os.path.join(root, name, c["audio_file"]), "wb") as handle:
            handle.write(os.urandom(64) + c["clip_id"].encode())      # nội dung riêng từng đoạn
    with open(os.path.join(root, name, "dataset_manifest.json"), "w", encoding="utf-8") as handle:
        json.dump({"dataset_id": name, "kind": kind, "consent_ref": "register:x.csv", "clips": clips}, handle)


def small_cfg():
    cfg = copy.deepcopy(B.load_config())
    cfg["dataset"]["sets"] = ["ds-a", "ds-b"]
    return cfg


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.join(self.tmp.name, "datasets")
        # ds-b ghi bộ sau ds-a dù clip_id nhỏ hơn; trong ds-a thứ tự sắp theo clip_id, không theo thứ tự trong tệp
        write_set(self.root, "ds-a", [clip("vi-2"), clip("vi-1"), clip("vi-t", split="test"), clip("en-1", language="en")])
        write_set(self.root, "ds-b", [clip("vi-0", duration=2000), clip("vi-test", split="test")])
        write_set(self.root, "ds-silence", [clip("nhieu-b", split="none", silent=True), clip("nhieu-a", split="none", silent=True)],
                  kind="silence_noise")
        write_set(self.root, "ds-calibration", [clip("vi-cal")], kind="calibration")
        self.template = os.path.join(self.tmp.name, "order.json")
        with open(self.template, "w", encoding="utf-8") as handle:
            json.dump({"pack_archives": ["p1.zip", "p2.zip"]}, handle)
        self.out = os.path.join(self.tmp.name, "out")


class BlockTests(Fixture):
    def test_block_is_selection_vi_plus_silence_in_fixed_order(self):
        block = B.select_block(self.root, small_cfg())
        self.assertEqual([(b.dataset, b.clip["clip_id"]) for b in block],
                         [("ds-a", "vi-1"), ("ds-a", "vi-2"), ("ds-b", "vi-0"), ("ds-silence", "nhieu-a"), ("ds-silence", "nhieu-b")])

    def test_no_test_split_and_no_calibration(self):
        block = B.select_block(self.root, small_cfg())
        self.assertTrue(all(b.clip["split"] in ("selection", "none") for b in block))
        self.assertNotIn("ds-calibration", {b.dataset for b in block})
        self.assertNotIn("test", {b.clip["split"] for b in block})

    def test_default_config_sets_exclude_calibration(self):
        cfg = B.load_config()
        self.assertNotIn("ds-calibration", cfg["dataset"]["sets"])
        self.assertEqual(cfg["dataset"]["split"], "selection")

    def test_audio_path_with_dotdot_rejected(self):
        with self.assertRaises(B.BuildError):
            B._check_audio_file("audio/../x.wav")
        with self.assertRaises(B.BuildError):
            B._check_audio_file("C:/x.wav")


class RepeatTests(unittest.TestCase):
    # durations [1000, 2000], lead 1000, gap 2000: wall(1)=1000+3000+2000=6000; wall(2)=1000+6000+6000=13000; wall(3)=20000
    def test_wall_ms_by_hand(self):
        self.assertEqual(B.wall_ms([1000, 2000], 1, 1000, 2000), 6000)
        self.assertEqual(B.wall_ms([1000, 2000], 2, 1000, 2000), 13000)
        self.assertEqual(B.wall_ms([1000, 2000], 3, 1000, 2000), 20000)

    def test_smallest_n_reaching_target(self):
        f = lambda t: B.repeats_for([1000, 2000], t, 1000, 2000)  # noqa: E731
        self.assertEqual([f(1), f(6000), f(6001), f(13000), f(13001)], [1, 1, 2, 2, 3])

    def test_three_hours_wall_not_below_target(self):
        durations = [4000, 5000, 60000] * 7
        n = B.repeats_for(durations, 3 * 3600_000, 1000, 2000)
        self.assertGreaterEqual(B.wall_ms(durations, n, 1000, 2000), 3 * 3600_000)
        self.assertLess(B.wall_ms(durations, n - 1, 1000, 2000), 3 * 3600_000)


class BuildTests(Fixture):
    def run_build(self, **kw):
        args = dict(datasets_dir=self.root, out_dir=self.out, target_hours=13000 / 3600_000, clips_limit=None, label="t1",
                    dataset_id="soak-t", cfg=small_cfg(), template_order=self.template)
        args.update(kw)
        return B.build(**args)

    def test_ids_unique_pattern_and_relative_audio(self):
        import re
        result = self.run_build()
        with open(os.path.join(result["dataset_dir"], "dataset_manifest.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        ids = [c["clip_id"] for c in manifest["clips"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(re.match(r"^[a-z0-9._-]{1,64}$", i) for i in ids))
        self.assertEqual(ids[0], "r01-ds-a-vi-1")
        self.assertTrue(all(i.startswith(("r01-", "r02-", "r03-")) for i in ids))
        for c in manifest["clips"]:
            self.assertFalse(os.path.isabs(c["audio_file"]))
            self.assertNotIn("..", c["audio_file"].split("/"))
        self.assertEqual(manifest["kind"], "long_session")
        self.assertNotIn("test", {c["split"] for c in manifest["clips"]})

    def test_audio_copied_byte_for_byte(self):
        result = self.run_build()
        with open(os.path.join(result["dataset_dir"], "dataset_manifest.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        for c in manifest["clips"]:
            rest = c["clip_id"].split("-", 1)[1]                  # "ds-a-vi-1"
            dataset = next(d for d in ("ds-a", "ds-b", "ds-silence") if rest.startswith(d + "-"))
            original = rest[len(dataset) + 1:]
            with open(os.path.join(self.root, dataset, "audio", "spk01", original + ".wav"), "rb") as a, \
                    open(os.path.join(result["dataset_dir"], c["audio_file"]), "rb") as b:
                self.assertEqual(a.read(), b.read())

    def test_repeats_and_layout(self):
        result = self.run_build()
        # khối 5 đoạn: 1000+1000+2000+1000+1000 = 6000 ms âm thanh; wall(n)=1000+6000n+2000(5n-1)
        self.assertEqual(result["repeats"], B.repeats_for([1000, 1000, 2000, 1000, 1000], 13000, 1000, 2000))
        with open(result["layout"], encoding="utf-8") as handle:
            layout = json.load(handle)
        self.assertEqual(len(layout["iterations"]), result["repeats"])
        self.assertEqual(layout["iterations"][0]["clips"][0], {"clip_id": "r01-ds-a-vi-1", "duration_ms": 1000})
        self.assertEqual(layout["gap_ms"], 2000)

    def test_order_matches_template_and_assess_machine(self):
        result = self.run_build()
        with open(result["order"], encoding="utf-8") as handle:
            order = json.load(handle)
        self.assertEqual(order["pack_archives"], ["p1.zip", "p2.zip"])
        self.assertEqual(order["cpu_core_limit"], 4)
        self.assertEqual(order["direction"], {"source_lang": "vi", "target_lang": "en"})
        self.assertEqual(order["tuning"], {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True,
                                           "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500})
        self.assertEqual(order["repeat_count"], 1)
        self.assertEqual(order["label"], "t1")
        self.assertEqual(len(order["clip_ids"]), len(set(order["clip_ids"])))
        self.assertTrue(order["out_dir"].startswith(self.out.replace("\\", "/")))

    def test_clips_limit_takes_first_clips_and_two_repeats(self):
        result = self.run_build(clips_limit=2)
        self.assertEqual((result["repeats"], result["clips_per_block"], result["clips_total"]), (2, 2, 4))
        with open(result["layout"], encoding="utf-8") as handle:
            layout = json.load(handle)
        self.assertEqual([c["clip_id"] for c in layout["iterations"][1]["clips"]], ["r02-ds-a-vi-1", "r02-ds-a-vi-2"])

    def test_too_long_id_rejected(self):
        with self.assertRaises(B.BuildError):
            B.new_clip_id(1, "ds-a", "x" * 70, B.load_config())

    def test_derive_tuning_from_assess_machine(self):
        import tomllib
        with open(os.path.join(B.REPO, "engine", "workflows", "assess_machine", "configs.toml"), "rb") as handle:
            assess = tomllib.load(handle)
        self.assertEqual(B.derive_tuning(assess, "minimum", 4)["mt_threads"], 2)
        self.assertEqual(B.derive_tuning(assess, "minimum", 2)["mt_threads"], 1)    # luồng logic − 1
        self.assertEqual(B.derive_tuning(assess, "minimum", 4)["asr_threads"], 1)


if __name__ == "__main__":
    unittest.main()
