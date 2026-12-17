"""Input, report and geometry interchange. Volume coordinates use voxel units."""

import csv
import hashlib
import json
import uuid
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .review import Review, resample
from .trace import Strand


def load_mask(path: Path) -> np.ndarray:
    """Read a binary NPY or a ScrollGT-style packed mask, never the annotation file."""
    path = Path(path)
    if path.suffix == ".npy":
        array = np.load(path, allow_pickle=False)
        if array.ndim != 3 or not array.size or array.dtype.kind not in "biu":
            raise ValueError("need a nonempty 3D bool or integer mask")
        if array.min() < 0 or array.max() > 1:
            raise ValueError("expected a binary mask of 0 and 1")
        return array.astype(bool, copy=False)
    if path.suffix != ".npz":
        raise ValueError("supply mask.npz or a binary .npy")
    with np.load(path, allow_pickle=False) as f:
        raw = f["shape"]
        if raw.dtype.kind not in "iu" or raw.shape != (3,):
            raise ValueError("shape must be a triple of integers")
        z, y, x = map(int, raw)
        packed = f["packed"]
    n = z * y * x
    if (
        min(z, y, x) <= 0
        or packed.dtype != np.uint8
        or packed.ndim != 1
        or packed.size != (n + 7) // 8
    ):
        raise ValueError("invalid packed mask or shape")
    return np.unpackbits(packed, count=n).reshape(z, y, x).view(bool)


def write_report(rows: list[Review], path: Path):
    with path.open("x", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(Review.__dataclass_fields__))
        out.writeheader()
        for row in rows:
            out.writerow(
                {k: round(v, 6) if isinstance(v, float) else v for k, v in asdict(row).items()}
            )


def vc3d_fiber(strand: Strand, origin_zyx, volume_id: str, label: int) -> dict:
    """Create a v4 proposal. No claim of human controls or optimizer runs."""
    origin = np.asarray(origin_zyx, dtype=np.float64)
    if origin.shape != (3,) or not np.isfinite(origin).all() or not volume_id.strip():
        raise ValueError("need a finite ZYX voxel origin and a volume identifier")
    line = resample(strand.points, pitch=1.0)
    xyz = np.ascontiguousarray((line + origin)[:, ::-1], dtype="<f8")
    if not np.isfinite(xyz).all() or np.any(np.all(xyz[:-1] == xyz[-1], axis=1)):
        raise ValueError("invalid or repeated final control")
    signature = hashlib.sha256(xyz.tobytes()).hexdigest()
    uid = uuid.uuid5(uuid.NAMESPACE_URL, f"loomline/v1/{volume_id}/{signature}")
    points = xyz.tolist()
    return {
        "type": "vc3d_fiber",
        "version": 4,
        "uuid": str(uid),
        "generation": 0,
        "line_points": points,
        "control_points": [{"position": points[i], "tags": ["unreviewed"]} for i in (0, -1)],
        "name": f"Loomline proposal {label}",
    }


def write_fibers(folder, strands, rows, origin_zyx, volume_id):
    """Save only the shortlist, in a separate folder for inspection."""
    folder.mkdir(exist_ok=False)
    for strand, row in zip(strands, rows, strict=True):
        if row.shortlist:
            obj = vc3d_fiber(strand, origin_zyx, volume_id, row.label)
            name = folder / f"fiber-{row.label}.json"
            name.write_text(json.dumps(obj, allow_nan=False) + "\n", encoding="utf-8")
