"""firesim/winddown.py: off is identity, flat terrain is unchanged, the adjusted wind conserves mass, warm start agrees."""
import numpy as np

from firesim import winddown as W


def _bump(n=48, cell=100.0, h=200.0):
    c = (np.arange(n) - n / 2) * cell
    X, Y = np.meshgrid(c, c)
    return h * np.exp(-(X ** 2 + (Y / 2) ** 2) / (2 * 600.0 ** 2))


def test_off_is_identity():
    u = np.ones((5, 6)); v = np.zeros((5, 6))
    a, b = W.downscale(np.zeros((5, 6)), 30.0, u, v, method="off")
    assert a is u and b is v


def test_flat_unchanged():
    u = np.full((40, 50), 6.0); v = np.full((40, 50), -2.0)
    a, b = W.masscons(np.zeros((40, 50)), 100.0, u, v)
    assert np.array_equal(a, u) and np.array_equal(b, v)


def test_mass_and_speedup():
    z = _bump(); u = np.full(z.shape, 8.0); v = np.zeros(z.shape)
    a, b, info = W.masscons(z, 100.0, u, v, return_info=True)
    assert info["div_rel"] <= 1e-6
    n = z.shape[0] // 2
    assert np.hypot(a, b)[n, n] > 8.0 * 1.1            # crest faster than the inflow


def test_warm_start_and_block_solve():
    z = _bump(); u = np.full(z.shape, 8.0); v = np.full(z.shape, 1.0)
    a, b, i1 = W.masscons(z, 100.0, u, v, return_info=True)
    a2, b2, i2 = W.masscons(z, 100.0, u, v, mu0=i1["mu"], return_info=True)
    assert i2["iters"] == 0 and np.allclose(a, a2) and np.allclose(b, b2)
    a3, b3 = W.masscons(np.kron(z, np.ones((3, 3))), 33.333333, np.kron(u, np.ones((3, 3))), np.kron(v, np.ones((3, 3))), solve_cell=100.0)
    assert a3.shape == (z.shape[0] * 3, z.shape[1] * 3) and np.isfinite(a3).all()


def test_micromet_runs():
    z = _bump(); u = np.full(z.shape, 8.0); v = np.zeros(z.shape)
    a, b = W.micromet(z, 100.0, u, v)
    n = z.shape[0] // 2
    assert np.hypot(a, b)[n, n] > 8.0
