"""EXP-2026-025: CS1 (crown-fire shape) and AS (shrubland rate) options; defaults stay M5."""
import math

import numpy as np

from firesim.landscape import anderson15, fields

M = (0.08, 0.09, 0.10, 0.9, 1.2)


def _scene():
    rng = np.random.default_rng(3)
    fuel = rng.choice([148, 105, 149, 144, 186], (20, 20))
    can = rng.random((20, 20)) < 0.7
    z = lambda v: np.where(can, v, 0.0)
    return fuel, z(0.45), z(11.0), z(1.5), z(0.09)


def test_defaults_bit_identical():
    fu, cc, ch, cbh, cbd = _scene()
    for cr in ("r91", "cruz05"):
        a = fields(fu, M, 3.0, 0.7, 0.0, 0.0, cc, ch, cbh, cbd, crown_rate=cr)
        b = fields(fu, M, 3.0, 0.7, 0.0, 0.0, cc, ch, cbh, cbd, crown_rate=cr, crown_lb="surface", shrub_rate=None)
        for k in a:
            assert np.array_equal(a[k], b[k]), k


def test_cs1_changes_only_lb_in_torching_cells():
    fu, cc, ch, cbh, cbd = _scene()
    a = fields(fu, M, 3.0, 0.7, 0.0, 0.0, cc, ch, cbh, cbd, crown_rate="cruz05")
    b = fields(fu, M, 3.0, 0.7, 0.0, 0.0, cc, ch, cbh, cbd, crown_rate="cruz05", crown_lb="r91c")
    for k in a:
        if k != "lb":
            assert np.array_equal(a[k], b[k]), k
    torch = a["kind"] >= 2
    assert torch.any() and (~torch).any()
    assert np.array_equal(a["lb"][~torch], b["lb"][~torch])
    want = np.maximum(a["lb"], 1.0 + 0.125 * 3.0 / 0.44704)
    assert np.allclose(b["lb"][torch], want[torch])


def test_anderson15_hand_value():
    # SH8 depth 3 ft, U10 18 km/h (20-ft wind 18 / 3.6 / 1.15), open shrub w_f 0.67, M_d 8 %
    r = float(anderson15(18.0 / 3.6 / 1.15, 0.08, 3.0 * 0.3048, False))
    assert abs(r - 29.15) < 0.05
    hand = 5.6715 * (0.67 * 18.0) ** 0.9102 * (0.9144) ** 0.2227 * math.exp(-0.0762 * 8)
    assert abs(r - hand) < 1e-3
    # low-wind branch is continuous at U10 = 5 km/h
    lo = float(anderson15(4.9999 / 3.6 / 1.15, 0.08, 0.9144, True)); hi = float(anderson15(5.0001 / 3.6 / 1.15, 0.08, 0.9144, True))
    assert abs(lo - hi) < 1e-2


def test_as_only_shrub_cells_and_never_below_shrub_rate():
    fu, cc, ch, cbh, cbd = _scene()
    a = fields(fu, M, 3.0, 0.7, 0.0, 0.0, cc, ch, cbh, cbd)
    b = fields(fu, M, 3.0, 0.7, 0.0, 0.0, cc, ch, cbh, cbd, shrub_rate="anderson15")
    shrub = np.isin(fu, range(141, 150))
    assert np.array_equal(a["rate"][~shrub], b["rate"][~shrub])
    assert (b["rate"][shrub] >= b["rate_surface"][shrub] - 1e-12).all()
    assert (b["rate_surface"][shrub] > a["rate_surface"][shrub]).all()
