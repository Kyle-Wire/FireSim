"""Town fuel map rules (firesim/wui_map.py) on tiny made-up tiles: each has one answer fixed by hand."""
import os, re
import numpy as np
import pytest
import firesim.wui_map as W


def cells(n=1, **k):
    d = dict(roof=0., paved=0., water=0., cc4=0., shrub=0., shrub_top=0., herb=0., h95=0.3, n_first=500, green=False, ndmi=-0.1, crop=0, d_stream=500., tcc=0., naip_ndvi=0.1, naip_bare=0.,
             bare_cut=0.0, landfire=91)
    d.update(k); return {q: (v if q == "bare_cut" else np.full((1, n), v)) for q, v in d.items()}


@pytest.mark.parametrize("k,cls,code", [
    (dict(), W.T2, 102), (dict(h95=0.1), W.T2, 101), (dict(green=True), W.T1, 101), (dict(herb=0.4), W.T3, 104),
    (dict(shrub=0.3, h95=1.0), W.S1, 165), (dict(shrub=0.3, h95=2.0), W.S1, 165), (dict(shrub=0.3, h95=2.0, d_stream=40.), W.S2, 147),
    (dict(shrub=0.3, cc4=0.5, d_stream=40.), W.S3, 165), (dict(cc4=0.5), W.S4, 161), (dict(shrub_top=0.35, h95=2.0), W.S1, 165),
    (dict(crop=176), W.A2, 102), (dict(crop=37, green=True), W.A2, 101), (dict(crop=77, cc4=0.6, green=True), W.A1, 101),
    (dict(crop=176, shrub=0.3, d_stream=40.), W.S2, 147), (dict(crop=77, shrub=0.3, d_stream=40.), W.S2, 147),        # crops do not erase the creek thicket
    (dict(roof=0.6, cc4=0.9), W.ROOF, 91), (dict(paved=0.5), W.PAVED, 91), (dict(water=1.), W.WATER, 98),
    (dict(n_first=0, landfire=165), W.KEPT, 165), (dict(n_first=0), W.YARD, 102), (dict(n_first=0, naip_ndvi=-0.2), W.YARD, 91), (dict(n_first=0, tcc=0.6), W.S4, 161)])
def test_rule_table(k, cls, code):
    c, f, _, _, _ = W.classify(cells(**k)); assert (int(c[0, 0]), int(f[0, 0])) == (cls, code)


def test_flags_and_veg_frac():
    g = lambda **k: [a[0, 0] for a in W.classify(cells(**k))[2:4]]
    fl, vf = g(roof=0.25, paved=0.15); assert fl & W.MIXED and abs(vf - 0.6) < 1e-6
    assert not g(shrub=0.4, d_stream=30., green=True, ndmi=0.2)[0] & W.GREEN                # a green thicket with a dry interior still burns
    assert g(shrub=0.4, d_stream=30., green=True, ndmi=0.35)[0] & W.GREEN
    assert g(n_first=0)[0] & W.NO_LIDAR and g(cc4=0.6, naip_bare=0.9)[0] & W.LIDAR_STALE and not g(roof=0.8, cc4=0.6, naip_bare=0.9)[0] & W.LIDAR_STALE


def test_amendment_green_trees_only_on_developed_land():
    f = lambda **k: [int(a[0, 0]) for a in W.classify(cells(cc4=0.8, green=True, **k))[:3]]
    assert f(developed=True) == [W.S4, 161, W.GREEN] == f()                                  # without the mask: the spec as written
    assert f(developed=False, landfire=186) == [W.FOREST, 186, 0] and f(developed=False, landfire=102) == [W.FOREST, 161, 0]
    assert f(developed=False, shrub=0.4, d_stream=30.)[:2] == [W.S3, 165]


def test_amendment_2_open_space_needs_a_building():
    n = np.array([21, 21, 22, 24, 42, 42]); b = np.array([False, True, False, False, False, True])
    assert W.developed(n, b).tolist() == [False, True, True, True, False, True]


def test_amendment_3_r1_tcc_makes_a_tree():
    f = lambda a=("R1",), **k: [int(x[0, 0]) for x in W.classify(cells(tcc=0.4, **k), a)[:2]]
    assert f() == [W.S4, 161] and f(shrub=0.3) == [W.S3, 165] and f(a=()) == [W.T2, 102] and f(a=(), shrub=0.3, h95=2.0) == [W.S1, 145]
    assert f(roof=0.6) == [W.ROOF, 91]
    assert int(W.classify(cells(tcc=0.39))[0][0, 0]) == W.T2


def test_amendment_3_r2_orchard_needs_woody_cover():
    f = lambda a=("R2",), **k: int(W.classify(cells(crop=77, **k), a)[0][0, 0])
    assert f() == W.T2 and f(green=True) == W.T1 and f(a=()) == W.A1 and f(n_first=0, landfire=165) == W.KEPT
    assert [f(**{k: 0.1}) for k in ("shrub_top", "cc4", "tcc")] == [W.A1] * 3 and f(shrub_top=0.09) == W.T2


