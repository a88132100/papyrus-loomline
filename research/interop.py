"""Verify v4 files with the VC3D Python reader on the import path."""

import argparse
import json
from pathlib import Path

import numpy as np
from vc3d_fiber_format import parse_vc3d_fiber_format


def verify(path):
    obj = json.loads(path.read_text(encoding="utf-8"))
    fiber = parse_vc3d_fiber_format(obj, path=path)
    assert fiber.version == 4
    line = np.asarray(fiber.line_points_xyz)
    assert len(line) >= 2
    assert np.isfinite(line).all()
    assert np.array_equal(line[[0, -1]], fiber.control_points_xyz)
    assert tuple(fiber.line_points_xyz).index(fiber.control_points_xyz[-1]) == len(line) - 1
    assert all(s is None for s in fiber.control_point_segments)
    return obj["uuid"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", type=Path, nargs="+")
    args = ap.parse_args()
    paths = [f for folder in args.paths for f in sorted(folder.glob("fiber-*.json"))]
    uuids = {verify(p) for p in paths}
    if len(uuids) != len(paths):
        raise ValueError("duplicate UUID among supplied proposals")
    print(f"{len(paths)} proposed lines decoded, {len(uuids)} distinct UUIDs")
