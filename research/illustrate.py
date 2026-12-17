"""Post-evaluation illustrations based on run statistics. No coordinates in the plots."""

import argparse
import json
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from benchmark import numeric_copy
from collate import GROUPS, PEN, RAW, check, group_name, read, write
from loomline import load_mask, rasterize, trace
from scrollgt.fibers.eval_trace import (
    _dilate_labels,
    _fiber_runs,
    floor_connected_components,
)
from scrollgt.fibers.target import load_fiber_target

PALETTE = ("#006c61", "#86c4b8", "#cd7047", "#e3e9e6")


def selection(data):
    """One example per group. Within a group pick the first name, without opening scores."""
    targets = sorted(p for p in data.glob("fibers_s*_*_*_*_*") if p.is_dir())
    buckets = defaultdict(list)
    for folder in targets:
        meta = read(folder / "meta.json")
        buckets[int(meta["size_class"]), meta["split"]].append(folder)
    check({k: len(v) for k, v in buckets.items()} == GROUPS, "data", "input set")
    return {key: buckets[key][0] for key in GROUPS}


def accounting(gt, grown, expected):
    """Account for the fate of in-crop run lengths using the pinned scorer."""
    records = []
    owners = defaultdict(set)
    for i, ref in enumerate(gt.fibers):
        runs, n, total, observed = _fiber_runs(ref, grown, 0.5, True)
        for label, _ in runs:
            owners[label].add(i)
        records.append((runs, n, total, observed))
    total = sum(r[2] for r in records)
    usable_squares, raw_squares = 0.0, 0.0
    bars = []
    for runs, _, length, covered in records:
        lengths = [d for k, d in runs if len(owners[k]) == 1]
        longest = max(lengths, default=0.0)
        kept = sum(lengths)
        raw_squares += sum(d * d for _, d in runs)
        usable_squares += sum(d * d for d in lengths)
        bars.append((length, longest, kept - longest, covered - kept, length - covered))
    reproduced = {
        RAW: round(raw_squares / total, 2),
        PEN: round(usable_squares / total, 2),
        "splits": sum(r[1] for r in records),
        "merges": sum(len(f) - 1 for f in owners.values()),
        "coverage": round(sum(r[3] for r in records) / total, 4),
        "gt_length": round(total, 1),
        "n_gt_fibers": len(records),
    }
    check(
        all(expected[k] == v for k, v in reproduced.items()),
        "illustration",
        f"run totals disagree with the scorecard {reproduced}",
    )
    check(all(min(row) >= -1e-5 for row in bars), "illustration", "length balance")
    return bars


def run(folder, expected):
    mask = load_mask(folder / "mask.npz")
    labels = rasterize(mask, trace(mask), workers=1)
    check(np.array_equal(labels > 0, mask), folder.name, "support")
    with tempfile.TemporaryDirectory() as directory:
        safe = Path(directory) / folder.name
        numeric_copy(folder, safe)
        gt, _, _ = load_fiber_target(safe)
    a = accounting(gt, _dilate_labels(labels, 2.0), expected["metrics"])
    del labels
    cc = floor_connected_components(mask)
    b = accounting(gt, _dilate_labels(cc, 2.0), expected["floors"]["floor_connected_components"])
    check(
        len(a) == len(b)
        and all(
            np.allclose([x[0], x[4]], [y[0], y[4]], rtol=0, atol=0.0001)
            for x, y in zip(a, b, strict=True)
        ),
        folder.name,
        "different fiber lengths",
    )
    return b, a


def picture(key, name, cc, exact):
    n = 12
    shown = sorted(range(len(cc)), key=lambda i: -cc[i][0])[:n]
    maximum = max(cc[i][0] for i in shown)
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="490" viewBox="0 0 1080 490" role="img">',
        "<title>What contributes length on the twelve longest annotated fibers?</title>",
        '<rect width="1080" height="490" fill="#fafbf8"/>',
    ]

    def text(x, y, label, size=15, bold=False, anchor="start", color="#153138"):
        weight = 700 if bold else 400
        lines.append(
            f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-weight="{weight}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{label}</text>'
        )

    def rect(x, y, w, h, c):
        lines.append(f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{h}" fill="{c}"/>')

    text(24, 34, group_name(key), 22, True)
    text(1050, 34, name[7:], 17, True, "end")
    text(
        24,
        66,
        f"12 longest references out of {len(cc)}   ·   In-crop length in voxels   ·   Tolerance 2   ·   Each row follows the same fiber across both panels",
        16,
    )
    for i, (x, title) in enumerate(
        zip(
            (24, 300, 548, 816),
            ("Longest unmerged run", "Other unmerged runs", "Runs with shared IDs", "Uncovered"),
            strict=True,
        )
    ):
        rect(x, 88, 16, 16, PALETTE[i])
        text(x + 25, 102, title, 16)
    text(82, 141, "Length", 16, True, "end")
    for left, title in ((104, "Connected components"), (591, "Loomline")):
        text(left, 141, title, 17, True)
        text(left + 454, 141, "Longest", 15, False, "end")
    for rank, i in enumerate(shown):
        y = 158 + rank * 24
        text(82, y + 14, f"{cc[i][0]:.1f}", 15, False, "end")
        for left, row in ((104, cc[i]), (591, exact[i])):
            x = float(left)
            for amount, color in zip(row[1:], PALETTE, strict=True):
                w = max(0.0, amount) * 376 / maximum
                if w > 0:
                    rect(x, y, w, 17, color)
                x += w
            text(left + 454, y + 14, f"{row[1]:.1f}", 15, True, "end")
    text(
        24,
        472,
        "Bars group lengths by outcome. They do not show spatial order. A shared ID touches at least two reference fibers in this cube.",
        16,
    )
    lines.append("</svg>")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument(
        "--cards", type=Path, required=True, help="exact/ or the original benchmark directory"
    )
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--size", type=int, choices=[256, 512])
    args = p.parse_args()
    args.out.mkdir(exist_ok=True)
    for key, src in selection(args.data).items():
        if args.size and key[0] != args.size:
            continue
        dst = args.out / (src.name + ".svg")
        if dst.exists():
            raise FileExistsError(dst)
        card = read(args.cards / (src.name + ".json"))
        if "cards" in card:
            card = card["cards"]["exact"]
        check(
            card["target"] == src.name
            and card["scoring_version"] == 3
            and card["tolerance"] == 2
            and card["prediction"] == "labels.npy",
            src.name,
            "wrong card",
        )
        print("Start", src.name, flush=True)
        cc, exact = run(src, card)
        write(dst, picture(key, src.name, cc, exact))

        def fractions(data):
            vals = sum((np.array(v) for v in data), start=np.zeros(5))
            return [round(100 * x / vals[0], 1) for x in vals[1:]]

        print(json.dumps([src.name, len(cc), fractions(cc), fractions(exact)]), flush=True)


if __name__ == "__main__":
    main()
