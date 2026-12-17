"""Exploratory control. For the same number of reviews per cube, take the longest paths."""

import argparse
import hashlib
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
from benchmark import numeric_copy, trace_quality
from collate import GROUPS, Q, check, read, table
from loomline import load_mask, review, trace
from scrollgt.fibers.target import load_fiber_target


def longest(rows):
    """Use the same queue size. Ties go to the lower generated path ID."""
    k = sum(r.shortlist for r in rows)
    chosen = sorted(rows, key=lambda r: (-r.length, r.label))[:k]
    ids = {r.label for r in chosen}
    return [replace(r, shortlist=r.label in ids) for r in rows]


def compare(folder, controls):
    name = folder.name
    expected = read(controls / (name + ".json"))
    source = folder / "mask.npz"
    check(
        hashlib.sha256(source.read_bytes()).hexdigest() == expected["packed_sha256"], name, "mask"
    )
    mask = load_mask(source)
    paths = trace(mask)
    selected = review(mask, paths)
    alternative = longest(selected)
    retained = [r for r in selected if r.shortlist]
    by_length = [r for r in alternative if r.shortlist]
    check(len(retained) == len(by_length), name, "size mismatch")
    with tempfile.TemporaryDirectory() as tmp:
        safe = Path(tmp) / name
        numeric_copy(folder, safe)
        gt, _, meta = load_fiber_target(safe)
    found = trace_quality(gt, np.asarray(mask.shape), paths, alternative)
    check(found["all"] == expected["proposals"]["all"], name, "full queue changed")
    original = expected["proposals"]["shortlist"]
    check(original["paths"] == found["shortlist"]["paths"] == len(retained), name, "queue size")
    fields = {
        "target": name,
        "side": int(meta["size_class"]),
        "split": meta["split"],
        "k": len(retained),
        "overlap": len({r.label for r in retained} & {r.label for r in by_length}),
    }
    for prefix, items, scores in (
        ("filter", retained, original),
        ("longest", by_length, found["shortlist"]),
    ):
        fields[prefix + "_length"] = round(sum(r.length for r in items), 2)
        for key in Q[1:]:
            fields[prefix + "_" + key] = scores[key]
    return fields


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", required=True, type=Path)
    p.add_argument("--controls", required=True, type=Path, help="the full controls/ directory")
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    folders = sorted(d for d in a.data.glob("fibers_s*_*_*_*_*") if d.is_dir())
    if len(folders) != 21 or {d.name for d in folders} != {
        d.stem for d in a.controls.glob("*.json")
    }:
        raise ValueError("require all targets and corresponding controls")
    rows = []
    for folder in folders:
        result = compare(folder, a.controls)
        print(
            result["target"],
            result["k"],
            result["filter_same80"],
            result["longest_same80"],
            flush=True,
        )
        rows.append(result)
    for (size, split), count in GROUPS.items():
        check(
            sum((r["side"], r["split"]) == (size, split) for r in rows) == count,
            split,
            "target count",
        )
    rows.sort(key=lambda r: (list(GROUPS).index((r["side"], r["split"])), r["target"]))
    table(a.output, rows)


if __name__ == "__main__":
    main()
