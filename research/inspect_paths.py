"""Build a private offline triage sheet from mask proposals and an optional CT crop."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

import numpy as np
from loomline import load_mask, review, trace, vc3d_fiber
from scipy import ndimage as ndi

RADIUS = 16
SIDE = RADIUS * 2 + 1


def phantom():
    """Analytic tubes, including a segment present only in the binary input."""
    z, y, x = np.ogrid[:76, :120, :216]
    h = np.sin(x / 31)
    a = 24 + 3 * h
    b = 26 + 4 * np.cos(x / 37)
    first = (z - a) ** 2 + (y - b) ** 2 < 4.3**2
    other = (z - a - 4) ** 2 + (y - b - 12 - 3 * h) ** 2 < 3.4**2
    cross = (x - 116 - 0.06 * y) ** 2 + (z - 18.9) ** 2 < 3.6**2
    lower = (z - 54 - 4 * np.cos(x / 24)) ** 2 + (y - 79 - 6 * h) ** 2 < 4**2
    near = (z - 57) ** 2 + (y - 90 - 3 * np.sin(x / 22)) ** 2 < 3**2
    separate = (x - 54 - 8 * np.cos(y / 31)) ** 2 + (z - 41 - 3 * np.sin(y / 13)) ** 2 < 3.8**2
    arc = (z - 65 + 3 * np.sin(x / 55)) ** 2 + (y - 44 + 5 * np.cos(x / 42)) ** 2 < 3.1**2
    mask = arc | first | other | cross | lower | near | separate
    # The lower tube has a short low-signal interruption in the simulated scan.
    weight = lower * np.where((x >= 98) & (x < 112), 0.0, 105.0)
    field = (
        arc * 119.0
        + first * 123.0
        + other * 77.0
        + cross * 99.0
        + weight
        + near * 64.0
        + separate * 91.0
    )
    rng = np.random.default_rng(137)
    bed = 25.0 + 11.0 * np.cos((z + 0.12 * y + np.sin(x / 14)) / 1.7)
    raw = bed + field + rng.normal(0.0, 12.0, mask.shape)
    return mask, ndi.gaussian_filter(raw, 0.68).astype(np.float32)


def normalized(v):
    norm = np.linalg.norm(v, axis=-1, keepdims=True)
    if np.any(norm < 1e-7):
        raise ValueError("degenerate direction along path")
    return v / norm


def local_axes(line):
    """Two smooth normal directions for a stack of cross sections, in ZYX."""
    if len(line) < 2 or not np.all(np.isfinite(line)):
        raise ValueError("path must contain at least two finite points")
    tangent = normalized(np.gradient(line, axis=0))
    u = np.empty_like(tangent)
    seed = np.eye(3)[np.argmin(np.abs(tangent[0]))]
    for i, t in enumerate(tangent):
        # Project the previous axis into this normal plane to limit roll.
        projected = seed - t * np.dot(seed, t)
        if np.linalg.norm(projected) < 1e-7:
            seed = np.eye(3)[np.argmin(np.abs(t))]
            projected = seed - t * np.dot(seed, t)
        seed = normalized(projected)
        u[i] = seed
    return u, np.cross(tangent, u)


def planes(line):
    u, v = local_axes(line)
    yy, xx = np.mgrid[-RADIUS : RADIUS + 1, -RADIUS : RADIUS + 1]
    return (
        line[:, None, None, :]
        + u[:, None, None, :] * xx[:, :, None]
        + v[:, None, None, :] * yy[:, :, None]
    )


def window(raw):
    """Use a fixed intensity window per sheet. Never change the tracing input."""
    if raw.ndim != 3 or raw.dtype.kind not in "iuf":
        raise ValueError("expected a scalar integer or float CT crop")
    if not np.isfinite(raw).all():
        raise ValueError("CT crop contains a nonfinite value")
    step = max(1, int(np.ceil(np.cbrt(raw.size / 1_000_000))))
    lo, hi = np.percentile(raw[::step, ::step, ::step], [1, 99.8])
    if lo >= hi:
        lo, hi = float(raw.min()), float(raw.max())
    if not np.isfinite(hi - lo) or lo >= hi:
        raise ValueError("no usable contrast")
    return float(lo), float(hi)


def stack(raw, grid, bounds=None):
    # Reserve 0 for outside the input, 1 = valid black, 255 = white.
    p = np.moveaxis(grid, -1, 0)
    if bounds is None:
        values = ndi.map_coordinates(raw, p, order=0, cval=0, output=np.uint8)
        result = (values * 254 + 1).astype(np.uint8)
    else:
        low, high = bounds
        values = ndi.map_coordinates(raw, p, order=1, cval=low, output=np.float64)
        result = (np.rint(254 * np.clip((values - low) / (high - low), 0, 1)) + 1).astype(
            np.uint8
        )
    outside = ((grid < 0) | (grid > np.asarray(raw.shape) - 1)).any(axis=-1)
    result[outside] = 0
    return base64.b64encode(result.tobytes()).decode("ascii")


def sheet(mask, origin, volume, raw=None, demo=False, *, proposals=None):
    if raw is not None and raw.shape != mask.shape:
        raise ValueError("mask and CT must use the same ZYX grid")
    bounds = None if raw is None else window(raw)
    if proposals is None:
        strands = trace(mask)
        summary = review(mask, strands)
    else:
        strands, summary = proposals
    items = []
    for row, strand in zip(summary, strands, strict=True):
        if not row.shortlist:
            continue
        obj = vc3d_fiber(strand, origin, volume, row.label)
        xyz = np.asarray(obj["line_points"])
        grid = planes(xyz[:, ::-1] - np.asarray(origin))
        item = {
            "label": row.label,
            "uuid": obj["uuid"],
            "xyz": np.round(xyz, 3).tolist(),
            "length": round(row.length, 2),
            "links": int(row.links),
            "maxJoin": round(row.longest_join, 2),
            "bend": round(row.turn_deg, 1),
            "inside": round(100 * row.interior, 1),
            "mask": stack(mask, grid),
        }
        if raw is not None:
            item["scan"] = stack(raw, grid, bounds)
        items.append(item)
    if not items:
        raise ValueError("no path met the review filter, no sheet generated")
    payload = {
        "demo": demo,
        "side": SIDE,
        "window": bounds,
        "items": items,
        "proposed": len(summary),
        "shape": list(mask.shape),
    }
    if demo:
        # Start at the artificial interruption. This label is never used in tracing.
        _, i, j = min(
            (np.linalg.norm(np.array(point) - (105, 77, 53)), i, j)
            for i, item in enumerate(items)
            for j, point in enumerate(item["xyz"])
        )
        payload["focus"] = [i, j]
    return payload


def markup(payload):
    encoded = json.dumps(payload, allow_nan=False, separators=(",", ":"), sort_keys=True)
    if "<" in encoded:
        raise ValueError("unexpected character in numeric sheet")
    digest = hashlib.sha256(encoded.encode("ascii")).hexdigest()
    page = Path(__file__).with_name("inspection.html").read_text("utf-8")
    if page.count("@@SHEET@@") != 1 or page.count("@@DIGEST@@") != 1:
        raise ValueError("template does not match the generator")
    return page.replace("@@SHEET@@", encoded).replace("@@DIGEST@@", digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new self-contained HTML file")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--mask", type=Path)
    parser.add_argument("--ct", type=Path, help="optional numeric NPY crop aligned to the mask")
    parser.add_argument("--origin-zyx", nargs=3, type=int)
    parser.add_argument("--volume-id")
    a = parser.parse_args()
    if a.output.suffix.lower() != ".html" or a.output.exists():
        parser.error("choose a new .html file")
    if a.demo:
        if a.origin_zyx or a.volume_id or a.ct:
            parser.error("use --demo on its own")
        mask, raw = phantom()
        content = sheet(mask, (0, 0, 0), "loomline-synthetic", raw, True)
    else:
        if not a.origin_zyx or not a.volume_id:
            parser.error("provide --origin-zyx and --volume-id to match the exported UUIDs")
        raw = np.load(a.ct, allow_pickle=False, mmap_mode="r") if a.ct else None
        if raw is not None and not isinstance(raw, np.ndarray):
            parser.error("CT must be a numeric NPY file")
        content = sheet(load_mask(a.mask), a.origin_zyx, a.volume_id, raw)
    html = markup(content)
    with a.output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"Ready to inspect {len(content['items'])} of {content['proposed']} paths.")
    if not a.demo:
        print("Keep this sheet local. It contains coordinates and sampled image data.")


if __name__ == "__main__":
    main()
