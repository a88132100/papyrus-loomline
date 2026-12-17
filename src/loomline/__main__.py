"""Trace a binary volume and write proposals in a new directory."""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from . import load_mask, rasterize, review, trace
from .io import write_fibers, write_report


def main(argv=None):
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("mask", type=Path, help="binary ZYX .npy or a packed mask.npz")
    cmd.add_argument("output", type=Path, help="new output directory")
    cmd.add_argument(
        "--mode",
        choices=["exact", "both"],
        default="exact",
        help="both includes a wider experimental envelope",
    )
    cmd.add_argument(
        "--workers", type=int, default=1, help="positive number of nearest-neighbor workers"
    )
    cmd.add_argument(
        "--origin-zyx", type=int, nargs=3, help="voxel origin for exporting proposed VC3D fibers"
    )
    cmd.add_argument("--volume-id", help="volume identifier for stable proposal UUIDs")
    args = cmd.parse_args(argv)
    if (args.origin_zyx is None) != (args.volume_id is None):
        cmd.error("supply --origin-zyx and --volume-id together for VC3D output")
    if args.volume_id is not None and not args.volume_id.strip():
        cmd.error("empty volume identifier")
    if args.workers < 1:
        cmd.error("worker count must be positive")
    if args.output.exists():
        cmd.error("use a new directory to preserve existing results")
    start = time.perf_counter()
    mask = load_mask(args.mask)
    strands = trace(mask)
    rows = review(mask, strands)
    mode = "exact" if args.mode == "exact" else "envelope"
    labels = rasterize(mask, strands, mode=mode, workers=args.workers)
    args.output.mkdir(parents=True, exist_ok=False)
    write_report(rows, args.output / "review.csv")
    if args.origin_zyx is not None:
        write_fibers(args.output / "proposals", strands, rows, args.origin_zyx, args.volume_id)
    if args.mode == "both":
        np.save(args.output / "envelope.npy", labels, allow_pickle=False)
        labels[~mask] = 0
    np.save(args.output / "labels.npy", labels, allow_pickle=False)
    print(
        json.dumps(
            {
                "shape_zyx": list(mask.shape),
                "paths": len(rows),
                "shortlist": sum(r.shortlist for r in rows),
                "vc3d_requested": args.origin_zyx is not None,
                "seconds": round(time.perf_counter() - start, 3),
            }
        )
    )


if __name__ == "__main__":
    main()
