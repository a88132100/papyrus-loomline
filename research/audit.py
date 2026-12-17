"""Recalculate paired findings using only published cards and the standard library."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import mean

RAW = "erl"
PEN = "erl_merge_penalized"
GROUPS = {
    (256, "primary"): 5,
    (256, "cross_scroll"): 3,
    (256, "held_out"): 2,
    (512, "cross_scroll"): 3,
    (512, "held_out"): 8,
}


def read(folder):
    paths = sorted((folder / "exact").glob("*.json"))
    if len(paths) != 21 or {p.name for p in paths} != {
        p.name for p in (folder / "controls").glob("*.json")
    }:
        raise ValueError("need the same 21 names in exact/ and controls/")
    rows = []
    for p in paths:
        card = json.loads(p.read_text("utf-8"))
        extra = json.loads((folder / "controls" / p.name).read_text("utf-8"))
        key = (card["size_class"], card["split"])
        for c in [card, *extra["cards"].values()]:
            if (
                c["scoring_version"] != 3
                or c["target"] != p.stem
                or c["tolerance"] != 2
                or (c["size_class"], c["split"]) != key
                or c["floors"] != card["floors"]
            ):
                raise ValueError(f"check the card headers for {p.stem}")
        cc = card["floors"]["floor_connected_components"]
        single = card["floors"]["floor_single_instance"]
        exact = card["metrics"]
        wider = extra["cards"]["envelope"]["metrics"]
        wider_cc = extra["cards"]["envelope_cc"]["metrics"]
        for field in ("coverage", "precision", "pred_length", "gt_length"):
            if (
                exact[field] != cc[field]
                or single[field] != cc[field]
                or wider[field] != wider_cc[field]
            ):
                raise ValueError(f"different support statistics for {p.stem}")
        if single[RAW] < max(exact[RAW], cc[RAW]) or single[PEN] != 0:
            raise ValueError(f"check the one-label comparison for {p.stem}")
        scores = {"cc": cc, "one": single, "exact": exact, "wide": wider, "wide_cc": wider_cc}
        rows.append((key, scores, extra["proposals"]))
    if Counter(k for k, _, _ in rows) != GROUPS:
        raise ValueError("check the split membership")
    return rows


def summarize(rows):
    for key in GROUPS:
        subset = [s for k, s, _ in rows if k == key]
        print(*key, f"(n = {len(subset)})")
        for method in ("cc", "one", "exact", "wide", "wide_cc"):
            a, b = (mean(s[method][m] for s in subset) for m in (RAW, PEN))
            print(f"  {method:>8}  {a:6.2f} / {b:6.2f}")
        gaps = [round(s["one"][RAW] - s["cc"][RAW], 2) for s in subset]
        print(
            f"  Maximum available raw gain over CC, mean {mean(gaps):.3f}  max {max(gaps):.2f}  ties {gaps.count(0.0)}"
        )
        for left, right in (("exact", "cc"), ("wide", "cc"), ("wide", "wide_cc")):
            changes = [[round(s[left][m] - s[right][m], 2) for m in (RAW, PEN)] for s in subset]
            raw, pen = zip(*changes, strict=True)
            both = sum(a > 0 and b > 0 for a, b in changes)
            print(f"  {left} vs {right}  {mean(raw):+.2f} / {mean(pen):+.2f}  dual wins {both}")
        for bucket in ("all", "shortlist"):
            totals = Counter()
            for k, _, proposals in rows:
                if k == key:
                    totals.update(proposals[bucket])
            print(f"  {bucket}", dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder", type=Path, nargs="?", default=Path(__file__).resolve().parents[1] / "scores"
    )
    summarize(read(parser.parse_args().folder))
