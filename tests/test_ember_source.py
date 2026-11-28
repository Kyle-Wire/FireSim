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
