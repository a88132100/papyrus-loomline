"""Link 3-D strand fragments using local geometry. All coordinates are (z, y, x)."""

import itertools
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize


@dataclass(frozen=True)
class Settings:
    """Voxel units for a binary fiber mask sampled on an isotropic grid."""

    min_chain: int = 8
    tangent_samples: int = 18
    max_link: float = 28.0
    min_cos: float = 0.5
    max_cost: float = 17.0
    min_samples: int = 40
    blur: float = 0.9
    level: float = 0.37
    smoothing: float = 3.5
    step: float = 0.65
    extension: float = 7.0

    def __post_init__(self):
        for n in (self.min_chain, self.tangent_samples, self.min_samples):
            if not isinstance(n, int) or n < 4:
                raise ValueError("lengths must be integer sample counts >= 4")
        for val in (self.max_link, self.max_cost, self.smoothing, self.step):
            if not np.isfinite(val) or val <= 0:
                raise ValueError("link, cost, smoothing and step must be positive and finite")
        if not -1 <= self.min_cos <= 1 or not 0 <= self.extension < np.inf:
            raise ValueError("invalid turn or extension")
        if not 0 <= self.blur < np.inf or not 0 < self.level < 1:
            raise ValueError("invalid smoothing scale or occupancy level")


@dataclass(frozen=True)
class Strand:
    """An observed chain with a smoothed centreline and optional short tip guides."""

    points: np.ndarray
    guide: np.ndarray
    links: int
    longest_join: float


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _dot(a, b):
    return np.einsum("ij,ij->i", a, b)


def _chains(voxels, minimum):
    """Cut a 26-neighbor skeleton at branch voxels, then walk each open chain once."""
    if len(voxels) < minimum:
        return []
    edges = cKDTree(voxels).query_pairs(np.sqrt(3.01), output_type="ndarray")
    degree = np.bincount(edges.ravel(), minlength=len(voxels))
    keep = degree <= 2
    neighbors = [[] for _ in voxels]
    for i, j in edges[keep[edges].all(axis=1)].tolist():
        neighbors[i].append(j)
        neighbors[j].append(i)
    seen = bytearray(len(voxels))
    pieces = []
    for start, incident in enumerate(neighbors):
        if len(incident) != 1 or seen[start]:
            continue
        chain = [start]
        seen[start] = 1
        while True:
            nxt = next((i for i in neighbors[chain[-1]] if not seen[i]), None)
            if nxt is None:
                break
            seen[nxt] = 1
            chain.append(nxt)
        if len(chain) >= minimum:
            pieces.append(voxels[chain].astype(float))
    return pieces


def _joins(pieces, cfg):
    """Use each tip once. Reject backward joins, large lateral offsets and cycles."""
    if len(pieces) < 2:
        return {}
    ends = [x[: cfg.tangent_samples] for p in pieces for x in (p, p[::-1])]
    pos = np.array([x[0] for x in ends])
    tangent = _unit(np.array([x[:3].mean(0) - x[-3:].mean(0) for x in ends]))
    pairs = cKDTree(pos).query_pairs(cfg.max_link, output_type="ndarray")
    pairs = pairs[pairs[:, 0] // 2 != pairs[:, 1] // 2]
    a, b = pairs.T
    u, v = tangent[a], tangent[b]
    d = pos[b] - pos[a]
    length = np.linalg.norm(d, axis=1)
    turn = -_dot(u, v)
    forward = np.minimum(_dot(u, d), -_dot(v, d))

    def sideways(axis):
        return np.linalg.norm(d - axis * _dot(axis, d)[:, None], axis=1)

    offset = sideways(_unit(u - v))
    drift = (sideways(u) + sideways(v)) * 0.5
    # Favor two collinear tips facing each other over a nearby crossing.
    cost = 3 * (1 - turn) + 0.22 * length + offset + 0.45 * drift
    allow = (forward > -0.25) & (turn > cfg.min_cos) & (offset < 5 + 0.18 * length)
    allow &= cost < cfg.max_cost
    # Break geometric ties by row-major tip IDs, independent of tree iteration order.
    order = np.lexsort((b, a, cost))
    parent = list(range(len(pieces)))

    def root(n):
        while n != parent[n]:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    matched = {}
    for i, j in pairs[order[allow[order]]].tolist():
        if i in matched or j in matched:
            continue
        left, right = root(i // 2), root(j // 2)
        if left != right:
            parent[left] = right
            matched[i], matched[j] = j, i
    return matched


def _assemble(pieces, matched):
    seen = set()
    for head in range(len(pieces) * 2):
        if head in matched or head // 2 in seen:
            continue
        parts = []
        cur = head
        while cur is not None:
            seen.add(cur // 2)
            part = pieces[cur // 2]
            parts.append(part if cur % 2 == 0 else part[::-1])
            cur = matched.get(cur ^ 1)
        yield parts


def _fit(parts, cfg, shape):
    path = np.vstack(parts)
    gaps = [np.linalg.norm(q[0] - p[-1]) for p, q in itertools.pairwise(parts)]
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    pad = cfg.extension + 3 * cfg.smoothing
    k = min(len(path) - 1, 10)
    first = path[0] + pad * _unit(path[0] - path[k])
    last = path[-1] + pad * _unit(path[-1] - path[-1 - k])
    knots = np.r_[-pad, arc, arc[-1] + pad]
    padded = np.vstack([first, path, last])
    steps = max(1, int(np.ceil(arc[-1] / cfg.step)))
    step = arc[-1] / steps
    extra = int(np.floor(cfg.extension / step))
    samples = np.arange(-extra, steps + 1 + extra) * step
    guide = np.stack([np.interp(samples, knots, y) for y in padded.T], axis=1)
    guide = gaussian_filter1d(guide, cfg.smoothing / step, axis=0, mode="nearest")
    curve = guide[extra : extra + steps + 1]
    # Convolution near a face may involve the guide's extrapolated tip.
    # Keep exported samples inside the crop and never export the extensions.
    points = np.clip(curve, 0, np.array(shape) - 1)
    return Strand(points, guide, len(gaps), float(max(gaps, default=0.0)))


def trace(mask, cfg=Settings()):
    """Extract ordered open polylines from a 3-D boolean array. No labels or CT needed."""
    mask = np.asarray(mask)
    if mask.ndim != 3 or mask.dtype.kind != "b" or min(mask.shape) == 0:
        raise ValueError("expected a nonempty 3D boolean mask")
    if not mask.any():
        return []
    core = mask
    if cfg.blur:
        field = gaussian_filter(mask, cfg.blur, output=np.float32)
        core = field > cfg.level
        del field
    pts = np.argwhere(skeletonize(core, method="lee"))
    pieces = _chains(pts, cfg.min_chain)
    matches = _joins(pieces, cfg)
    return [
        _fit(parts, cfg, mask.shape)
        for parts in _assemble(pieces, matches)
        if sum(map(len, parts)) >= cfg.min_samples
    ]
