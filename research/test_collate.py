"""Regression tests for the report builder. No downloads or human annotations needed."""

import hashlib
import tempfile
import unittest
from pathlib import Path

import numpy as np
from collate import METHODS, NAMES, PEN, RAW, collate, compare, put, ratio, validate


def scores(raw, penalized, count=4):
    return {
        "scoring_version": 3,
        "tolerance": 2,
        RAW: raw,
        PEN: penalized,
        RAW + "_covered": raw * 2,
        PEN + "_covered": penalized * 2,
        "coverage": 0.5,
        "precision": 0.75,
        "splits": 1,
        "merges": 1,
        "pred_length": count,
        "n_gt_fibers": 2,
        "n_pred_instances": 2,
        "merged_instances": 1,
        "gt_length": 80.0,
    }


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        name = "fibers_s1_00000_00000_00000_256"
        folder = self.base / name
        folder.mkdir()
        mask = folder / "mask.npz"
        bits = np.zeros(256**3 // 8, np.uint8)
        bits[0] = 15
        np.savez_compressed(mask, packed=bits, shape=[256] * 3)
        floor = {"floor_connected_components": scores(16, 1)}
        header = {
            "size_class": 256,
            "split": "primary",
            "tolerance": 2,
        }
        put(
            folder / "meta.json",
            {
                **header,
                "family": "fiber_connectivity",
                "target_id": name,
                "shape": [256] * 3,
                "floors_scoring_version": 3,
                "floors": {
                    **floor,
                    **{k: scores(8, 3) for k in METHODS if k not in NAMES and k != "cc"},
                },
                "ground_truth": {"nml": "synthetic", "n_fibers_scored": 2},
            },
        )
        self.file = self.base / (name + ".json")
        self.cards = {
            tag: {
                **header,
                "target": name,
                "prediction": filename,
                "scoring_version": 3,
                "ground_truth_nml": "synthetic",
                "floors_source": "published",
                "floors": floor,
                "metrics": scores(10, 5, 4 if tag == "exact" else 7),
            }
            for tag, filename in NAMES.items()
        }
        self.bundle = {
            "cards": self.cards,
            "packed_sha256": hashlib.sha256(mask.read_bytes()).hexdigest(),
            "proposals": {
                "all": {"paths": 2, "same80": 1, "multi8": 1, "below20": 1},
                "shortlist": {"paths": 0, "same80": 0, "multi8": 0, "below20": 0},
            },
        }

    def read(self):
        put(self.file, self.bundle)
        return validate(self.file, self.base)

    def test_paired_and_empty_queue(self):
        result = compare([self.read()])
        self.assertEqual((result["raw"], result["pen"]), (-6, 4))
        self.assertEqual((result["win_raw"], result["win_pen"], result["both"]), (0, 1, 0))
        self.assertEqual(ratio(0, 0), "0/0")

    def test_no_partial_tables(self):
        self.read()
        out = self.base / "unpublished"
        with self.assertRaisesRegex(ValueError, "all and only"):
            collate(self.base, self.base, out)
        self.assertFalse(out.exists())

    def test_packed_mask_mismatch(self):
        self.bundle["packed_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "mask hash"):
            self.read()

    def test_inconsistent_control(self):
        self.cards["envelope_cc"]["metrics"]["precision"] = 0.4
        with self.assertRaisesRegex(ValueError, "support envelope"):
            self.read()

    def test_covered_score_used_as_headline(self):
        self.cards["exact"]["metrics"][RAW] = 20
        with self.assertRaisesRegex(ValueError, "inconsistent covered"):
            self.read()

    def test_invalid_subset(self):
        self.bundle["proposals"]["shortlist"]["paths"] = 3
        with self.assertRaisesRegex(ValueError, "queue subset"):
            self.read()


if __name__ == "__main__":
    unittest.main()
