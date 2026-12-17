"""Validate a complete run and make the public tables without copying source arrays."""

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from html import escape
from pathlib import Path
from statistics import mean, median

import numpy as np

PRIMARY = "primary"
CROSS = "cross_scroll"
NEW = "held_out"
SPLITS = {
    PRIMARY: "Development · Scroll 1",
    CROSS: "Cross-scroll · Scroll 5",
    NEW: "Mask held out",
}
GROUPS = {(256, PRIMARY): 5, (256, CROSS): 3, (256, NEW): 2, (512, CROSS): 3, (512, NEW): 8}
NAMES = {
    "exact": "labels.npy",
    "envelope": "envelope.npy",
    "envelope_cc": "envelope_components.npy",
}
METHODS = {
    "cc": "Connected components",
    "exact": "Loomline",
    "envelope": "Wider Loomline",
    "envelope_cc": "Wider components",
    "tracer_strict_relink": "ScrollGT tracer",
    "villa_neural_tracer": "Villa neural",
    "villa_neural_tracer_scan_context": "Villa neural + context",
}
METRICS = (
    "erl",
    "erl_merge_penalized",
    "coverage",
    "precision",
    "splits",
    "merges",
    "pred_length",
    "n_gt_fibers",
    "n_pred_instances",
    "merged_instances",
    "gt_length",
)
RAW, PEN = METRICS[:2]
Q = ("paths", "same80", "multi8", "below20")
SUPPORT = ("coverage", "precision", "pred_length")
REPO = "https://github.com/jonmarrs/scrollgt/tree/c7b2f6f22566c33c6adaa39a03fa46f826f5318a"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, s):
    path.write_text(s.rstrip() + "\n", encoding="utf-8", newline="\n")


def put(path, obj):
    write(path, json.dumps(obj, indent=2, sort_keys=True, allow_nan=False))


def check(ok, who, what):
    if not ok:
        raise ValueError(f"{who} · {what}")


def validate(file, folder):
    name = file.stem
    check(re.fullmatch(r"fibers_s[135](?:_\d{5}){3}_(?:256|512)", name), name, "cube name")
    d = read(file)
    m = read(folder / name / "meta.json")
    check(m["target_id"] == name and m["family"] == "fiber_connectivity", name, "identity")
    size, split = int(m["size_class"]), m["split"]
    check(
        (size, split) in GROUPS and m["shape"] == [size] * 3 and name.endswith(str(size)),
        name,
        "class or split",
    )
    scroll = name.split("_")[1]
    expected = {"s1": PRIMARY, "s3": NEW}.get(scroll)
    if expected is None:
        expected = NEW if name.startswith(("fibers_s5_13497_", "fibers_s5_16997_")) else CROSS
    check(
        split == expected and m["floors_scoring_version"] == 3 and m["tolerance"] == 2,
        name,
        "input version or split",
    )
    mask = folder / name / "mask.npz"
    check(d["packed_sha256"] == hashlib.sha256(mask.read_bytes()).hexdigest(), name, "mask hash")
    with np.load(mask, allow_pickle=False) as data:
        check(data["shape"].tolist() == m["shape"], name, "mask dimensions")
        count = int(np.bitwise_count(data["packed"]).sum())
    floors = m["floors"]
    cards = d["cards"]
    check(set(cards) == set(NAMES), name, "missing control")
    for key, card in cards.items():
        check(
            card["scoring_version"] == 3
            and card["tolerance"] == 2
            and card["target"] == name
            and card["size_class"] == size
            and card["split"] == split
            and card["prediction"] == NAMES[key]
            and card["floors_source"] == "published",
            name,
            "card header " + key,
        )
        check(card["ground_truth_nml"] == m["ground_truth"]["nml"], name, "reference annotation")
        check(
            card["floors"] == {k: v for k, v in floors.items() if k.startswith("floor_")},
            name,
            "stored floors",
        )
    values = {k: v["metrics"] for k, v in cards.items()}
    values["cc"] = floors["floor_connected_components"]
    for k in METHODS:
        if k not in values:
            values[k] = floors[k]
    for k, v in values.items():
        check(
            all(math.isfinite(v[f]) and v[f] >= 0 for f in METRICS)
            and v["scoring_version"] == 3
            and v["tolerance"] == 2
            and v["n_gt_fibers"] == m["ground_truth"]["n_fibers_scored"]
            and v["gt_length"] == values["cc"]["gt_length"]
            and v["coverage"] <= 1
            and v["precision"] <= 1
            and v[PEN] <= v[RAW],
            name,
            "metrics " + k,
        )
        for f in (RAW, PEN):
            # Scorecards round the headline and conditional ERLs to two decimals
            # and coverage to four. Account for all three rounding intervals.
            conditional = v[f + "_covered"]
            check(
                abs(v[f] - conditional * v["coverage"]) <= 0.01001 + 0.00005 * conditional,
                name,
                "inconsistent covered length " + k,
            )
    check(
        values["exact"]["pred_length"] == count <= values["envelope"]["pred_length"],
        name,
        "foreground size",
    )
    for a, b in (("exact", "cc"), ("envelope", "envelope_cc")):
        check(all(values[a][f] == values[b][f] for f in SUPPORT), name, "support " + a)
    q = d["proposals"]
    check(set(q) == {"all", "shortlist"}, name, "queue types")
    for bucket in q.values():
        check(
            set(bucket) == set(Q)
            and all(type(v) is int and 0 <= v <= bucket["paths"] for v in bucket.values())
            and bucket["same80"] + bucket["below20"] <= bucket["paths"],
            name,
            "queue bounds",
        )
    check(all(q["shortlist"][k] <= q["all"][k] for k in Q), name, "queue subset")
    return {"name": name, "key": (size, split), "scores": values, "proposals": q, "source": d}


