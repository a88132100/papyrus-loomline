"""Check handoff from a local review to locations a reviewer can revisit."""

import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from inspect_paths import markup
from locate import OPEN, export, marked_points


class MarkTest(unittest.TestCase):
    def setUp(self):
        self.uid = "a1cedaaa-7777-54d2-aa14-f4fe7084dfaf"
        self.doc = markup(
            {
                "demo": False,
                "window": [40, 120],
                "items": [{"label": 13, "uuid": self.uid, "xyz": [[1, 2, 3], [4.34, 5.6, 7]]}],
            }
        )
        payload = self.doc.split(OPEN)[1].partition("</script>")[0]
        self.entry = {"uuid": self.uid, "index": 1, "mark": "uncertain"}
        self.log = {
            "format": "loomline-review-1",
            "sheet": hashlib.sha256(payload.encode("ascii")).hexdigest(),
            "entries": [self.entry],
        }

    def test_csv_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = [Path(tmp) / name for name in ("view.html", "marks.json", "xyz.csv")]
            a.write_text(self.doc, encoding="utf-8")
            b.write_text(json.dumps(self.log), encoding="utf-8")
            self.assertEqual(export(a, b, c), 1)
            with c.open(newline="", encoding="utf-8") as f:
                (row,) = csv.DictReader(f)
            self.assertEqual(row["source"], "ct")
            self.assertEqual(row["uuid"], self.uid)
            self.assertEqual(row["index0"], "1")
            self.assertEqual((row["x"], row["y"], row["z"]), ("4.34", "5.6", "7"))
            with self.assertRaises(FileExistsError):
                export(a, b, c)

    def test_same_paths_different_sheet(self):
        with self.assertRaisesRegex(ValueError, "do not match"):
            marked_points(self.doc.replace("4.34", "4.35"), self.log)

    def test_invalid_marks(self):
        for change in [{"index": -1}, {"index": 2}, {"index": True}, {"mark": "=bad"}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                marked_points(self.doc, {**self.log, "entries": [{**self.entry, **change}]})
        with self.assertRaisesRegex(ValueError, "repeated"):
            marked_points(self.doc, {**self.log, "entries": [self.entry] * 2})
        self.assertEqual(marked_points(self.doc, {**self.log, "entries": []}), [])


if __name__ == "__main__":
    unittest.main()