def test_amendment_3_r3_no_curing_term_on_developed_grass_and_shrub():
    f = lambda a=("R3",), **k: [int(x[0, 0]) for x in W.classify(cells(**{**dict(ndvi=0.45, ndmi=0.0), **k}), a)[:3]]
    assert f() == [W.T1, 101, W.GREEN] and f(a=()) == [W.T2, 102, 0] and f(developed=False) == [W.T2, 102, 0] and f(ndmi=-0.01)[0] == W.T2 and f(ndvi=0.39)[0] == W.T2
    assert f(crop=176) == [W.A2, 101, W.GREEN] and f(shrub=0.3)[2] == W.GREEN and f(shrub=0.3, d_stream=30.)[2] == 0 and f(shrub=0.3, d_stream=30., ndmi=0.3)[2] == W.GREEN
    assert f(cc4=0.5) == [W.S4, 161, 0] and f(crop=77, cc4=0.2) == [W.A1, 102, 0]             # trees and orchards keep the old test
    assert f(ndvi=np.nan)[2] == 0 and f(developed=False, green=True)[2] == W.GREEN


def test_woody_fallback_changes_only_the_fuel_of_s1():
    f = lambda a, **k: [int(x[0, 0]) for x in W.classify(cells(shrub=0.3, h95=2.0, **k), a)[:3]]
    A = ("R1", "R2", "R3"); assert f(A) == [W.S1, 145, 0] and f(A + ("WOODY",)) == [W.S1, 165, 0]
    assert f(A + ("WOODY",), d_stream=30.) == f(A, d_stream=30.) == [W.S2, 147, 0] and f(A + ("WOODY",), ndvi=0.5, ndmi=0.1)[2] == W.GREEN


def test_green_needs_all_three():
    f = lambda v, w, p: bool(W.green_flag(np.array([v]), np.array([w]), np.array([p]))[0][0])
    assert f(0.6, 0.2, 0.65); assert not f(0.6, -0.1, 0.65); assert not f(0.42, 0.1, 0.9); assert not f(0.35, 0.1, 0.36); assert not f(np.nan, 0.1, 0.6)


def test_paved_keeps_the_nlcd_total_and_prefers_bare_cells():
    roof = np.zeros((3, 3)); roof[0, 0] = 1.0; bare = np.zeros((3, 3)); bare[1] = 1.0
    p = W.share_paved(np.array([[4 / 9]]), roof, bare); assert np.isclose(p.sum(), 3.0) and np.allclose(p[1], 1.0) and p[0, 0] == 0
    p = W.share_paved(np.array([[8 / 9]]), roof, bare); assert np.isclose(p.sum(), 7.0) and p[0, 0] == 0 and p.max() <= 1 + 1e-9
    assert W.share_paved(np.array([[0.05]]), roof, bare).sum() == 0                        # roofs already explain it


def test_h2_fills_low_ndvi_cells_whole_and_keeps_the_30m_total():
    v = np.arange(9.).reshape(3, 3)[::-1]; no = np.zeros((3, 3)); p = W.place_paved(np.array([[3.5 / 9]]), no, v, no)
    assert np.allclose(p[2], 1) and np.isclose(p[1, 0], 0.5) and np.isclose(p.sum(), 3.5)                # lowest NDVI is the south row here
    v[2, 0] = np.nan; p = W.place_paved(np.array([[3.5 / 9]]), no, v, no); assert p[2, 0] == 0 and np.isclose(p.sum(), 3.5)   # no NAIP: last
    r = np.random.default_rng(4); imp = r.random((40, 50)); roof = np.clip(r.random((120, 150)) * 1.5 - 0.6, 0, 1); road = np.where(r.random((120, 150)) < 0.2, r.random((120, 150)), 0); nd = r.normal(size=(120, 150))
    p = W.place_paved(imp, roof, nd, road); nine = lambda a: W.block_mean(a, 3) * 9; rd = nine(np.minimum(road, 1 - roof)); want = np.clip(imp * 9 - nine(roof), 0, None)
    assert np.allclose(nine(p), np.maximum(want, rd)) and (p >= np.minimum(road, 1 - roof) - 1e-9).all() and (p + roof <= 1 + 1e-9).all()


def test_h2_roads_are_always_paved():
    road = np.zeros((3, 3)); road[:, 1] = 0.9; nd = np.full((3, 3), -0.5); nd[:, 1] = 0.9; no = np.zeros((3, 3))
    p = W.place_paved(np.array([[0.0]]), no, nd, road); assert np.allclose(p, road)                       # green tree crowns over it, NLCD sees nothing
    assert (W.classify(cells(3, paved=0.9, cc4=0.9, green=True))[0] == W.PAVED).all()
    p = W.place_paved(np.array([[0.5]]), no, nd, road); assert np.isclose(p.sum(), 4.5) and np.allclose(p[:, 1], 0.9) and np.isclose(p[0, 0], 1)
    roof = no.copy(); roof[0, 1] = 1; assert W.place_paved(np.array([[0.0]]), roof, nd, road)[0, 1] == 0    # never more than the cell holds


