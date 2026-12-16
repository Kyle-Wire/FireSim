import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import wui_v1b_draw as D
from firesim import wui_map as W


def test_quotas_parts_and_repeatability():
    g = np.random.default_rng(2); cls = g.integers(1, 16, (300, 300)); fr = np.ones(cls.shape, bool); fr[:20] = False; strip = np.zeros(cls.shape, bool); strip[:, 100:110] = True; built = np.zeros(cls.shape, bool); built[:, 200:] = True
    p = D.draw(cls, fr, strip, built, np.random.default_rng(7008)); assert p == D.draw(cls, fr, strip, built, np.random.default_rng(7008))
    assert len(p) == 390 and len({x[1:3] for x in p}) == 390 and all(fr[r, c] for _, r, c, *_ in p)
    s = [x for x in p if x[0] == "strip"]; b = [x for x in p if x[0] == "built-up"]; assert len(s) == 60 and len(b) == 150 and all(strip[r, c] for _, r, c, *_ in s)
    assert all(built[r, c] and not strip[r, c] and cls[r, c] in (W.T1, W.T2, W.T3, W.A2, W.S1, W.S2) for _, r, c, *_ in b)
    assert all(not strip[r, c] for k, r, c, *_ in p if k.startswith("rest"))
    assert sum({x[0]: x[3] for x in p}.values()) == fr.sum()                                 # the parts add up to the frame, so the weights do


def test_floors_hold_and_the_rest_follows_area():
    a = D.allocate([200, 3000, 100], [5, 5, 5], 45); assert a.sum() == 45 and a.min() >= 5 and a[1] == a.max()
    assert sum(D.FLOOR.values()) == 145 and set(D.FLOOR) == set(D.COARSE)
