"""Rank centreline proposals using observed support and nearby competition."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

from .trace import Strand, _dot, _unit


def resample(line, pitch=2.0):
    """Uniform sampling, retaining the exact endpoints of a non-degenerate line."""
    arc = np.r_[0, np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()]
    if arc[-1] == 0 or pitch <= 0:
        raise ValueError("resampling needs positive length and pitch")
    knots = np.linspace(0, arc[-1], max(1, int(np.ceil(arc[-1] / pitch))) + 1)
    return np.column_stack([np.interp(knots, arc, v) for v in line.T])


@dataclass(frozen=True)
class Review:
    label: int
    length: float
    support: float
    interior: float
    longest_absence: float
    crowding: float
    turn_deg: float
    links: int
    longest_join: float
    shortlist: bool


def _longest_absence(line, present):
    arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    if not np.any(present):
        return float(arc[-1])
    missing = np.flatnonzero(~present)
    if not len(missing):
        return 0.0
    # Assign each section of the polyline to the nearest of its two sampled ends.
    cells = np.r_[0.0, (arc[1:] + arc[:-1]) / 2, arc[-1]]
    runs = np.split(missing, np.flatnonzero(np.diff(missing) > 1) + 1)
    return max(float(cells[g[-1] + 1] - cells[g[0]]) for g in runs)


def _turn(line):
    hop = min(5, (len(line) - 1) // 2)
    if not hop:
        return 180.0
    tangent = _unit(line[hop:] - line[:-hop])
    dots = _dot(tangent[hop:], tangent[:-hop])
    return float(np.rad2deg(np.arccos(np.clip(dots.min(), -1, 1))))


def review(mask: np.ndarray, strands: list[Strand]) -> list[Review]:
    """Report one row per predicted line. No use of the reference annotation."""
    if not strands:
        return []
    lines = [resample(t.points) for t in strands]
    ids = np.repeat(np.arange(1, len(lines) + 1), [len(x) for x in lines])
    points = np.vstack(lines)
    crowd = np.zeros(len(points), dtype=bool)
    a, b = cKDTree(points).query_pairs(6, output_type="ndarray").T
    other = ids[a] != ids[b]
    crowd[a[other]] = True
    crowd[b[other]] = True
    # Sample directly at the predicted line. Avoid a dense float distance field.
    hood = np.indices((3, 3, 3)).reshape(3, -1).T - 1
    limit = np.asarray(mask.shape) - 1
    first = 0
    rows = []
    for n, (t, points) in enumerate(zip(strands, lines, strict=True), start=1):
        length = float(np.linalg.norm(np.diff(t.points, axis=0), axis=1).sum())
        indices = np.rint(t.points).astype(int)
        present = mask[tuple(indices.T)]
        fraction = float(present.mean())
        neighborhoods = np.clip(indices[:, None, :] + hood[None, :, :], 0, limit)
        interior = float(mask[tuple(np.moveaxis(neighborhoods, -1, 0))].all(axis=1).mean())
        gap = _longest_absence(t.points, present)
        near = float(crowd[first : first + len(points)].mean())
        first += len(points)
        angle = _turn(points)
        # A review queue, not a probability or an assertion of thread identity.
        shortlist = (
            length >= 64
            and interior >= 0.95
            and gap <= 1.5
            and angle <= 50
            and near <= 0.04
            and t.longest_join <= 10
        )
        rows.append(
            Review(
                n,
                length,
                fraction,
                interior,
                gap,
                near,
                angle,
                t.links,
                t.longest_join,
                bool(shortlist),
            )
        )
    return rows