def test_h1_roof_and_pavement_add_up():
    A = ("R1", "R2", "R3", "WOODY"); f = lambda a=A + ("H1",), **k: [int(x[0, 0]) for x in W.classify(cells(**k), a)[:2]]
    assert f(roof=0.2, paved=0.3) == [W.PAVED, 91] and f(roof=0.3, paved=0.2) == [W.ROOF, 91] and f(roof=0.25, paved=0.25) == [W.ROOF, 91]
    assert f(a=A, roof=0.2, paved=0.3) == [W.T2, 102] and f(roof=0.2, paved=0.29) == [W.T2, 102] and f(roof=0.4, paved=0.6, water=1.) == [W.WATER, 98]


def test_amendment_5_undoes_h1_and_only_adds_a_flag():
    f = lambda **k: [int(x[0, 0]) for x in W.classify(cells(**k))[:3]]
    assert f(roof=0.2, paved=0.29)[:2] == f(roof=0.2, paved=0.3)[:2] == [W.T2, 102]
    for k in (dict(), dict(roof=0.6), dict(paved=0.2, roof=0.2), dict(cc4=0.5, green=True), dict(n_first=0), dict(crop=77, cc4=0.2)):
        a, b = f(**k), f(built_up=True, **k); assert a[:2] == b[:2] and b[2] == a[2] + W.HARD_UNSURE and f(built_up=False, **k) == a
    assert W.built_up(np.array([21, 21, 22, 24, 42]), np.array([False, True, False, False, True])).tolist() == [False, True, True, True, False]


def test_30m_majority_tie_and_outside():
    a = np.full((3, 9), 102); a[0, :3] = 147; a[1, 0] = 147; a[2, 3:6] = 91; a[1, 3] = 91; a[1, 4] = 165
    a[0, 3:6] = 102; a[1, 5] = 102; ins = np.ones((3, 9), bool); ins[2, 8] = False          # middle cell: 4 x 91 (low rank), 4 x 102, 1 x 165
    assert W.to30(a, ins, np.array([[1, 2, 186]])).tolist() == [[102, 102, 186]]


def test_lidar_cells_on_a_made_up_yard():
    rng = np.random.default_rng(0); n = 6; N = 60 * 60 * 20; x = rng.uniform(0, 60, N); y = rng.uniform(0, 60, N)
    z = np.full(N, 100.0); cls = np.full(N, 2); rn = np.ones(N, int); nr = np.ones(N, int)
    def lift(m, h, ret): z[m] = 100 + h[m] if np.ndim(h) else 100 + h; cls[m] = 1; nr[m] = ret
    roof = (x > 10) & (x < 20) & (y > 40) & (y < 50); lift(roof, 5.0, 1)                                          # north is up: row 1, column 1
    sh = (x > 30) & (x < 40) & (y > 10) & (y < 20) & (rng.random(N) < 0.6); lift(sh, rng.uniform(0.6, 2.4, N), 2)  # row 4, column 3
    tr = (x > 50) & (y > 50) & (rng.random(N) < 0.7); lift(tr, rng.uniform(5, 12, N), 2)                          # row 0, column 5
    L, _ = W.lidar_cells(x, y, z, cls, rn, nr, 0.0, 60.0, n)
    assert L["roof"][1, 1] > 0.9 and L["roof"][3, 1] == 0 and L["roof"][0, 5] < 0.1
    assert L["shrub"][4, 3] > 0.5 and L["shrub"][2, 3] == 0 and L["cc4"][0, 5] > 0.6 and 10 < L["h95"][0, 5] < 12 and 4 <= L["cbh"][0, 5] <= 6
    assert L["herb"][3, 3] == 0 and L["cc4"][3, 3] == 0
    f = np.zeros((60, 60), bool); f[30:40, 10:20] = True; L2, _ = W.lidar_cells(x, y, z, cls, rn, nr, 0.0, 60.0, n, lambda r: f)
    assert L2["roof"][3, 1] == 1 and L2["n_first"][3, 1] == 0
    E, _ = W.lidar_cells(x[:0], y[:0], z[:0], cls[:0], rn[:0], nr[:0], 0.0, 60.0, n, f, 1); assert E["cc4"].shape == (4, 4) and (E["n_first"] == 0).all() and np.isnan(E["h95"]).all()


def test_build_opens_no_burn_record():
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    src = open(os.path.join(d, "scripts", "wui_build.py"), encoding="utf-8").read() + open(os.path.join(d, "firesim", "wui_map.py"), encoding="utf-8").read()
    assert not re.search(r"[\"'](perimeters|damage|viirs|burn_history|mtbs)", src)


def test_fire_settings_hold_paths_and_dates_only():
    import json
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "wui_fires.json"); S = json.load(open(d, encoding="utf-8")); a, m = S["almeda_2020"], S["marshall_2021"]
    assert set(m) - set(a) == {"frozen_rules", "frozen_rules_sha256"} and set(a) <= set(m) and set(a) == {"fire_day", "s2", "naip_epsg", "nlcd_year", "cdl", "tcc", "lidar", "strip", "map"}
    for q in (a, m): assert max(q["s2"]) < q["fire_day"] and not re.search(r"perimeter_|damage/|viirs|mtbs", json.dumps({k: v for k, v in q.items() if k != "map"}))
