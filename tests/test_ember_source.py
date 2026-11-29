"""Protocol A27: the ember source tied to the fuel consumed (Thompson et al. 2022, Fire Technol. 58: 1617-1638)."""
import numpy as np
import pytest

from firesim.embers import Spot
from firesim.landscape import fields

M = (0.04, 0.05, 0.06, 0.3, 0.6)


def cell(crown_rate, u10, cbd=0.15, fuel=165, cbh=1.0):
    return fields(np.array([[fuel]]), M, u10 / 1.15, 0.0, 0.0, 0.0, canopy_cover=0.6, canopy_height=15.0, cbh=cbh,
                  cbd=cbd, crown=True, crown_rate=crown_rate)


@pytest.mark.parametrize("cr", ["r91", "cruz05", "cruz05c"])
def test_crown_cell_scales_by_surface_rate(cr):
    F = cell(cr, 20.0)
    assert F["kind"][0, 0] >= 2
    want = F["fli"][0, 0] * F["rate_surface"][0, 0] / F["rate"][0, 0]
    assert F["fli_ember"][0, 0] == pytest.approx(want, rel=1e-6)
    assert F["fli_ember"][0, 0] <= F["fli"][0, 0] + 1e-9


def test_surface_cell_unchanged():
    F = cell("cruz05c", 2.0, cbh=30.0)                     # canopy too high to torch
    assert F["kind"][0, 0] == 1 and F["fli_ember"][0, 0] == F["fli"][0, 0]
    G = fields(np.array([[102]]), M, 5.0, 0.0, 0.0, 0.0)   # grass, no canopy
    assert G["fli_ember"][0, 0] == G["fli"][0, 0]


def test_spot_counts_from_fli_n_distance_from_fli():
    sh = (40, 40); b = np.ones(sh, bool); arr = np.full(sh, np.inf); arr[20, 5] = 0.0
    r, c = np.array([20]), np.array([5])
    hi, lo = np.full(sh, 50000.0), np.full(sh, 5000.0)
    n = {}
    for name, kw in [("fli", {}), ("fuel", dict(fli_n=lo))]:
        sp = Spot(30.0, hi, np.full(sh, 10.0), np.zeros(sh), b, seed=3, gen=1e-3, **kw)
        sp(0.0, 1.0, arr, None, r, c); n[name] = sp.n_thrown
    lam = 1e-3 * 30.0 ** 2
    assert abs(n["fli"] - lam * 50) < 6 * np.sqrt(lam * 50) and abs(n["fuel"] - lam * 5) < 6 * np.sqrt(lam * 5)


def test_e2_heat_per_area_has_no_rate():
    for u in (12.0, 20.0, 30.0):
        F = cell("cruz05c", u)
        assert F["hpa_ember"][0, 0] * F["rate"][0, 0] / 60.0 == pytest.approx(F["fli"][0, 0], rel=1e-6)
        assert F["hpa_ember"][0, 0] * F["rate_surface"][0, 0] / 60.0 == pytest.approx(F["fli_ember"][0, 0], rel=1e-6)
    a, b = cell("r91", 12.0, fuel=165), cell("r91", 30.0, fuel=165)
    if a["kind"][0, 0] == b["kind"][0, 0] == 3:          # both fully crowned: same fuel burned, so the same E2 count however fast
        assert a["hpa_ember"][0, 0] == pytest.approx(b["hpa_ember"][0, 0], rel=1e-6)


def test_e2_count_independent_of_rate_and_equals_e1_at_r_ref():
    F = cell("cruz05c", 20.0); r_ref = float(F["rate_surface"][0, 0])
    sh = (40, 40); b = np.ones(sh, bool); arr = np.full(sh, np.inf); arr[20, 5] = 0.0; r, c = np.array([20]), np.array([5])
    e1 = np.full(sh, F["fli_ember"][0, 0]); e2 = np.full(sh, F["hpa_ember"][0, 0] * r_ref / 60.0)
    assert np.allclose(e1, e2)
    n = []
    for fli in (np.full(sh, 3000.0), np.full(sh, 90000.0)):            # two spread rates, same fuel: same count
        sp = Spot(30.0, fli, np.full(sh, 10.0), np.zeros(sh), b, seed=7, gen=1e-3, fli_n=e2, gate_fli=True)
        sp(0.0, 1.0, arr, None, r, c); n.append(sp.n_thrown)
    assert n[0] == n[1]
    sp = Spot(30.0, np.full(sh, 400.0), np.full(sh, 10.0), np.zeros(sh), b, seed=7, gen=1e-3, fli_n=e2, gate_fli=True)
    sp(0.0, 1.0, arr, None, r, c); assert sp.n_thrown == 0                # gate on the actual intensity


def test_e3_switch_at_cut():
    from firesim.embers import switch_at
    sh = (40, 40); b = np.ones(sh, bool); r, c = np.array([20]), np.array([5])
    fli = lambda s: np.full(sh, 50000.0); fe = lambda s: np.full(sh, 5000.0)
    f = switch_at(6, fli, fe)
    assert f(0)[0, 0] == 50000.0 and f(5)[0, 0] == 50000.0 and f(6)[0, 0] == 5000.0 and f(20)[0, 0] == 5000.0
    counts = {}
    for name, t0, fn in [("e3_before", 5 * 60.0, f), ("e0_before", 5 * 60.0, None), ("e3_after", 7 * 60.0, f), ("e1_after", 7 * 60.0, fe)]:
        arr = np.full(sh, np.inf); arr[20, 5] = t0
        sp = Spot(30.0, fli, np.full(sh, 10.0), np.zeros(sh), b, seed=11, gen=1e-3, **({} if fn is None else dict(fli_n=fn)))
        sp(t0, t0 + 1.0, arr, None, r, c); counts[name] = sp.n_thrown
    assert counts["e3_before"] == counts["e0_before"] and counts["e3_after"] == counts["e1_after"]
