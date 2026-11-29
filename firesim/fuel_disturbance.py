"""Protocol A32 setting F1 (--fuel-disturbance ads): LANDFIRE's own insect-and-disease fuel rules applied where the USFS
aerial detection survey maps mountain pine beetle mortality.

Rules: LANDFIRE Fuel Rulesets Database for LF 2016 Remap (https://landfire.gov/fuel/fuel_rulesets_db,
https://landfire.gov/data-downloads/zip/Fuel_Rulesets_Database_2016.zip, Access file
Master_Fuel_Models_Disturbance_Transition_Remap_Updated_3-22-2022.mdb, table Master_Rulesets), the rows for the map zones
of the fires and disturbance codes 0 and 5xx, exported to
data/_national/landfire_frdb/FRDB2016_Master_Rulesets_zones_3_5_6_28_33_dist0_5xx.csv. A rule row gives, for a map
zone, an EVT (its EVT_FUEL code), a disturbance code (5 = insects and disease; severity 1 low, 2 moderate, 3 high; time
since disturbance class 1 = 1 year or less, 2 = 5 years or less, 3 = over 5 and up to 10 years), a range of tree cover
classes (EVC rule codes 101-109) and of tree height classes (EVH rule codes 603-651), the fire behavior fuel model
(FBFM40) and canopy values (9999 = not set by the rule).

Fixed by A32 before any run: severity from ADS dead trees per acre summed to the fire year (under 5 low, 5 to 20
moderate, 20 or more high); time since disturbance = fire year - the cell's peak ADS year, put in the oldest class (3)
where it is over 10 years (counted and reported). Cells with no matching rule keep their fuel (counted).
"""
import csv, json, os
import numpy as np

FRDB = ("_national", "landfire_frdb")
RULES = "FRDB2016_Master_Rulesets_zones_3_5_6_28_33_dist0_5xx.csv"
EVT_LEGEND = "LF16_EVT_200.csv"
ZONES = ("_national", "landfire_mapzones", "map_zones_3_5_6_28_33.geojson")
NOSET = 9999


def severity(tpa):
    """1 low (< 5 dead trees per acre), 2 moderate (5 to 20), 3 high (20 or more)."""
    tpa = np.asarray(tpa, float)
    return np.where(tpa >= 20.0, 3, np.where(tpa >= 5.0, 2, 1))


def tsd_class(years):
    """LANDFIRE time-since-disturbance class: 1 (<= 1 yr), 2 (<= 5 yr), 3 (> 5 yr); over 10 years also 3 (flagged)."""
    y = np.asarray(years)
    return np.where(y <= 1, 1, np.where(y <= 5, 2, 3)), y > 10