def delta(row, field, method="exact", other="cc"):
    data = row["scores"]
    return round(data[method][field] - data[other][field], 6)


def compare(rows, method="exact", other="cc"):
    raw = [delta(t, RAW, method, other) for t in rows]
    adj = [delta(t, PEN, method, other) for t in rows]
    return {
        "raw": mean(raw),
        "pen": mean(adj),
        "median_raw": median(raw),
        "median_pen": median(adj),
        "win_raw": sum(d > 0 for d in raw),
        "win_pen": sum(d > 0 for d in adj),
        "both": sum(x > 0 and y > 0 for x, y in zip(raw, adj, strict=True)),
    }


def group_name(key):
    size, split = key
    return SPLITS[split] + (f" · Scroll {5 if size == 256 else 3}" if split == NEW else "")


def buckets(rows):
    for key in GROUPS:
        yield key, [r for r in rows if r["key"] == key]


def table(file, records):
    with file.open("x", newline="", encoding="utf-8") as f:
        output = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
        output.writeheader()
        output.writerows(records)


def files(out, rows):
    (out / "exact").mkdir()
    (out / "controls").mkdir()
    scores, paired, paths = [], [], []
    for r in rows:
        name = r["name"]
        size, split = r["key"]
        base = {"target": name, "side": size, "split": split}
        data = r["source"]
        put(out / "exact" / (name + ".json"), data["cards"]["exact"])
        put(
            out / "controls" / (name + ".json"),
            {
                "cards": {k: v for k, v in data["cards"].items() if k != "exact"},
                "packed_sha256": data["packed_sha256"],
                "proposals": data["proposals"],
            },
        )
        for method in METHODS:
            scores.append(
                {**base, "method": method, **{k: r["scores"][method][k] for k in METRICS}}
            )
        paired.append(
            {
                **base,
                **{f"delta_{k}": delta(r, k) for k in METRICS[:7]},
                "wins_both": int(delta(r, RAW) > 0 and delta(r, PEN) > 0),
            }
        )
        for subset in ("all", "shortlist"):
            paths.append({**base, "queue": subset, **r["proposals"][subset]})
    table(out / "metrics.csv", scores)
    table(out / "paired.csv", paired)
    table(out / "proposals.csv", paths)


