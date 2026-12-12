import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import wui_v1_draw as D
from firesim import wui_map as W


def test_every_map_class_has_one_stratum():
    assert sorted(c for v in D.COARSE.values() for c in v) == sorted(W.NAMES)


def test_allocation_keeps_the_floor_and_the_total():
    a = D.allocate([2_250_000, 235_000, 1_800_000, 246_000, 256_000, 295_000, 13_000, 17_800, 519_000])
    assert a.sum() == 300 and a.min() >= 20 and a[0] == a.max()


def test_draw_is_repeatable_inside_the_frame_and_unique():
    cls = np.random.default_rng(1).integers(1, 16, (200, 200)); fr = np.zeros(cls.shape, bool); fr[50:150] = True
    p = D.draw(cls, fr, np.random.default_rng(7007)); assert [x[:3] for x in p] == [x[:3] for x in D.draw(cls, fr, np.random.default_rng(7007))]
    assert len({x[1:3] for x in p}) == 300 and all(fr[r, c] and cls[r, c] in D.COARSE[k] for k, r, c, *_ in p)
