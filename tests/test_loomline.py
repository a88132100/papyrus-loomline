import json
import tempfile
import unittest
import uuid
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np
from loomline import Settings, load_mask, rasterize, review, trace, vc3d_fiber
from loomline.__main__ import main
from loomline.review import _longest_absence, resample
from loomline.trace import _assemble, _chains, _joins
from scipy import ndimage as ndi


def cross(offset=4):
    z, y, x = np.ogrid[0:40, 0:150, 0:150]
    return ((z - 16) ** 2 + (y - 74) ** 2 <= 9) | ((z - 16 - offset) ** 2 + (x - 74) ** 2 <= 9)


def straight():
    z, y, x = np.ogrid[:24, :32, :152]
    return ((z - 11) ** 2 + (y - 19) ** 2 <= 9) & (x >= 7) & (x < 145)


def piece(start, delta, length=16):
    return np.asarray(start, dtype=float) + np.arange(length)[:, None] * delta


class GeometryTest(unittest.TestCase):
    def test_contact_never_changes_original_support(self):
        for offset in (0, 3, 4, 6):
            with self.subTest(offset=offset):
                m = cross(offset)
                self.assertEqual(ndi.label(m, np.ones((3,) * 3))[1], 1)
                paths = trace(m)
                labels = rasterize(m, paths)
                np.testing.assert_array_equal(m, labels != 0)
                self.assertEqual(labels[16, 74, 9], labels[16, 74, 140])
                self.assertEqual(labels[16 + offset, 9, 74], labels[16 + offset, 140, 74])
                self.assertNotEqual(labels[16, 74, 9], labels[16 + offset, 9, 74])

    def test_exact_matches_restricted_envelope_across_slabs(self):
        m = cross()
        paths = trace(m)
        wide = rasterize(m, paths, mode="envelope", slab=5, workers=2)
        original = rasterize(m, paths, slab=12)
        np.testing.assert_array_equal(original, wide * m)
        np.testing.assert_array_equal(wide, rasterize(m, paths, mode="envelope", slab=47))
        cc = rasterize(m, paths, mode="components", slab=7)
        np.testing.assert_array_equal(cc > 0, wide > 0)
        allowed = ndi.binary_dilation(m, iterations=3)
        self.assertFalse(np.any((wide > 0) & ~allowed))

    def test_invalid_input(self):
        for x in (np.zeros((4, 5), bool), np.zeros((0, 3, 2), bool), straight() * 5):
            with self.assertRaises(ValueError):
                trace(x)
        for args in (
            {"step": 0},
            {"blur": -1},
            {"min_chain": 3},
            {"extension": float("inf")},
        ):
            with self.assertRaises(ValueError):
                Settings(**args)
        with self.assertRaises(ValueError):
            rasterize(straight(), [], mode="new")

    def test_empty_and_residual_only(self):
        mask = np.zeros((7, 9, 11), bool)
        self.assertFalse(trace(mask))
        self.assertFalse(review(mask, []))
        self.assertFalse(np.any(rasterize(mask, [])))
        mask[1, 4, 4] = mask[5, 7, 8] = True
        self.assertFalse(trace(mask))
        self.assertEqual(set(np.unique(rasterize(mask, []))), {0, 1, 2})

    def test_segment_extraction_and_crossing_competition(self):
        a = piece([1, 1, 1], [0, 0, 1])
        b = piece([1, 1, 23], [0, 0, 1])
        c = piece([1, 4, 19], [0, 1, 0])
        chains = _chains(np.vstack([a, b, c]), minimum=5)
        self.assertEqual(len(chains), 3)
        joins = _joins(chains, Settings())
        self.assertEqual(joins, {1: 2, 2: 1})
        assembled = list(_assemble(chains, joins))
        self.assertEqual(sorted(map(len, assembled)), [1, 2])
        self.assertEqual(sum(map(len, assembled)), 3)

    def test_reverse_and_far_ends(self):
        a = piece([1, 1, 1], [0, 0, 1])
        b = piece([1, 1, 23], [0, 0, 1])[::-1]
        c = piece([1, 1, 95], [0, 0, 1])
        joins = _joins([a, b, c], Settings())
        self.assertEqual(joins, {1: 3, 3: 1})
        x = np.vstack(next(iter(_assemble([a, b, c], joins))))
        self.assertTrue((np.diff(x[:, 2]) > 0).all())

    def test_shortlist_and_coordinate_order(self):
        m = straight()
        [line] = trace(m)
        [row] = review(m, [line])
        self.assertTrue(row.shortlist)
        self.assertGreater(row.length, 124)
        self.assertLess(np.max(np.abs(line.points[:, :2] - [11, 19])), 1.5)
        self.assertGreater(len(line.guide), len(line.points))
        obj = vc3d_fiber(line, (100, 200, 300), "test", row.label)
        self.assertEqual(str(uuid.UUID(obj["uuid"])), obj["uuid"])
        self.assertEqual(obj, vc3d_fiber(line, (100, 200, 300), "test", row.label))
        self.assertNotEqual(
            obj["uuid"], vc3d_fiber(line, (100, 200, 300), "other", row.label)["uuid"]
        )
        xyz = np.asarray(obj["line_points"])
        np.testing.assert_allclose(xyz[[0, -1]], line.points[[0, -1], ::-1] + [300, 200, 100])
        for i in (0, -1):
            self.assertEqual(obj["line_points"][i], obj["control_points"][i]["position"])
            self.assertNotIn("segment_to_next", obj["control_points"][i])
        self.assertEqual(obj["version"], 4)

    def test_gaps_and_sampling(self):
        pts = piece([0, 1, 2], [0, 0, 1], 11)
        self.assertAlmostEqual(_longest_absence(pts, np.zeros(11, bool)), 10)
        self.assertEqual(_longest_absence(pts, np.ones(11, bool)), 0)
        self.assertAlmostEqual(
            _longest_absence(pts, np.array([1, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0], bool)), 3
        )
        self.assertEqual(len(resample(pts, 2.1)), 6)
        with self.assertRaises(ValueError):
            resample(pts[:1])

    def test_same_input_same_tracks(self):
        m = cross()
        orig = m.copy()
        a, b = trace(m), trace(m)
        np.testing.assert_array_equal(m, orig)
        self.assertGreaterEqual(len(a), 2)
        for x, y in zip(a, b, strict=True):
            np.testing.assert_array_equal(x.points, y.points)
            self.assertTrue(np.all((x.points >= 0) & (x.points < np.array(m.shape))))


class FileTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def test_binary_round_trip(self):
        m = np.zeros((9, 11, 13), bool)
        m[2, 3, 4] = m[-1, -1, -1] = True
        f = self.base / "mask.npz"
        np.savez(f, packed=np.packbits(m), shape=m.shape)
        np.testing.assert_array_equal(load_mask(f), m)
        f = self.base / "mask.npy"
        np.save(f, m.astype(np.uint8))
        np.testing.assert_array_equal(load_mask(f), m)

    def test_bad_masks(self):
        f = self.base / "a.npz"
        np.savez(f, shape=[1, 1, 9], packed=np.array([1], np.uint8))
        with self.assertRaises(ValueError):
            load_mask(f)
        f = self.base / "a.npy"
        for arr in (np.ones([2, 2, 2]) * 1.1, np.zeros([2, 2, 2], object), np.array([[[2]]])):
            np.save(f, arr)
            with self.assertRaises(ValueError):
                load_mask(f)

    def test_cli(self):
        f, out = self.base / "a.npy", self.base / "out"
        np.save(f, straight())
        with redirect_stdout(StringIO()) as buf:
            main(
                [
                    str(f),
                    str(out),
                    "--mode",
                    "both",
                    "--origin-zyx",
                    "10",
                    "20",
                    "30",
                    "--volume-id",
                    "s0",
                ]
            )
        self.assertEqual(json.loads(buf.getvalue())["shortlist"], 1)
        np.testing.assert_array_equal(np.load(out / "labels.npy") > 0, straight())
        self.assertTrue((out / "envelope.npy").is_file())
        [proposal] = (out / "proposals").glob("*.json")
        self.assertEqual(json.loads(proposal.read_text())["type"], "vc3d_fiber")
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main([str(f), str(out)])
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main([str(f), str(out) + "-new", "--volume-id", "s0"])


if __name__ == "__main__":
    unittest.main()