def plot(size, rows):
    """Fixed-support paired values, with one shared scale per cube size."""
    grouped = [(k, g) for k, g in buckets(rows) if k[0] == size and g]
    ceiling = 50 * math.ceil(
        max(
            r["scores"][method][RAW]
            for r in rows
            if r["key"][0] == size
            for method in ("cc", "exact")
        )
        / 50
    )
    height = 181 + sum(47 + 37 * len(group) for _, group in grouped) + 38
    body = []
    ink, soft, green, ochre = "#102b32", "#4c6366", "#006e64", "#93451c"

    def text(x, y, s, sz=16, color=ink, bold=False, anchor="start", mono=False):
        family = "Consolas,monospace" if mono else "Arial,sans-serif"
        weight = 700 if bold else 400
        body.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{sz}" '
            f'font-weight="{weight}" font-family="{family}" fill="{color}">{escape(str(s))}</text>'
        )

    def line(x, y, x2, y2, c, width=1):
        body.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="{c}" stroke-width="{width}"/>')

    def cc(x, y):
        body.append(
            f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="white" stroke="{ink}" stroke-width="2.4"/>'
        )

    def ours(x, y):
        body.append(
            f'<circle cx="{x}" cy="{y}" r="6.4" fill="{green}" stroke="#fff" stroke-width="1"/>'
        )

    body.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {height}" '
        f'width="1120" height="{height}" role="img" aria-labelledby="title desc">'
    )
    body.append(f'<title id="title">Paired run lengths at {size}³</title>')
    body.append(
        '<desc id="desc">Each row pairs connected components and Loomline on one mask. '
        "Tables accompany this plot. Longer runs score higher. Changes are Loomline minus components.</desc>"
    )
    body.append(f'<rect width="1120" height="{height}" fill="#fafbf8"/>')
    text(26, 41, f"{size}³   /   Same foreground, different fiber IDs", 26, bold=True)
    cc(715, 32)
    text(732, 38, "Connected components", 17)
    ours(948, 32)
    text(964, 38, "Loomline", 17, bold=True, color=green)
    text(
        26,
        76,
        "ScrollGT v3   ·   Tolerance 2 voxels   ·   Units in voxels   ·   Δ = Loomline minus components",
        17,
        soft,
    )
    line(26, 97, 1094, 97, "#c3d0cc")
    text(26, 127, "Target", 18, bold=True)
    width = 275
    panels = [(282, RAW, "Raw ERL"), (700, PEN, "Merge-penalized ERL")]
    for x, field, title in panels:
        text(x, 127, title, 18, bold=True)
        text(x + 375, 127, "Δ", 18, bold=True, anchor="end")
        for tick in range(0, ceiling + 1, 50):
            text(round(x + width * tick / ceiling, 2), 155, tick, 14, soft, anchor="middle")
    y = 165
    for key, group in grouped:
        body.append(f'<rect x="0" y="{y}" width="1120" height="33" fill="#e3eee8"/>')
        text(26, y + 23, group_name(key) + f"   ·   n = {len(group)}", 16, green, True)
        y += 35
        for x, _, _ in panels:
            for tick in range(0, ceiling + 1, 50):
                px = round(x + width * tick / ceiling, 2)
                line(px, y, px, y + 37 * len(group), "#d1dbd7")
        for r in group:
            text(26, y + 24, r["name"][7:-4], 16, mono=True)
            for x, field, _ in panels:
                a, b = (
                    round(x + width * r["scores"][k][field] / ceiling, 2) for k in ("cc", "exact")
                )
                change = delta(r, field)
                color = green if change >= 0 else ochre
                line(a, y + 18, b, y + 18, color, 2.7)
                cc(a, y + 18)
                ours(b, y + 18)
                text(x + 375, y + 24, f"{change:+.2f}", 17, color, True, "end", True)
            y += 37
        y += 12
    text(
        26, y + 24, "A longer run may join different fibers. Read both panels together.", 16, soft
    )
    body.append("</svg>")
    return "\n".join(body)


def metrics(group, key, method):
    return mean(r["scores"][method][key] for r in group)


def ratio(n, d):
    return f"{n}/{d} ({100 * n / d:.1f}%)" if d else "0/0"


