"""End-to-end local Zarr checks with asymmetric axes, displaced crops and real CLI exports."""

import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np

if importlib.util.find_spec("zarr"):
    import zarr
    from zarr_paths import run, source


@unittest.skipUnless(importlib.util.find_spec("zarr"), "install the optional Zarr dependency")
class ZarrTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.m = self.root / "mask.zarr" / "0"
        self.c = self.root / "scan.zarr" / "0"
        self.out = self.root / "result"
        self.shape = (28, 32, 122)
        self.start = (3, 4, 5)
        z, y, x = np.ogrid[:36, :45, :157]
        self.mask = ((z - 16) ** 2 + (y - 23) ** 2 <= 4**2) & (x >= 0)
        scan = (3 * z + 2 * y + x).astype(np.uint16)
        zarr.create_array(
            store=self.m,
            data=self.mask,
            zarr_format=2,
            chunks=(18, 15, 30),
            attributes={"_ARRAY_DIMENSIONS": ["z", "y", "x"]},
        )
        zarr.create_array(
            store=self.c,
            data=scan,
            zarr_format=3,
            chunks=(16, 11, 33),
            dimension_names=("z", "y", "x"),
        )

    def test_read_cross_chunk_write_and_roundtrip(self):
        result = run(
            self.m, self.out, self.start, self.shape, "one", ct=self.c, base=(100, 200, 300)
        )
        self.assertEqual(result["shortlist"], 1)
        labels = source(self.out / "labels.zarr")
        self.assertTrue(labels.read_only)
        self.assertEqual(labels.attrs["origin_zyx"], [103, 204, 305])
        self.assertEqual(labels.shape, self.shape)
        np.testing.assert_array_equal(labels[:] > 0, self.mask[3:31, 4:36, 5:127])
        ob = json.loads((self.out / "proposals" / "fiber-1.json").read_text("utf-8"))
        doc = (self.out / "inspect.html").read_text("utf-8")
        data = json.loads(re.search(r'id="source">(.+?)</script>', doc)[1])
        self.assertEqual(ob["uuid"], data["items"][0]["uuid"])
        xyz = np.asarray(ob["line_points"])
        np.testing.assert_allclose(xyz, data["items"][0]["xyz"], atol=0.000501, rtol=0)
        np.testing.assert_allclose(xyz[:, 2], 116, atol=0.7)
        np.testing.assert_allclose(xyz[:, 1], 223, atol=0.7)
        self.assertGreaterEqual(xyz[:, 0].min(), 305)
        self.assertLessEqual(xyz[:, 0].max(), 426)
        self.assertTrue(data["items"][0]["scan"])
        with self.assertRaisesRegex(ValueError, "directory"):
            run(self.m, self.out, self.start, self.shape, "one")

    def test_empty(self):
        info = run(self.m, self.out, (0, 0, 0), (10, 10, 15), "two", inspect=True)
        self.assertEqual(info["shortlist"], 0)
        self.assertFalse(info["sheet"])
        self.assertFalse(source(self.out / "labels.zarr")[:].any())

    def test_bad_inputs(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            run(self.m, self.out, (3, 4, 38), self.shape, "one")
        with self.assertRaisesRegex(ValueError, "0 and 1"):
            run(self.c, self.out, self.start, self.shape, "one")
        with self.assertRaisesRegex(ValueError, "output"):
            run(self.m, self.c / "bad", self.start, self.shape, "one", ct=self.c)
        wrong = self.root / "wrong.zarr"
        zarr.create_array(store=wrong, data=self.mask, dimension_names=("x", "y", "z"))
        with self.assertRaisesRegex(ValueError, "dimensions"):
            run(wrong, self.out, self.start, self.shape, "one")
        other = self.root / "other.zarr"
        zarr.create_array(store=other, data=np.ones((5, 5, 5), np.uint8))
        with self.assertRaisesRegex(ValueError, "same grid"):
            run(self.m, self.out, self.start, self.shape, "one", ct=other)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
