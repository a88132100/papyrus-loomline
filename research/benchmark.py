"""Reproduce the frozen experiment. Point --data at the ScrollGT data directory."""

import argparse
import hashlib
import json
import shutil
import tempfile
import time
from pathlib import Path

import numpy as np
from loomline import load_mask, rasterize, review, trace
from loomline.review import resample
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scrollgt.fibers.eval_trace import _resample_fiber
from scrollgt.fibers.target import load_fiber_target, score_fiber_prediction


def numeric_copy(src, clean):
    """Keep score inputs intact and avoid unpickling the unused name column."""
    clean.mkdir()
    for file in ("mask.npz", "meta.json"):
        shutil.copyfile(src / file, clean / file)
    with np.load(src / "skeleton.npz", allow_pickle=False) as f:
        data = {k: f[k] for k in f.files if k != "fiber_names"}
    data["fiber_names"] = data["fiber_ids"].astype(str)
    np.savez(clean / "skeleton.npz", **data)


def trace_quality(ground, shape, strands, reviews):
    """Auxiliary, unweighted proposal checks. Official ERLs are scored separately."""
    points, owners = [], []
    for i, f in enumerate(ground.fibers):
        for p, _ in _resample_fiber(f.coords, f.edges, step=0.5):
            if p is not None and np.all(p >= 0) and np.all(p <= shape - 1):
                points.append(p)
                owners.append(i)
    refs = cKDTree(points)
    ids = np.asarray(owners)
    stats = []
    for strand, row in zip(strands, reviews, strict=True):
        line = resample(strand.points, pitch=1)
        dist, nearest = refs.query(line, workers=1)
        # One review unit is one predicted path, including short or unmatched paths.
        counts = np.bincount(ids[nearest[dist <= 4]])
        best = float(counts.max()) / len(line) if len(counts) else 0.0
        stats.append((row.shortlist, best >= 0.80, np.sum(counts >= 8) >= 2, best < 0.2))
    table = np.asarray(stats, dtype=bool).reshape(-1, 4)

    def metrics(a):
        return {
            "paths": len(a),
            "same80": int(a[:, 1].sum()),
            "multi8": int(a[:, 2].sum()),
            "below20": int(a[:, 3].sum()),
        }

    return {"all": metrics(table), "shortlist": metrics(table[table[:, 0]])}


def save(path, data):
    path.write_text(
        json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
    )


def run_one(src, result_dir, scratch, workers):
    name = src.name
    mask = load_mask(src / "mask.npz")
    start = time.perf_counter()
    strands = trace(mask)
    reviews = review(mask, strands)
    labels = rasterize(mask, strands, mode="envelope", workers=workers)
    seconds = time.perf_counter() - start
    print(f"{name} made {len(strands)} lines in {seconds:.2f}s", flush=True)
    if np.any(mask & (labels == 0)):
        raise AssertionError("missing observed foreground")
    # Both modes use the same guides and IDs. Only envelope can add foreground.
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        tmp = Path(temp)
        wide = tmp / "envelope.npy"
        np.save(wide, labels, allow_pickle=False)
        binary = labels > 0
        labels[~mask] = 0
        if not np.array_equal(labels > 0, mask):
            raise AssertionError("changed input support")
        exact = tmp / "labels.npy"
        np.save(exact, labels, allow_pickle=False)
        del labels
        ablation = tmp / "envelope_components.npy"
        np.save(
            ablation, ndi.label(binary, np.ones((3, 3, 3), dtype=bool))[0], allow_pickle=False
        )
        del binary
        # Only after all label arrays have been computed do we open the reference.
        clean = tmp / name
        numeric_copy(src, clean)
        gt, _, meta = load_fiber_target(clean)
        if float(meta["tolerance"]) != 2.0:
            raise RuntimeError("target tolerance differs from the protocol")
        t = trace_quality(gt, np.array(mask.shape), strands, reviews)
        cards = {}
        for tag, path in (("exact", exact), ("envelope", wide), ("envelope_cc", ablation)):
            card = score_fiber_prediction(path, clean)
            if card["scoring_version"] != 3:
                raise RuntimeError("pin the scorer described in PROTOCOL.md")
            m = card["metrics"]
            print(
                name,
                tag,
                m["erl"],
                m["erl_merge_penalized"],
                m["splits"],
                m["merges"],
                "elapsed",
                round(time.perf_counter() - start, 2),
                flush=True,
            )
            cards[tag] = card
            if tag == "exact":
                cc = card["floors"]["floor_connected_components"]
                if (m["coverage"], m["precision"], m["pred_length"]) != (
                    cc["coverage"],
                    cc["precision"],
                    cc["pred_length"],
                ):
                    raise AssertionError("support should have matched the connected components")
        if (
            cards["envelope_cc"]["metrics"]["pred_length"]
            != cards["envelope"]["metrics"]["pred_length"]
        ):
            raise AssertionError("control did not preserve the expanded mask")
        data = {
            "cards": cards,
            "proposals": t,
            "packed_sha256": hashlib.sha256((src / "mask.npz").read_bytes()).hexdigest(),
        }
        save(result_dir / (name + ".json"), data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--scratch", type=Path, required=True)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--stage", choices=["development", "transfer", "all"], default="all")
    p.add_argument("--size", type=int, choices=[256, 512])
    p.add_argument("--resume", action="store_true", help="skip already written full scorecards")
    args = p.parse_args()
    args.results.mkdir(exist_ok=True, parents=True)
    args.scratch.mkdir(exist_ok=True, parents=True)
    candidates = sorted(args.data.glob("fibers_s*_*_*_*_*"), key=lambda d: (d.name[-3:], d.name))
    if len(candidates) != 21:
        raise RuntimeError(f"expected 21 targets, found {len(candidates)}")
    for d in candidates:
        dev = d.name.startswith("fibers_s1_")
        if args.stage != "all" and dev != (args.stage == "development"):
            continue
        if args.size and not d.name.endswith(f"_{args.size}"):
            continue
        dst = args.results / (d.name + ".json")
        if dst.exists():
            if args.resume:
                existing = json.loads(dst.read_text(encoding="utf-8"))
                if sorted(existing.get("cards", {})) != ["envelope", "envelope_cc", "exact"]:
                    raise RuntimeError(f"incomplete output {d.name}")
                continue
            raise FileExistsError(dst)
        run_one(d, args.results, args.scratch, args.workers)


if __name__ == "__main__":
    main()