def summarize(rows):
    lines = [
        "# All results",
        "",
        (
            "These are unweighted means of the displayed v3 scores within one split and cube size. "
            "The scorer uses a tolerance of 2 voxels. ERL divides the sum of squared run lengths by the "
            "ground-truth length. The penalized version removes runs assigned to merging IDs from the "
            "numerator. Higher scores are better. CC denotes 26-connected components."
        ),
        "",
        (
            "[All seven methods](metrics.csv) · [Paired changes](paired.csv) · [Proposals](proposals.csv) · "
            f"[Input revision]({REPO}) · [Protocol](../research/PROTOCOL.md)"
        ),
        "",
        (
            "Every linked target opens its primary scorecard. The controls link contains two further "
            "scorecards, the mask hash and the proposal check. The three reference tracers and original "
            "CC numbers come from the pinned target metadata. They were not rerun here. The reference "
            "tracers use different voxel support. Only compare methods within a size and split."
        ),
    ]
    for size in (256, 512):
        lines.extend(
            [
                "",
                f"## {size}³ cubes",
                "",
                f"![Paired raw and merge-penalized expected run lengths on {size}³ cubes](paired-{size}.svg)",
            ]
        )
        for key, group in buckets(rows):
            if key[0] != size or not group:
                continue
            n = len(group)
            c = compare(group)
            lines.extend(
                [
                    "",
                    f"### {group_name(key)}",
                    "",
                    (
                        "The mean change in raw and penalized ERL is "
                        f"**{c['raw']:+.2f} / {c['pen']:+.2f}** voxels. The medians are "
                        f"{c['median_raw']:+.2f} / {c['median_pen']:+.2f}. Wins on raw, penalized and both "
                        f"are {c['win_raw']}/{n}, {c['win_pen']}/{n} and {c['both']}/{n}."
                    ),
                    "",
                    "| Method | ERL | Penalized | Coverage | Precision | Splits | Merges | Labeled voxels |",
                    "|---|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for k, title in METHODS.items():
                fields = [metrics(group, f, k) for f in METRICS[:7]]
                fmt = (".2f", ".2f", ".4f", ".4f", ".1f", ".1f", ",.0f")
                line = " | ".join(format(x, spec) for x, spec in zip(fields, fmt, strict=True))
                lines.append(f"| {title} | {line} |")
            lines.extend(
                [
                    "",
                    "Each pair below gives raw / penalized ERL. Changes are against original CC.",
                    "",
                    "| Primary card | CC | Loomline | Change | Wider Loomline | Wider CC |",
                    "|---|---:|---:|---:|---:|---:|",
                ]
            )
            for r in group:

                def pair(k, row=r):
                    fields = row["scores"][k]
                    return f"{fields[RAW]:.2f} / {fields[PEN]:.2f}"

                name = r["name"]
                lines.append(
                    f"| [{name[7:-4]}](exact/{name}.json) | {pair('cc')} | {pair('exact')} | "
                    f"{delta(r, RAW):+.2f} / {delta(r, PEN):+.2f} | "
                    f"[{pair('envelope')}](controls/{name}.json) | {pair('envelope_cc')} |"
                )
            lines.extend(
                [
                    "",
                    (
                        "Counts pool proposals within this group. The shortlist is a subset of all paths. "
                        "Flags may overlap. The paths share input masks and cannot be treated as independent trials."
                    ),
                    "",
                    "| Queue | Same fiber ≥80% | Multiple IDs with ≥8 samples | Best ID <20% |",
                    "|---|---:|---:|---:|",
                ]
            )
            for bucket in ("all", "shortlist"):
                sums = Counter()
                for r in group:
                    sums.update(r["proposals"][bucket])
                line = " | ".join(ratio(sums[k], sums["paths"]) for k in Q[1:])
                lines.append(f"| {bucket.capitalize()} | {line} |")
    lines.extend(
        [
            "",
            "## Reading the files",
            "",
            (
                "The paired CSV uses primary minus original CC. A negative split or merge change means "
                "fewer events. The foreground should have zero change in coverage, precision and voxel count. "
                "Wider CC and wider Loomline share an expanded support, so use the wider control to separate "
                "the role of the voxel footprint from identity assignment. The original CC result is repeated "
                "in the floors of every card, including the wider cards."
            ),
            "",
            (
                "Proposal counts use the closest reference sample within four voxels. See the "
                "[protocol](../research/PROTOCOL.md) for the denominators. An empty shortlist is reported "
                "as 0/0. These scores cannot establish physical continuity or a correct wrap number."
            ),
        ]
    )
    return "\n".join(lines)


def collate(source, data, out):
    names = {d.name for d in data.glob("fibers_s*_*_*_*_*") if d.is_dir()}
    paths = sorted(source.glob("*.json"))
    if len(names) != 21 or {p.stem for p in paths} != names:
        raise ValueError("need all and only the 21 target runs")
    rows = [validate(p, data) for p in paths]
    if Counter(r["key"] for r in rows) != GROUPS:
        raise ValueError("unexpected group composition")
    rows.sort(key=lambda r: (list(GROUPS).index(r["key"]), r["name"]))
    out.mkdir(exist_ok=False)
    files(out, rows)
    for size in (256, 512):
        write(out / f"paired-{size}.svg", plot(size, rows))
    write(out / "README.md", summarize(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    collate(a.results, a.data, a.out)
