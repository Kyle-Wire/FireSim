"""EXP-2026-037: growth_split reads planted spots and directions (small, fast versions of sandbox/growth_split_planted.py)."""
import numpy as np

from firesim.growth_split import direction_class, origins, spread_angle
from firesim.levelset import arrival

N, CELL = 120, 30.0


def _run(ign, lb=2.5, heading=0.0, t=120.0):
    a, _ = arrival(np.full((N, N), 8.0), np.full((N, N), heading), np.full((N, N), lb), CELL, ign, t)
    return np.where(np.isfinite(a) & (a <= t), a, np.inf)


def test_spot_basin_matches_truth():
    main = [(60, 20, 0.0, 60.0)]; spots = [(60, 70, 30.0, 30.0), (30, 50, 45.0, 30.0)]
    both, m, s = _run(main + spots), _run(main), _run(spots)
    truth = np.isfinite(both) & (s < m)
    root, _ = origins(both)
    pred = np.isfinite(both) & (np.where(root >= 0, both.ravel()[np.maximum(root, 0)], np.nan) > 0)
    assert (truth & pred).sum() / (truth | pred).sum() > 0.95
    rm, _ = origins(m)
    assert not (np.isfinite(m) & (np.where(rm >= 0, m.ravel()[np.maximum(rm, 0)], np.nan) > 0)).any()


def test_head_is_on_heading_side():
    for hd, ign in ((0.0, (60, 20)), (np.pi / 2, (20, 60))):
        e = _run([(ign[0], ign[1], 0.0, 60.0)], lb=4.0, heading=hd)
        c = direction_class(spread_angle(e, np.full((N, N), hd)))
        yy, xx = np.mgrid[:N, :N]
        along = (xx - ign[1]) * np.cos(hd) + (yy - ign[0]) * np.sin(hd)
        assert along[c == 0].mean() > 0 > along[c == 2].mean()
