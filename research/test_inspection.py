"""Geometry and input checks for the local reader. Run from this directory."""

import base64
import json
import re
import unittest
from uuid import UUID

import numpy as np
from inspect_paths import (
    RADIUS,
    SIDE,
    local_axes,
    markup,
    phantom,
    planes,
    sheet,
    stack,
    window,
)


def decode(text):
    return np.frombuffer(base64.b64decode(text, validate=True), np.uint8).reshape(-1, SIDE, SIDE)


class InspectorTest(unittest.TestCase):
    def test_curved_frame_has_no_flips(self):
        x = np.linspace(0, 36, 61)
        line = np.stack((np.sin(x / 6) * 8, np.cos(x / 8) * 6, x), axis=1)
        u, v = local_axes(line)
        grid = planes(line)
        np.testing.assert_allclose(grid[:, RADIUS, RADIUS], line)
        for a in (u, v):
            np.testing.assert_allclose(np.linalg.norm(a, axis=1), 1)
            np.testing.assert_allclose((a * np.gradient(line, axis=0)).sum(1), 0, atol=1e-12)
            self.assertTrue(np.all((a[1:] * a[:-1]).sum(1) > 0.98))
        np.testing.assert_allclose((u * v).sum(1), 0, atol=1e-12)
        np.testing.assert_allclose(grid[:, RADIUS, -1] - line, RADIUS * u, atol=1e-12)
        np.testing.assert_allclose(grid[:, -1, RADIUS] - line, RADIUS * v, atol=1e-12)

    def test_oblique_sampling(self):
        z, y, x = np.indices((45, 45, 45))
        scan = (3 * z + 2 * y + x).astype(np.float32)
        line = np.array([[18, 20.2, 19.5], [19, 20.3, 20.5], [20, 20.4, 21.5]])
        grid = planes(line)
        out = decode(stack(scan, grid, (0, 264)))
        expected = 1 + np.rint(254 * (line @ np.array([3, 2, 1])) / 264)
        np.testing.assert_array_equal(out[:, RADIUS, RADIUS], expected)

    def test_background_and_unknown_are_distinct(self):
        data = np.zeros((33, 33, 33), dtype=bool)
        data[0, 0, 1] = True
        line = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        raw = decode(stack(data, planes(line)))
        self.assertEqual(set(np.unique(raw)), {0, 1, 255})
        self.assertEqual(raw[:, RADIUS, RADIUS].tolist(), [1, 255])
        self.assertEqual(raw[0, 0, 0], 0)

    def test_invalid_inputs(self):
        m = np.zeros((12, 12, 12), dtype=bool)
        with self.assertRaisesRegex(ValueError, "grid"):
            sheet(m, (0, 0, 0), "synthetic", np.zeros((12, 12, 13)))
        with self.assertRaisesRegex(ValueError, "no path"):
            sheet(m, (0, 0, 0), "synthetic")
        for a in (m, np.zeros_like(m, float), np.full(m.shape, np.nan)):
            with self.assertRaises(ValueError):
                window(a)
        with self.assertRaises(ValueError):
            markup({"label": "</script>"})

    def test_demo(self):
        mask, raw = phantom()
        payload = sheet(mask, (0, 0, 0), "test-volume", raw, True)
        i, j = payload["focus"]
        row = payload["items"][i]
        self.assertGreaterEqual(len(payload["items"]), 2)
        self.assertEqual(UUID(row["uuid"]).version, 5)
        self.assertEqual(decode(row["mask"])[j, RADIUS, RADIUS], 255)
        self.assertLess(decode(row["scan"])[j, RADIUS, RADIUS], 96)
        document = markup(payload)
        self.assertNotIn("test-volume", document)
        self.assertNotIn("@@SHEET@@", document)
        m = re.search(r'id="source">(.+?)</script>', document)
        self.assertIsNotNone(m)
        self.assertEqual(json.loads(m[1])["items"][i]["uuid"], row["uuid"])


if __name__ == "__main__":
    unittest.main()