def evc_class(evc):
    """LF2016 EVC raster (110-199 = tree cover %) to the rule's tree cover class 101-109; 0 for non-tree."""
    v = np.asarray(evc)
    return np.where((v >= 110) & (v <= 199), 100 + np.clip((v - 100) // 10, 1, 9), 0)


EVH_TREE = [(603, 0.0, 5.0)] + [(600 + m, m - 2.0, m + 2.0) for m in range(7, 51, 4)] + [(651, 49.0, 999.0)]


def evh_class(evh):
    """LF2016 EVH raster (101-199 = tree height m + 100) to the rule's tree height class (LUT_Height: 603 0.1-5 m,
    607 5-9 m, ..., 647 45-49 m, 651 49 m and over); 0 for non-tree."""
    v = np.asarray(evh); h = v - 100.0; out = np.zeros(v.shape, int)
    tree = (v >= 101) & (v <= 199)
    for code, lo, hi in EVH_TREE:
        out[tree & (h >= lo) & (h < hi)] = code
    return out


def load_rules(data_root):
    rows = list(csv.DictReader(open(os.path.join(data_root, *FRDB, RULES), newline="")))
    out = []
    for r in rows:
        if r.get("OnOff", "On") != "On":
            continue
        fb = r["FBFM40"].split("/")[-1].strip()
        out.append(dict(zone=int(float(r["Zone"])), evt=int(float(r["EVT"])), dist=int(float(r["DIST"])),
                        c0=int(float(r["Cover_Low"])), c1=int(float(r["Cover_High"])), h0=int(float(r["Height_Low"])), h1=int(float(r["Height_High"])),
                        bps=r["BPSRF"], wild=r["Wildcard"], fbfm40=int(fb) if fb.isdigit() else None,
                        cc=int(float(r["CCover"])), ch=int(float(r["CHeight"])), cbd=int(float(r["CBD40x100"])), cbh=int(float(r["CBH40mx10"]))))
    return out


def evt_fuel_map(data_root):
    m = {}
    for r in csv.DictReader(open(os.path.join(data_root, *FRDB, EVT_LEGEND), newline="")):
        try:
            m[int(r["VALUE"])] = int(r["EVT_FUEL"])
        except ValueError:
            pass
    return m


def _read(fire, path):
    import rasterio
    from rasterio.windows import from_bounds
    with rasterio.open(path) as ds:
        win = from_bounds(fire.left, fire.bottom, fire.left + fire.nx30 * fire.res, fire.top, ds.transform).round_offsets().round_lengths()
        a = ds.read(1, window=win, boundless=True, fill_value=0)
    assert a.shape == (fire.ny30, fire.nx30), (path, a.shape)
    return a[::-1]


def zone_grid(fire, data_root):
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from rasterio.warp import transform_geom
    g = json.load(open(os.path.join(data_root, *ZONES)))
    shapes = [(transform_geom("EPSG:4326", fire.crs, f["geometry"]), int(f["properties"]["ZONE_NUM"])) for f in g["features"]]
    return rasterize(shapes, out_shape=(fire.ny30, fire.nx30), transform=from_origin(fire.left, fire.top, fire.res, fire.res), fill=0, dtype="int32")[::-1]


def apply(fire, data_root, M):
    """New fuel and canopy arrays for the cells M (firesim.ads.mortality) maps, by LANDFIRE's rules. Returns
    (fuel, cc, ch, cbh, cbd, stats); canopy values a rule leaves at 9999 keep the cell's own value."""
    lf = os.path.join(fire.dir, "landfire")
    evt = _read(fire, os.path.join(lf, "LF2016_EVT.tif")); evc = evc_class(_read(fire, os.path.join(lf, "LF2016_EVC.tif")))
    evh = evh_class(_read(fire, os.path.join(lf, "LF2016_EVH.tif"))); zone = zone_grid(fire, data_root)
    fmap = evt_fuel_map(data_root); evtf = np.vectorize(lambda v: fmap.get(int(v), 0), otypes=[int])(evt)
    year = fire.t0.year
    sev = severity(M["tpa"]); tcl, over10 = tsd_class(year - M["peak"])
    code = 500 + 10 * sev + tcl
    fuel = fire.fuel.copy(); cc = fire.cc.copy(); ch = fire.ch.copy(); cbh = fire.cbh.copy(); cbd = fire.cbd.copy()
    burnable = ~((fire.fuel >= 91) & (fire.fuel <= 99))         # non-burnable (NB1-NB9) and no-data cells keep their fuel
    mapped = M["mapped"] & burnable
    rules = load_rules(data_root); hit = np.zeros(fuel.shape, bool); used = {}
    idx = np.where(mapped)
    keys = np.stack([zone[idx], evtf[idx], code[idx], evc[idx], evh[idx]], 1)
    uk, inv = np.unique(keys, axis=0, return_inverse=True)
    for j, (z, e, d, c, h) in enumerate(uk):
        r = next((r for r in rules if r["zone"] == z and r["evt"] == e and r["dist"] == d and r["c0"] <= c <= r["c1"] and r["h0"] <= h <= r["h1"]
                  and r["bps"].lower() == "any" and r["wild"].lower() == "any"), None)
        if r is None or r["fbfm40"] is None:
            continue
        sel = tuple(a[inv.ravel() == j] for a in idx)
        fuel[sel] = r["fbfm40"]; hit[sel] = True
        if r["cc"] != NOSET: cc[sel] = r["cc"] / 100.0
        if r["ch"] != NOSET: ch[sel] = r["ch"] / 10.0
        if r["cbd"] != NOSET: cbd[sel] = r["cbd"] / 100.0
        if r["cbh"] != NOSET: cbh[sel] = r["cbh"] / 10.0
        k = (int(z), int(e), int(d), int(c), int(h)); used[k] = dict(fbfm40=r["fbfm40"], cells=int(len(sel[0])), canopy_set=[r[x] != NOSET for x in ("cc", "ch", "cbd", "cbh")])
    changed = hit & (fuel != fire.fuel)
    stats = dict(burnable_cells=int(burnable.sum()), ads_mapped_burnable=int(mapped.sum()), rule_found=int(hit.sum()), no_rule=int((mapped & ~hit).sum()),
                 fuel_model_changed=int(changed.sum()), changed_share_of_burnable=round(float(changed.sum()) / max(int(burnable.sum()), 1), 5),
                 tsd_over_10y_put_in_oldest_class=int((hit & over10).sum()),
                 severity_cells={s: int((hit & (sev == i)).sum()) for i, s in ((1, "low"), (2, "moderate"), (3, "high"))},
                 tsd_class_cells={str(i): int((hit & (tcl == i)).sum()) for i in (1, 2, 3)},
                 from_to=_from_to(fire.fuel, fuel, changed), rules_used=len(used))
    return fuel, cc, ch, cbh, cbd, stats


def _from_to(a, b, m):
    if not m.any():
        return {}
    pairs, n = np.unique(np.stack([a[m], b[m]], 1), axis=0, return_counts=True)
    o = np.argsort(-n)[:10]
    return {f"{int(pairs[i][0])}->{int(pairs[i][1])}": int(n[i]) for i in o}
