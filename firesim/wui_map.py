"""Our own town (WUI) fuel map: the cell rules of docs/research/WUI_FUEL_MAP.md section 4, as pure array functions.

Provenance: written fresh for FireSim, 12 Dec 2026. No third-party code, model or weights. scripts/wui_build.py does the
reading and writing. Nothing here or there opens a burn perimeter, a damage record, a progression or a fire detection.
Not wired into firesim/real.py (that is step 8 of the spec).

Grid: the fire's 30 m LANDFIRE grid split 3 x 3 (10 m cells), arrays north-up (row 0 = north; real.py flips to south-up).

CHOICES MADE WHERE THE SPEC IS SILENT OR CONTRADICTS ITSELF (written 12 Dec 2026, before the first build)
 1. Rule order. Section 4.3 says "later rules win", but its P/W/M rows are meant to beat the vegetation rows and an A2 that
    wins over S2 would erase the creek thicket wherever CDL says pasture. Order used, as in scripts/wui_proto/proto.py:
    vegetation class first (T, S), then A2 on herbaceous cells only, then A1 on every cell except shrub or tree-over-shrub
    cells within 60 m of a named stream, then pavement, roof, water.
 2. Mixed lots (M) keep the class of their vegetated part, as the spec says. They carry flag MIXED and veg_frac, and are
    not a class of their own.
 3. roof = footprint or lidar roof. 95 % of the FEMA footprints were drawn on images taken after the fire, so a burned house
    that was not rebuilt is missing from them: that is a leak of the burn outcome. The 2009 lidar roofs put back every such
    house that stood in 2009. A footprint with a post-fire image date counts only where the lidar also sees a roof on
    at least 30 % of it, or where the July 2020 NAIP over it is not vegetated (mean NDVI <= the bare cut, choice 5).
    Left over: houses built 2009-2020 and burned. Those cells fall to pavement by rule 4 or stay vegetation.
 4. paved: there is no public-domain road layer with all classes on disk (OSM is ODbL), so no road buffers. Paved area per
    30 m cell = NLCD fractional impervious of 2019 (year before the fire) minus the roof area. It is handed to the nine
    10 m cells in proportion to their free area times the share of their NAIP pixels below the bare cut.
 5. NAIP bare cut: NAIP is uncalibrated, so the NDVI cut is read from the imagery itself: midway between the median NDVI of
    cells with NLCD impervious >= 80 % and that of NLCD grassland (71) cells. No label and no burn record.
 6. green: step 5's hand labels do not exist yet, so the cuts are fixed numbers, PROVISIONAL until then. A cell is green when
    the median Sentinel-2 NDVI of 16 Jul, 10 and 30 Aug 2020 is >= 0.40, the median NDMI is >= 0.0, and A47's curing
    form 1 - (NDVI - 0.2)/(peak - 0.2) is < 0.20 (A52 F2's cut), with the cell's own five-year peak NDVI from A47
    (Landsat, 30 m). The share green at 0.35 and 0.45 is reported beside it.
 7. S2 "interior is wet": NDMI >= 0.30.
 8. d_stream: distance to a named NHD stream/river or the artificial path through it (FType 460 or 558 with a GNIS name).
    Canals are out. The ">= 30 km2" alternative is not used: the flowlines carry no drainage area.
 9. No mobile-home class (H): its tag exists only in ODbL data. No park, golf or cemetery tags for the same reason, so T2's
    "mown" test is the lidar height alone (h95 < 0.15 m).
10. No lidar return in a cell: cc4 from USFS TCC 2019, shrub unknown; the cell is tree (S4) at cc4 >= 0.4, otherwise unknown.
    Unknown keeps the LANDFIRE code, except 91, which takes the yard rule: GR2 where NAIP NDVI is above the bare cut,
    else 91. All carry flag NO_LIDAR. No NAIP classifier was trained.
11. 30 m FBFM40: the code held by most of the nine 10 m cells; ties go to the more flammable code (RANK). Outside the map
    area the LANDFIRE code is untouched.
12. The 2009 lidar is 11 years older than the fire. Cells the lidar calls tree or shrub but whose July 2020 NAIP is mostly
    bare carry flag LIDAR_STALE. They are counted, not changed.
13. water: cells NLCD 2019 calls open water (11). A buffered creek line never fills half a 10 m cell here, so it is left out.

AMENDMENT 12 Dec 2026, before any scoring (spec section 4.3): evergreen hillside forest reads green all year in NDVI, which
says nothing about litter moisture; the green-tree rule is limited to developed land. Developed = NLCD 2019 classes 21-24, or
a FEMA building within 100 m (any image date). Elsewhere a tree cell without shrubs (S4's test) is class FOREST: it keeps LANDFIRE's
timber code (161-189, as M5) and is never green. Where LANDFIRE has no timber code under those trees it takes S4's TU1, not green.
AMENDMENT 2, 12 Dec 2026, before any scoring: NLCD 21 (developed open space, which takes in forest roads) counts as developed only with
a FEMA building within 100 m; 22-24 stay. See developed().
S3 (trees over shrubs, TU5) is unchanged: it never carried the green flag. classify(m, ()) without "developed" = the spec as written.
AMENDMENT 3, 12 Dec 2026 (EXP-2026-008, after EXP-2026-007 failed, before the rebuild and any new label). Each rule is argued from how the
inputs are made, not fitted to the 007 labels:
R1  tree = lidar cc4 >= 0.40 OR USFS TCC 2019 >= 0.40 (the 2009 lidar is 11 years old). Lidar shrub cells that TCC calls tree become S3.
R2  a CDL orchard/vineyard cell is A1 only with woody cover: lidar shrub_top or cc4, or TCC, >= 0.10 (CDL is a 30 m guess). Otherwise the
    rules go on as if CDL named no crop. Without lidar that means the unknown rules (choice 10), as there is no lidar to call it grass.
R3  on developed land a grass or shrub cell is green on NDVI >= 0.40 and NDMI >= 0 alone: the curing term's 30 m Landsat peak mixes roofs and
    streets in there. Grass = T1-T3 and A2. S2 still needs its wet interior (choice 7). Trees and orchards keep the old green test.
WOODY, the fallback of R1, taken 12 Dec 2026 (EXP-2026-008 A1, after the R1-R3 rebuild moved only 15 % of the shrub area, before any new
label): S1 is "woody, unknown height" with fuel TU5 (165) until newer lidar exists. The 2009 lidar cannot tell a shrub from a tree that has
grown since. S1 keeps R3's green test (it is still scored as a shrub cell for green/dry). S2 keeps its class and fuel.
AMENDMENT 4, 12 Dec 2026 (EXP-2026-009, after EXP-2026-008 failed, before the rebuild and any new label):
H1  a cell is hard (NB1, 91) when roof + paved >= 0.50, not only when one of them is; its class is the larger of the two, a tie is roof.
H2  place_paved() replaces share_paved(). Per 30 m cell the paved area is NLCD impervious 2019 minus roof, as before, but it fills the 10 m
    cells whole, lowest July 2020 NAIP NDVI first (cells without NAIP last). Road area from US Census TIGER/Line 2020 goes in before that and
    always stays, also where NLCD holds less than the road: only there does the 30 m total rise above NLCD's. Road widths by class: ROAD_W.
    This ends the "no road buffers" part of choice 4.
H3  an orchard/vineyard cell (A1) is grass with a crop note: it already had grass's codes, GR1 or GR2 by its own green test. It keeps its class
    number as the note and its fuel; from here on it is counted and scored as grass.
AMENDMENT 5, 12 Dec 2026 (EXP-2026-009 withdrawn before its draw): H1 and H2 are undone, H3 stays. On EXP-2026-008's spent points they did not
lift the town scores: the amount of hard surface was right, its 10 m place was not. The map is 978325d's again, cell for cell. "H1" and
place_paved() stay only so the sizing can be rerun. New flag HARD_UNSURE ("hard share uncertain") on every built-up cell, NLCD 22-24 or
NLCD 21 within 100 m of a FEMA building: there the split between plants, pavement and roof at 10 m is not reliable. It is a label and changes
no class, fuel or green flag.
"""
import numpy as np

