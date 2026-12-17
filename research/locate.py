"""Turn a saved review log into a CSV of marked locations. This never changes any fibers."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from uuid import UUID

FIELDS = ("source", "path", "uuid", "mark", "index0", "x", "y", "z")
MARKS = ("follow", "uncertain", "aside")
OPEN = '<script type="application/json" id="source">'


def marked_points(document, log):
    """Read the data block without executing the HTML. Return voxel positions in XYZ."""
    if document.count(OPEN) != 1:
        raise ValueError("expected a Loomline inspection sheet")
    payload, closing, _ = document.split(OPEN)[1].partition("</script>")
    if not closing or log.get("format") != "loomline-review-1":
        raise ValueError("unknown document or review format")
    if hashlib.sha256(payload.encode("ascii")).hexdigest() != log.get("sheet"):
        raise ValueError("the log and sheet do not match")
    data = json.loads(payload)
    if data["demo"]:
        kind = "synthetic"
    else:
        kind = "ct" if data["window"] else "mask"
    items = {row["uuid"]: row for row in data["items"]}
    if len(items) != len(data["items"]):
        raise ValueError("ambiguous path identity")
    rows, seen = [], set()
    if not isinstance(log["entries"], list):
        raise TypeError("expected a list of marks")
    for entry in log["entries"]:
        uid = entry["uuid"]
        if str(UUID(uid)) != uid or uid not in items or uid in seen:
            raise ValueError("unknown or repeated path")
        seen.add(uid)
        i, mark = entry["index"], entry["mark"]
        row = items[uid]
        label, points = row["label"], row["xyz"]
        if type(label) is not int or label <= 0:
            raise ValueError("invalid path number")
        if type(i) is not int or not 0 <= i < len(points) or mark not in MARKS:
            raise ValueError("invalid sample or mark")
        xyz = points[i]
        if (
            not isinstance(xyz, list)
            or len(xyz) != 3
            or not all(type(x) in (float, int) and math.isfinite(x) for x in xyz)
        ):
            raise ValueError("invalid coordinates")
        rows.append((kind, label, uid, mark, i, *xyz))
    return rows


def export(sheet, log, target):
    if target.suffix.lower() != ".csv" or log.stat().st_size > 4_000_000:
        raise ValueError("require a new .csv file and a review log up to 4 MB")
    rows = marked_points(sheet.read_text("utf-8"), json.loads(log.read_text("utf-8")))
    with target.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sheet", "log", "target"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    try:
        n = export(args.sheet, args.log, args.target)
    except (ValueError, KeyError, AttributeError, TypeError, OverflowError, OSError) as err:
        parser.error(str(err))
    print(f"Wrote {n} review locations. Keep the file local.")
