import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import wui_marshall_draw as D
from firesim import wui_map as W


def test_parts_quotas_and_repeatability():
    g = np.random.default_rng(2); cls = g.integers(1, 16, (300, 300)); fr = np.ones(cls.shape, bool); fr[:20] = False; built = np.zeros(cls.shape, bool); built[:, 200:] = True; edge = np.zeros(cls.shape, bool); edge[:, 190:200] = True
    p = D.draw(cls, fr, built, edge, np.random.default_rng(7010)); assert p == D.draw(cls, fr, built, edge, np.random.default_rng(7010)) and len(p) == 390 and len({x[1:3] for x in p}) == 390
    n = lambda s: [x for x in p if x[0] == s]; assert len(n("built-up")) == 150 and len(n("edge")) == 60 and all(fr[r, c] for _, r, c, *_ in p)
    assert all(built[r, c] for _, r, c, *_ in n("built-up")) and all(edge[r, c] for _, r, c, *_ in n("edge")) and all(not built[r, c] and not edge[r, c] for k, r, c, *_ in p if k.startswith("rest"))
    assert sum({x[0]: x[3] for x in p}.values()) == fr.sum() and sorted(c for v in D.COARSE.values() for c in v) == list(range(1, 16))


def test_floors_and_classes_that_are_too_small():
    a = D.allocate([9000, 400, 90000, 30, 12, 3, 0, 500], list(D.FLOOR.values()), 180); assert a.sum() == 180 and a[4] == 12 and a[5] == 3 and a[6] == 0 and a[1] >= 25 and a[2] == a.max() and a[3] <= 30
    assert W.A1 in D.COARSE["grass/turf"]