ROOF, PAVED, WATER, T1, T2, T3, S1, S2, S3, S4, A1, A2, YARD, KEPT, FOREST = range(1, 16)
NAMES = {ROOF: "Roof", PAVED: "Pavement", WATER: "Water", T1: "Green lawn / turf", T2: "Dry short grass / vacant",
         T3: "Tall dry grass", S1: "Woody, unknown height (away from creeks)", S2: "Creekside shrub thicket", S3: "Trees over shrubs",
         S4: "Trees over lawn / litter", A1: "Grass under orchard / vineyard (CDL)", A2: "Pasture / hay", YARD: "Yard rule (unknown, town)",
         KEPT: "LANDFIRE code kept (unknown)", FOREST: "Forest away from buildings (LANDFIRE timber)"}
MIXED, GREEN, NO_LIDAR, LIDAR_STALE, HARD_UNSURE = 1, 2, 4, 8, 16
# more flammable last; LANDFIRE codes not listed rank by position of their group only when a tie needs them
RANK = {98: 0, 99: 0, 93: 0, 92: 0, 91: 1, 101: 2, 161: 3, 102: 4, 142: 5, 104: 6, 165: 7, 145: 8, 147: 9}
BARE_IMP, GREEN_NDVI, GREEN_NDMI, GREEN_CURING, WET_NDMI = 80.0, 0.40, 0.0, 0.20, 0.30
# CDL codes. Tree crops and grapes; pasture and hay (the spec's 37, 62, 176 plus 36 alfalfa, which is hay)
CDL_ORCHARD = [66, 67, 68, 69, 70, 71, 72, 74, 75, 76, 77, 204, 210, 211, 212, 215, 217, 218, 220, 223]
CDL_PASTURE = [36, 37, 62, 176]


