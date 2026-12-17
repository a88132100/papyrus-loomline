"""Voxelise centreline IDs. The exact mode never changes the segmentation."""

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from .trace import Strand


def _tree(strands):
    pts = np.vstack([s.guide for s in strands])
    ids = np.repeat(
        np.arange(1, len(strands) + 1, dtype=np.int32), [len(s.guide) for s in strands]
    )
    return cKDTree(pts), np.r_[ids, np.int32(0)]


def _neighborhood(mask, start, end, radius):
    before, after = max(0, start - radius), min(len(mask), end + radius)
    region = mask[before:after]
    if radius == 0 or not region.any():
        return mask[start:end]
    grown = ndi.binary_dilation(region, iterations=radius)
    return grown[start - before : end - before]


def _owners(tree, ids, coords, workers):
    d, idx = tree.query(coords, workers=workers, distance_upper_bound=7.5)
    return d, ids[idx]


def _remainder(out, mask, first):
    pending = mask & (out == 0)
    if pending.any():
        labels, count = ndi.label(pending, np.ones((3, 3, 3), dtype=bool))
        if first + count > np.iinfo(out.dtype).max:
            raise ValueError("too many components for the label type")
        out[pending] = labels[pending] + first


def rasterize(mask: np.ndarray, strands: list[Strand], *, mode="exact", workers=1, slab=12):
    """Return int32 labels. 0 is background. Unassigned foreground retains component IDs.

    exact uses only the supplied mask. envelope also assigns nearby voxels within
    a bounded neighborhood. components uses exactly the same mask as envelope,
    without strand IDs, as an ablation.
    """
    if mode not in {"exact", "envelope", "components"}:
        raise ValueError("unknown rasterization mode")
    if slab <= 0 or workers <= 0:
        raise ValueError("slab and worker count must be positive")
    if mask.ndim != 3 or mask.dtype.kind != "b" or min(mask.shape) == 0:
        raise ValueError("expected a nonempty 3D boolean mask")
    out = np.zeros(mask.shape, np.int32)
    if strands:
        tree, ids = _tree(strands)
        for start in range(0, len(mask), slab):
            end = min(len(mask), start + slab)
            active = _neighborhood(mask, start, end, 0 if mode == "exact" else 3)
            idx = np.argwhere(active)
            idx[:, 0] += start
            for offset in range(0, len(idx), 131072):
                p = idx[offset : offset + 131072]
                _d, vote = _owners(tree, ids, p, workers)
                out[tuple(p.T)] = vote
    _remainder(out, mask, len(strands))
    if mode == "components":
        return ndi.label(out > 0, np.ones((3, 3, 3), bool))[0]
    return out
