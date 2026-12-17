"""Where a fire's area came from, read off its arrival-time grid alone (EXP-2026-037, 17 Dec 2026).

Analysis only: nothing here feeds back into the model.

Origins. In a level-set arrival grid every cell is reached first from its neighbour with the lowest arrival time, so
following the steepest descent from any burned cell ends at a root: a cell with no earlier neighbour. A root at time 0
is the start outline (or an ignition point); a root at t > 0 can only be a spot ignition, because a front that crosses
continuous ground never makes a local minimum. Each cell's root is its origin, so "spot-started area" is the area that
some ember-lit spot reached before the main front did. Ties (equal arrival) are broken by cell index, so a flat patch
collapses into one root instead of many.

Direction. Where the front was moving in each cell = the gradient of arrival time (it points down-front). Its angle to
the model's own head-fire heading for that hour sorts each cell into head (< 45 deg), flank (45-135 deg) and back
(> 135 deg).

`tests/test_growth_split.py` and `sandbox/growth_split_planted.py` check both reads against planted answers.
"""
from __future__ import annotations

import numpy as np

_NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def origins(arr, t_end=None):
    """Root index (flat) of every burned cell; -1 where unburned. arr: arrival minutes, inf/nan = not burned.

    Returns (root, is_root): root[i] is the flat index of the root cell i descends to."""
    a = np.asarray(arr, np.float64).copy()
    a[~np.isfinite(a)] = np.inf
    if t_end is not None:
        a[a > t_end] = np.inf
    ny, nx = a.shape
    n = ny * nx
    idx = np.arange(n).reshape(ny, nx)
    best_a = a.copy(); best_i = idx.copy()
    pad_a = np.pad(a, 1, constant_values=np.inf); pad_i = np.pad(idx, 1, constant_values=-1)
    for dy, dx in _NB:
        na = pad_a[1 + dy:1 + dy + ny, 1 + dx:1 + dx + nx]; ni = pad_i[1 + dy:1 + dy + ny, 1 + dx:1 + dx + nx]
        better = (na < best_a) | ((na == best_a) & (ni >= 0) & (ni < best_i) & np.isfinite(na))
        best_a = np.where(better, na, best_a); best_i = np.where(better, ni, best_i)
    parent = best_i.ravel().copy()
    burned = np.isfinite(a.ravel())
    parent[~burned] = -1
    # pointer jumping: root = parent of parent ... until it stops moving
    root = parent.copy()
    for _ in range(64):
        nxt = np.where(root >= 0, root[np.maximum(root, 0)], -1)
        if np.array_equal(nxt, root):
            break
        root = nxt
    is_root = burned & (parent == np.arange(n))
    return root.reshape(ny, nx), is_root.reshape(ny, nx)


def spread_angle(arr, heading_of_cell):
    """Angle (deg, 0-180) between the local spread direction (gradient of arrival) and the heading in each cell.

    heading_of_cell: (ny, nx) solver angle (rad, 0 = +col, counter-clockwise toward +row). nan where undefined."""
    a = np.asarray(arr, np.float64).copy()
    a[~np.isfinite(a)] = np.nan
    gy, gx = np.gradient(a)                                    # d/drow, d/dcol; nan next to unburned cells
    # one-sided fallback where the central difference touched an unburned cell
    for g, ax in ((gx, 1), (gy, 0)):
        fwd = np.diff(a, axis=ax, append=np.nan); bwd = np.diff(a, axis=ax, prepend=np.nan)
        m = ~np.isfinite(g)
        g[m] = np.where(np.isfinite(fwd[m]), fwd[m], bwd[m])
    ang = np.arctan2(gy, gx)
    d = np.degrees(np.abs((ang - heading_of_cell + np.pi) % (2 * np.pi) - np.pi))
    d[~np.isfinite(a) | ~np.isfinite(gx) | ~np.isfinite(gy) | ((gx == 0) & (gy == 0))] = np.nan
    return d


def direction_class(angle_deg):
    """0 head (< 45), 1 flank (45-135), 2 back (> 135), -1 undefined."""
    c = np.full(angle_deg.shape, -1, np.int8)
    ok = np.isfinite(angle_deg)
    c[ok & (angle_deg < 45)] = 0
    c[ok & (angle_deg >= 45) & (angle_deg <= 135)] = 1
    c[ok & (angle_deg > 135)] = 2
    return c


def root_distance(arr, is_root, cell, hours, step_min=10.0):
    """Distance (m) from each spot root to the area already burned at the start of the `step_min` window it lit in
    (nan for t=0 roots). It overstates the jump by at most one window of front travel."""
    from scipy.ndimage import distance_transform_edt
    a = np.where(np.isfinite(arr), arr, np.inf)
    rr, cc = np.nonzero(is_root)
    t = a[rr, cc]
    dist = np.full(len(rr), np.nan)
    for w in range(int(hours * 60.0 / step_min) + 1):
        k = (t > 0) & (t >= w * step_min) & (t < (w + 1) * step_min)
        if not k.any():
            continue
        burned = a <= w * step_min
        if not burned.any():
            continue
        d = distance_transform_edt(~burned) * cell
        dist[k] = d[rr[k], cc[k]]
    return rr, cc, t, dist