# H2: paved width in metres per TIGER line, our own round figures (12 ft lanes plus shoulders or parking). S1100 and ramps are one line per
# carriageway. Left out because TIGER does not say they are paved, or they are not roads: S1500 (4WD), S1740 and S1750 (private, internal),
# S1710, S1720, S1820, S1830 (walks, stairs, bike and bridle paths).
ROAD_W = {"S1100": 12.0, "S1200": 14.0, "S1400": 9.0, "S1630": 8.0, "S1640": 8.0, "S1730": 5.0, "S1780": 6.0}


def block_mean(a, k):
    ny, nx = a.shape
    return a.reshape(ny // k, k, nx // k, k).mean(axis=(1, 3))


def up(a, k=3):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def lidar_cells(x, y, z, cls, rn, nr, x0, y1, n10, foot1=None, pad10=0):
    """10 m lidar measures (section 4.2) on an n10 x n10 block whose north-west corner is (x0, y1); foot1 = footprints on the
    block's 1 m grid, or a function that takes the lidar roof mask and returns them (choice 3). Returns arrays with pad10 edge cells trimmed. Own rules, as in proto.py:
    ground = lowest class 2 return per 1 m, holes from the nearest; roof = 1 m cells with >= 3 returns above 2 m of which
    >= 90 % are single, opened and closed, patch >= 20 m2, grown by 1 m. Returns on roofs or footprints are not vegetation."""
    from scipy import ndimage
    n1 = n10 * 10; pick = foot1 if callable(foot1) else (lambda roof: np.zeros((n1, n1), bool) if foot1 is None else foot1)
    c = np.floor(x - x0).astype(np.int64); r = np.floor(y1 - y).astype(np.int64)
    ok = (c >= 0) & (c < n1) & (r >= 0) & (r < n1) & (cls != 7) & (cls != 18)
    z, cls, rn, nr, c, r = z[ok], cls[ok], rn[ok], nr[ok], c[ok], r[ok]
    N = n10 * n10; k1 = r * n1 + c; k = (r // 10) * n10 + c // 10; g = cls == 2
    out = {}
    if g.sum() == 0:
        keys = ("cc4", "shrub", "shrub_top", "herb", "h95", "cbh"); out = {q: np.full((n10, n10), np.nan, np.float32) for q in keys}
        roof = np.zeros((n1, n1), bool); out["n_first"] = np.zeros((n10, n10), np.int32); out["roof"] = block_mean(pick(roof).astype(np.float32), 10)
    else:
        dtm = np.full(n1 * n1, np.inf); np.minimum.at(dtm, k1[g], z[g]); dtm = dtm.reshape(n1, n1)
        idx = ndimage.distance_transform_edt(~np.isfinite(dtm), return_distances=False, return_indices=True)
        dtm = ndimage.uniform_filter(dtm[tuple(idx)], 3); hag = z - dtm[r, c]
        hi = hag > 2.0
        nh = np.bincount(k1[hi], minlength=n1 * n1); n1r = np.bincount(k1[hi & (nr == 1)], minlength=n1 * n1)
        roof = ((nh >= 3) & (n1r >= 0.9 * nh)).reshape(n1, n1)
        roof = ndimage.binary_closing(ndimage.binary_opening(roof))
        lab, nl = ndimage.label(roof); sz = np.bincount(lab.ravel(), minlength=nl + 1); sz[0] = 0
        roof = ndimage.binary_dilation((sz >= 20)[lab])
        bm = roof | pick(roof); veg = ~bm[r, c]
        cnt = lambda m: np.bincount(k[m], minlength=N).reshape(n10, n10).astype(np.float64)
        first = (rn == 1) & veg; nf = cnt(first); low = veg & (hag <= 4.0); d = np.maximum(nf, 1)
        out["cc4"] = cnt(first & (hag > 4.0)) / d
        out["shrub"] = cnt(low & (hag > 0.5)) / np.maximum(cnt(low), 1)
        out["shrub_top"] = cnt(first & (hag > 0.5) & (hag <= 4.0)) / d
        out["herb"] = cnt(first & (hag > 0.15) & (hag <= 0.5)) / d
        kv, hv = k[veg], hag[veg]; o = np.lexsort((hv, kv)); kv, hv = kv[o], hv[o]
        s = np.searchsorted(kv, np.arange(N + 1)); nv = s[1:] - s[:-1]; h95 = np.full(N, np.nan)
        has = nv > 0; h95[has] = hv[(s[:-1] + np.floor(0.95 * (nv - 1)).astype(np.int64))[has]]
        out["h95"] = h95.reshape(n10, n10)
        t = veg & (hag > 2.0) & (hag < 62.0)                     # canopy base: lowest 1 m layer with >= half the peak count
        P = np.bincount(k[t] * 60 + (hag[t] - 2.0).astype(np.int64), minlength=N * 60).reshape(N, 60); pk = P.max(1)
        cbh = np.where(pk > 0, 2.0 + np.argmax(P >= 0.5 * np.maximum(pk, 1)[:, None], axis=1), np.nan)
        out["cbh"] = cbh.reshape(n10, n10); out["n_first"] = nf.astype(np.int32)
        for q in ("cc4", "shrub", "shrub_top", "herb", "h95", "cbh"): out[q] = np.where(nf > 0, out[q], np.nan).astype(np.float32)
        out["roof"] = block_mean(bm.astype(np.float32), 10)
    out["roof_lidar"] = block_mean(roof.astype(np.float32), 10)
    p = pad10
    return {q: v[p:n10 - p, p:n10 - p] for q, v in out.items()}, roof


def share_paved(imp30, roof10, bare10):
    """Choice 4. imp30: NLCD impervious share 0-1 (30 m); roof10: roof share; bare10: share of NAIP pixels below the bare cut."""
    k = 3; free = 1.0 - roof10; want = up(np.clip(imp30 - block_mean(roof10, k), 0, None) * k * k)
    tot = lambda a: up(block_mean(a, k) * k * k)
    out = np.zeros_like(roof10, dtype=np.float64)
    for w0 in (bare10, bare10, bare10, np.ones_like(bare10)):     # what does not fit on the bare cells goes on, last to any free area
        w = np.clip(free - out, 0, None) * w0; s = tot(w); left = np.clip(want - tot(out), 0, None)
        out = out + np.minimum(np.where(s > 1e-9, left * w / np.maximum(s, 1e-9), 0.0), np.clip(free - out, 0, None))
    return out


def place_paved(imp30, roof10, ndvi10, road10):
    """H2. Paved share per 10 m cell. imp30: NLCD impervious share 0-1 (30 m); roof10, road10: shares; ndvi10: mean NAIP NDVI (NaN = unknown)."""
    k = 3; ny, nx = imp30.shape; nine = lambda a: a.reshape(ny, k, nx, k).transpose(0, 2, 1, 3).reshape(ny, nx, 9)
    free = np.clip(1.0 - nine(np.asarray(roof10, np.float64)), 0, 1); road = np.minimum(nine(np.asarray(road10, np.float64)), free)
    left = np.clip(np.clip(np.asarray(imp30, np.float64) * 9 - (9 - free.sum(2)), 0, None) - road.sum(2), 0, None)
    o = np.argsort(np.nan_to_num(nine(ndvi10), nan=np.inf), axis=2, kind="stable"); cap = np.take_along_axis(free - road, o, 2)
    put = np.clip(left[..., None] - (np.cumsum(cap, 2) - cap), 0, cap); out = road.copy()
    np.put_along_axis(out, o, np.take_along_axis(road, o, 2) + put, 2)
    return out.reshape(ny, nx, k, k).transpose(0, 2, 1, 3).reshape(ny * k, nx * k)


def green_flag(ndvi, ndmi, peak, cut=GREEN_NDVI):
    """Choice 6. NaN anywhere = not green."""
    with np.errstate(invalid="ignore", divide="ignore"):
        curing = np.clip(1.0 - (ndvi - 0.2) / (np.maximum(peak, 0.3) - 0.2), 0, 1)
        return (ndvi >= cut) & (ndmi >= GREEN_NDMI) & (curing < GREEN_CURING), curing


def developed(nlcd, near_building):
    """Spec 4.3, amendments of 12 Dec 2026: NLCD 22-24, or a FEMA building within 100 m (so NLCD 21 alone does not count)."""
    return np.isin(nlcd, (22, 23, 24)) | np.asarray(near_building, bool)


def built_up(nlcd, near_building):
    """Amendment 5: NLCD 22-24, or NLCD 21 with a FEMA building within 100 m."""
    return np.isin(nlcd, (22, 23, 24)) | ((np.asarray(nlcd) == 21) & np.asarray(near_building, bool))


def classify(m, amend=("R1", "R2", "R3", "WOODY")):
    """Section 4.3 in the order of choice 1. m: dict of 10 m arrays roof, paved, water, cc4, shrub, shrub_top, herb, h95,
    n_first, green, ndmi, crop, d_stream, tcc, naip_ndvi, naip_bare, bare_cut, landfire; also developed, built_up and ndvi where known. amend: the rules of amendments 3 and 4 to apply (H2 is in paved, H3 changes no cell). Returns cls, fbfm40, flags, veg_frac."""
    nol = ~(np.asarray(m["n_first"]) > 0); f = lambda k: np.nan_to_num(m[k], nan=0.0)
    cc4 = np.where(nol, m["tcc"], f("cc4")); green = np.asarray(m["green"]); woody = (f("shrub_top") >= 0.10) | (f("cc4") >= 0.10) | (f("tcc") >= 0.10)
    dev = np.asarray(m.get("developed", np.ones(cc4.shape, bool)))
    if "R1" in amend: cc4 = np.maximum(cc4, f("tcc"))
    gs = green                                                                               # the green test of grass and shrub cells
    if "R3" in amend and "ndvi" in m: gs = green | (dev & (np.nan_to_num(m["ndvi"], nan=-1) >= GREEN_NDVI) & (np.nan_to_num(m["ndmi"], nan=-1) >= GREEN_NDMI))
    creek = m["d_stream"] <= 60.0
    shrubby = ~nol & ((f("shrub") >= 0.25) | (f("shrub_top") >= 0.30)); tree = cc4 >= 0.40; grass = ~shrubby & ~tree & ~nol
    cls = np.zeros(cc4.shape, np.uint8); fb = np.zeros(cc4.shape, np.int16); fire_green = np.zeros(cc4.shape, bool)

    def put(w, c, code, g=None):
        cls[w] = c; fb[w] = np.broadcast_to(code, cc4.shape)[w]; fire_green[w] = False if g is None else g[w]
    tall = f("herb") >= 0.25
    put(grass & gs, T1, 101, gs)
    put(grass & ~gs & ~tall, T2, np.where(f("h95") < 0.15, 101, 102))
    put(grass & ~gs & tall, T3, 104)
    put(shrubby & ~tree & ~creek, S1, 165 if "WOODY" in amend else np.where(f("h95") < 1.5, 142, 145), gs)
    put(shrubby & ~tree & creek, S2, 147, gs & (np.nan_to_num(m["ndmi"], nan=-1) >= WET_NDMI))
    put(shrubby & tree, S3, 165)
    lf = np.asarray(m["landfire"]); s4 = tree & ~shrubby
    put(s4 & dev, S4, 161, green); put(s4 & ~dev, FOREST, np.where((lf >= 161) & (lf <= 189), lf, 161))
    g12 = np.where(green, 101, 102)
    put(grass & np.isin(m["crop"], CDL_PASTURE), A2, np.where(gs, 101, 102), gs)
    put(np.isin(m["crop"], CDL_ORCHARD) & ~(shrubby & creek) & (woody | ("R2" not in amend)), A1, g12, green)
    unk = cls == 0; ur = unk & (lf == 91)
    put(unk & ~ur, KEPT, lf); put(ur, YARD, np.where(np.nan_to_num(m["naip_ndvi"], nan=-1) > m["bare_cut"], 102, 91))
    veg = cls.copy(); built = m["roof"] + m["paved"]
    if "H1" in amend: h = built >= 0.5 - 1e-9; put(h & (m["paved"] > m["roof"]), PAVED, 91); put(h & (m["paved"] <= m["roof"]), ROOF, 91)
    else: put(m["paved"] >= 0.5, PAVED, 91); put(m["roof"] >= 0.5, ROOF, 91)
    put(m["water"] >= 0.5, WATER, 98)
    hard = np.isin(cls, [ROOF, PAVED, WATER])
    flags = ((built > 0.3) & ~hard) * MIXED + fire_green * GREEN + nol * NO_LIDAR
    flags = flags + ((shrubby | (tree & ~nol)) & ~hard & (np.nan_to_num(m["naip_bare"], nan=0) > 0.5)) * LIDAR_STALE
    flags = flags + np.asarray(m.get("built_up", np.zeros(cc4.shape, bool))) * HARD_UNSURE
    return cls, fb, flags.astype(np.uint8), np.clip(1.0 - built - m["water"], 0, 1).astype(np.float32), veg


def to30(fb10, inside10, landfire30):
    """Choice 11. Majority code of the nine cells, ties to the more flammable; a 30 m cell is mapped when its 10 m cells are."""
    k = 3; ny, nx = landfire30.shape
    a = fb10.reshape(ny, k, nx, k).transpose(0, 2, 1, 3).reshape(ny, nx, 9)
    ins = inside10.reshape(ny, k, nx, k).transpose(0, 2, 1, 3).reshape(ny, nx, 9).all(2)
    n = (a[..., :, None] == a[..., None, :]).sum(-1).astype(np.float64)
    codes = np.unique(a); lut = np.array([RANK.get(int(c), 4.5) for c in codes]); rank = lut[np.searchsorted(codes, a)]
    best = np.take_along_axis(a, np.argmax(n * 100 + rank, axis=2)[..., None], 2)[..., 0]
    return np.where(ins, best, landfire30).astype(np.int16)
