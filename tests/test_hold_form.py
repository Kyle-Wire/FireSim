"""EXP-2026-024: the held-flank form H2f. form="cell" stays M5's H2; a held cell under "flank" spreads as a pure head."""
import inspect

import numpy as np

from firesim import real
from firesim.levelset import arrival, ellipse_abc


def test_flank_ellipse_is_a_pure_head():
    a, b, c = ellipse_abc(np.array([10.0]), np.array([real.HOLD_FLANK_LB]))
    assert abs(a[0] + c[0] - 10.0) < 1e-9          # head rate kept
    assert b[0] < 1e-4                             # no breadth
    assert abs(c[0] - a[0]) < 1e-5                  # back rate c - a = 0


def test_default_hold_form_is_cell():
    sig = inspect.signature(real.Fire.use_hold)
    assert sig.parameters["form"].default == "cell"


def test_flank_cells_carry_the_head_only():
    n, cell = 81, 10.0
    R = np.full((n, n), 5.0); H = np.zeros((n, n)); L = np.full((n, n), real.HOLD_FLANK_LB)
    arr, _ = arrival(R, H, L, cell, [(40, 40, 0.0, 15.0)], 60.0)
    b = np.isfinite(arr)
    rows, cols = np.nonzero(b)
    assert cols.max() - 40 >= 25                   # the head ran east about 300 m in an hour
    assert 40 - cols.min() <= 3                    # nothing went back
    assert rows.max() - rows.min() <= 8            # and it stayed narrow
