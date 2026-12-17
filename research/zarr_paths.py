"""Trace one ZYX window in a local binary Zarr array and save a standalone label crop."""

import argparse
import json
from pathlib import Path

import numpy as np
import zarr
from inspect_paths import markup, sheet, window
from loomline import rasterize, review, trace
from loomline.io import write_fibers, write_report

AXES = ("z", "y", "x")


def source(path):
    if not path.is_dir():
        raise ValueError("supply a trusted local array directory, including the desired level")
    arr = zarr.open_array(store=zarr.storage.LocalStore(path, read_only=True), mode="r")
    if arr.ndim != 3:
        raise ValueError("expected one 3D array without channel or time axes")
    for axes in (
        getattr(arr.metadata, "dimension_names", None),
        arr.attrs.get("_ARRAY_DIMENSIONS"),
    ):
        if axes is not None and tuple(axes) != AXES:
            raise ValueError("array dimensions must be z, y, x in that order")
    return arr


def bounds(start, shape, full):
    ends = tuple(a + b for a, b in zip(start, shape, strict=True))
    if min(start) < 0 or min(shape) < 1 or any(a > b for a, b in zip(ends, full, strict=True)):
        raise ValueError("requested box falls outside the array or has zero size")
    return tuple(slice(a, b) for a, b in zip(start, ends, strict=True))


def run(
    mask_path, out, start, shape, volume, *, ct=None, base=(0, 0, 0), workers=1, inspect=False
):
    if out.exists() or any(
        out.resolve().is_relative_to(p.resolve()) for p in (mask_path, ct) if p is not None
    ):
        raise ValueError("choose a new output directory outside the input arrays")
    if not volume.strip() or workers < 1:
        raise ValueError("specify a volume ID and a positive worker count")
    mask_array = source(mask_path)
    selection = bounds(start, shape, mask_array.shape)
    if np.dtype(mask_array.dtype).kind not in "biu":
        raise ValueError("expected a binary integer or boolean mask")
    mask = np.asarray(mask_array[selection])
    if mask.min() < 0 or mask.max() > 1:
        raise ValueError("only 0 and 1 are permitted in the selected mask")
    mask = mask.astype(bool, copy=False)
    raw = None
    if ct is not None:
        scan = source(ct)
        if scan.shape != mask_array.shape or np.dtype(scan.dtype).kind not in "iuf":
            raise ValueError("CT must be numeric on the same grid as the mask")
        raw = np.asarray(scan[selection])
        window(raw)
    origin = tuple(x + y for x, y in zip(base, start, strict=True))
    paths = trace(mask)
    rows = review(mask, paths)
    labels = rasterize(mask, paths, workers=workers)
    if not np.array_equal(labels > 0, mask):
        raise RuntimeError("foreground changed")
    count = sum(r.shortlist for r in rows)
    html = None
    if count and (inspect or raw is not None):
        html = markup(sheet(mask, origin, volume, raw, proposals=(paths, rows)))
    out.mkdir(parents=True, exist_ok=False)
    zarr.create_array(
        store=out / "labels.zarr",
        data=labels,
        zarr_format=3,
        dimension_names=AXES,
        attributes={"origin_zyx": list(origin), "units": "voxel"},
        chunks=tuple(min(64, n) for n in labels.shape),
        overwrite=False,
    )
    write_report(rows, out / "review.csv")
    write_fibers(out / "proposals", paths, rows, origin, volume)
    if html is not None:
        with (out / "inspect.html").open("x", encoding="utf-8", newline="\n") as f:
            f.write(html)
    result = {
        "shape_zyx": list(mask.shape),
        "origin_zyx": list(origin),
        "paths": len(rows),
        "shortlist": count,
        "sheet": html is not None,
    }
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mask", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--start-zyx",
        type=int,
        nargs=3,
        required=True,
        help="zero-based selection in the input arrays",
    )
    p.add_argument("--shape-zyx", type=int, nargs=3, required=True)
    p.add_argument(
        "--array-origin-zyx",
        type=int,
        nargs=3,
        default=[0, 0, 0],
        help="volume coordinates of the first voxel of each array",
    )
    p.add_argument("--volume-id", required=True)
    p.add_argument("--ct", type=Path, help="a local CT array, also requests the inspection sheet")
    p.add_argument("--sheet", action="store_true", help="include a local sheet even without CT")
    p.add_argument("--workers", type=int, default=1)
    a = p.parse_args()
    result = run(
        a.mask,
        a.out,
        a.start_zyx,
        a.shape_zyx,
        a.volume_id,
        ct=a.ct,
        base=a.array_origin_zyx,
        workers=a.workers,
        inspect=a.sheet,
    )
    print(json.dumps(result))
    if not result["shortlist"]:
        print("No proposals passed the filter, so there is no sheet.")


if __name__ == "__main__":
    main()
