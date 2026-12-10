"""FAST-LOOP FL7, step 2 (compressor) of the corridor lead: gridzip-lab PROTOCOL-FIRE A57 (rules written before any read).

    python scripts/fl7_corridor.py --selftest --gridzip <gridzip-lab>            # made-up cells: planted and noise checks
    python scripts/fl7_corridor.py <data_root> <runs_root> <out_dir> --gridzip <gridzip-lab>

Saved M5 runs (8 seeds, S1) of all seven DEV fires; scoring only. Per scored house row: distance to the nearest TIGER
primary road (<folder>/roads/tiger_primaryroads.gpkg) and to the nearest GNIS-named NHD flowline (<folder>/nhd/
nhd_flowline.geojson), both from lines densified every 10 m (distance error <= 5 m) with the local line bearing;
HAND above the nearest D8 channel draining >= 30 km2 (LANDFIRE 30 m DEM, scripts/fl0_almeda.d8_accum); alignment
|cos| between the first-12 h mean HRRR wind at the ignition point and that bearing. Cells, terms and rules as A57:
lead = in the pooled winner AND the winner transfers across leave-one-fire-out folds AND the term's slope has the same
sign in >= 5 of 7 single-fire fits. Planted check (A57a: stream_near scaled to half the residual sd, must be named as stream_near or
valley_x_stream) and noise twin (corridor inputs shuffled inside each fire: no corridor term named) run first on the
real cell table.
"""
import argparse, dataclasses, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
import fl6_density as D  # noqa: E402

FIRES = ["camp_2018", "tubbs_2017", "eaton_2025", "palisades_2025", "almeda_2020", "marshall_2021", "east_troublesome_2020"]
CORR = ["road_near", "stream_near", "valley_floor", "ln_road", "ln_stream", "road_downwind", "stream_downwind", "valley_x_stream"]
KEYS = ["road_d", "stream_d", "hand", "align_road", "align_stream"]
WITHIN = True   # A57b (10 Dec, after the A57 read failed its noise twin): search within fire


def _dm(v, f):
    v = np.asarray(v, float).copy()
    for i in np.unique(f): m = f == i; v[m] -= v[m].mean()
    return v


# --------------------------------------------------------------------------------------------- readings per row
def dense_points(geoms, step=10.0):
    """Points every `step` m along every line, with the line's bearing there (radians, mod pi)."""
    P, B = [], []
    for g in geoms:
        parts = getattr(g, "geoms", [g])
        for ln in parts:
            c = np.asarray(ln.coords)[:, :2]
            for a, b in zip(c[:-1], c[1:]):
                L = float(np.hypot(*(b - a)))
                if L <= 0: continue
                n = max(1, int(np.ceil(L / step))); t = (np.arange(n) + 0.5) / n
                P.append(a + t[:, None] * (b - a)); B.append(np.full(n, np.arctan2(b[1] - a[1], b[0] - a[0]) % np.pi))
    return (np.concatenate(P), np.concatenate(B)) if P else (np.zeros((0, 2)), np.zeros(0))


def corridor_rows(F):
    """road_d, stream_d, hand, align_road, align_stream for each scored row of a fire (grid-local metres)."""
    from scipy.spatial import cKDTree
    from scipy.ndimage import distance_transform_edt
    import geopandas as gpd
    from fl0_almeda import d8_accum
    ctx = F["ctx"]; f = ctx.fire
    wx = F["x"] + f.left + 0.5 * f.cell; wy = F["y"] + f.bottom + 0.5 * f.cell; P = np.c_[wx, wy]
    out = {}
    rd = gpd.read_file(os.path.join(f.dir, "roads", "tiger_primaryroads.gpkg")).to_crs(f.crs)
    nh = gpd.read_file(os.path.join(f.dir, "nhd", "nhd_flowline.geojson")).to_crs(f.crs)
    cols = {c.lower(): c for c in nh.columns}
    named = nh[cols["gnis_name"]].astype(str).str.strip().replace({"None": "", "nan": ""}) != ""
    if "ftype" in cols: named &= nh[cols["ftype"]].astype(float) == 460
    for key, geo in (("road", rd.geometry.values), ("stream", nh[named].geometry.values)):
        pts, brg = dense_points(geo)
        if len(pts) == 0:
            out[key + "_d"] = np.full(len(wx), 20000.0); out["_brg_" + key] = np.zeros(len(wx)); continue
        d, i = cKDTree(pts).query(P); out[key + "_d"] = np.minimum(d, 20000.0); out["_brg_" + key] = brg[i]
    r = np.clip(((F["y"] + 0.5 * f.cell) // f.res).astype(int), 0, f.ny30 - 1); c = np.clip(((F["x"] + 0.5 * f.cell) // f.res).astype(int), 0, f.nx30 - 1)
    _, acc = d8_accum(f.elev); chan = acc * f.res ** 2 / 1e6 >= 30.0
    _, (ir, ic) = distance_transform_edt(~chan, return_indices=True)
    out["hand"] = f.elev[r, c] - f.elev[ir[r, c], ic[r, c]]
    try:
        f.use_hrrr(); ix, iy = f.xy(ctx.cfg["ignition"]["lon"], ctx.cfg["ignition"]["lat"])
        UV = [f._hrrr_at(h, np.array([ix]), np.array([iy])) for h in range(12)]   # A57b: grid-local metres, as f.xy returns
        ue = float(np.mean([u[0] for u in UV])); vn = float(np.mean([u[1] for u in UV])); wb = np.arctan2(vn, ue)
        for key in ("road", "stream"): out["align_" + key] = np.abs(np.cos(out["_brg_" + key] - wb))
        out["_wind"] = dict(ue=ue, vn=vn)
    except Exception as e:   # no HRRR file: A57 leaves the alignment terms out for every fire
        out["_wind"] = dict(error=str(e)[:200])
    return out


# ------------------------------------------------------------------------------------------------- cell table
def cells(FS, R, pfun=lambda F: D.S1 * F["lit"]):
    t = D.cell_table(FS, pfun)   # r, pmod, ln_n100, ln_ncell, ln_nn, nbr_lit, fire (cells in fire order, sorted keys)
    extra = {k: [] for k in KEYS}
    for name, F in FS.items():
        p = pfun(F); key = (np.floor(F["x"] / D.CELL).astype(np.int64) * 1000003 + np.floor(F["y"] / D.CELL).astype(np.int64))
        u, inv = np.unique(key, return_inverse=True); cnt = np.bincount(inv)
        ys = np.bincount(inv, F["y"]) / cnt; ps = np.bincount(inv, p) / cnt; keep = (cnt >= 5) & ((ps > 0.01) | (ys > 0))
        for k in KEYS:
            v = R[name].get(k); extra[k].append((np.bincount(inv, v) / cnt)[keep] if v is not None else np.full(keep.sum(), np.nan))
    for k in KEYS: t[k] = np.concatenate(extra[k])
    if np.isnan(t["align_road"]).any() or np.isnan(t["align_stream"]).any():
        t.pop("align_road"); t.pop("align_stream")
    return t


def search(t, B, E, T, name, fires=None):
    t = dict(t); f = t.pop("fire"); r = t.pop("r")
    if fires is not None:
        m = np.isin(f, fires); t = {k: v[m] for k, v in t.items()}; r = r[m]; f = f[m]
    folds = [(str(i), np.where(f != i)[0], np.where(f == i)[0]) for i in np.unique(f)] if len(np.unique(f)) > 1 else []
    terms = T.FIRE_HOUSE_DENS + T.FIRE_CORRIDOR
    if WITHIN:   # A57b: every term and the residual taken within fire (fire means removed), so a term cannot act as a per-fire offset
        t["_fire"] = f; r = _dm(r, f)
        terms = [dataclasses.replace(x, needs=tuple(x.needs) + ("_fire",), build=(lambda c, x=x: _dm(np.asarray(x.build(c), float), c["_fire"]))) for x in terms]
    c = B.compress_at_best(r, t, terms, E.Grid(0.005, -1.5, 1.5), folds=folds, name=name)
    return dict(n_cells=int(len(r)), named=c["named"], transfers=c["transfers"], verdict=c["verdict"],
                bits_saved_per_cell=c["bits_saved_per_reading"], coef=c["case"]["winner"].get("coef"))


def signs(t, T, term):
    """Slope of one term per fire (term plus a level), from that fire's cells alone."""
    tm = {x.name: x for x in T.FIRE_HOUSE_DENS + T.FIRE_CORRIDOR}[term]
    out = {}
    for i in np.unique(t["fire"]):
        m = t["fire"] == i; ctx = {k: v[m] for k, v in t.items() if k not in ("fire", "r")}
        if any(k not in ctx for k in tm.needs) or m.sum() < 5: continue
        x = np.asarray(tm.build(ctx), float).ravel()
        if np.std(x) == 0: continue
        A = np.c_[np.ones(m.sum()), x]; out[int(i)] = float(np.linalg.lstsq(A, t["r"][m], rcond=None)[0][1])
    return out


def lead_read(t, B, E, T, names):
    res = {"pooled": search(t, B, E, T, "A57 pooled")}
    corr = [n for n in res["pooled"]["named"] if n in CORR]
    res["corridor_named"] = corr
    res["signs"] = {n: signs(t, T, n) for n in corr}
    res["leads"] = [n for n in corr if res["pooled"]["transfers"] is not False and res["pooled"]["transfers"] is not None
                    and max(sum(v > 0 for v in res["signs"][n].values()), sum(v < 0 for v in res["signs"][n].values())) >= 5]
    ia = names.index("almeda_2020") if "almeda_2020" in names else None
    if ia is not None:
        res["almeda_only"] = search(t, B, E, T, "A57 Almeda", [ia])
        res["almeda_left_out"] = search(t, B, E, T, "A57 no Almeda", [i for i in range(len(names)) if i != ia])
    return res


def checks(t, B, E, T, seed=0):
    rng = np.random.default_rng(seed)
    sn = np.exp(-t["stream_d"] / 500.0); sn = (sn - sn.mean()) / sn.std()
    planted = dict(t); planted["r"] = t["r"] + 0.5 * t["r"].std() * sn   # A57a: planted term sd = half the residual sd
    p = search(planted, B, E, T, "A57 planted")
    noise = dict(t)
    for k in [k for k in KEYS if k in t]:
        v = t[k].copy()
        for i in np.unique(t["fire"]):
            m = np.where(t["fire"] == i)[0]; v[m] = v[rng.permutation(m)]
        noise[k] = v
    n = search(noise, B, E, T, "A57 noise twin")
    return dict(planted=dict(named=p["named"], PASS=bool({"stream_near", "valley_x_stream"} & set(p["named"]))),
                noise=dict(named=n["named"], PASS=not (set(CORR) & set(n["named"]))))


# ------------------------------------------------------------------------------------------------- self-test
def _fake(rng, nf=7, per=120, effect=0.0, offsets=False):
    t = {k: [] for k in ("r", "pmod", "ln_n100", "ln_ncell", "ln_nn", "nbr_lit", "fire", *KEYS)}
    for i in range(nf):
        n = per; sd = rng.uniform(50, 4000, n); rdd = rng.uniform(50, 4000, n); hand = rng.gamma(2, 4 + 8 * i if offsets else 10, n)
        pm = rng.uniform(0, 0.6, n)
        r = rng.normal(0, 0.12, n) + effect * np.exp(-hand / 10) * np.exp(-sd / 500) + (0.6 * np.exp(-hand / 10).mean() if offsets else 0.0)
        for k, v in (("r", r), ("pmod", pm), ("ln_n100", rng.normal(3, 0.6, n)), ("ln_ncell", rng.normal(3, 0.5, n)), ("ln_nn", rng.normal(3, 0.3, n)),
                     ("nbr_lit", rng.uniform(0, 0.5, n)), ("fire", np.full(n, i)), ("road_d", rdd), ("stream_d", sd), ("hand", hand),
                     ("align_road", rng.uniform(0, 1, n)), ("align_stream", rng.uniform(0, 1, n))):
            t[k].append(v)
    return {k: np.concatenate(v) for k, v in t.items()}


def selftest(gz):
    sys.path.insert(0, gz); from physlib import bo_loop as B, engine as E, terms as T
    rng = np.random.default_rng(11); names = FIRES
    null = _fake(rng); real = _fake(rng, effect=0.35); off = _fake(rng, offsets=True)
    c0 = checks(null, B, E, T); l0 = lead_read(null, B, E, T, names); l1 = lead_read(real, B, E, T, names)
    c2 = checks(off, B, E, T); l2 = lead_read(off, B, E, T, names)
    ok = {"planted named on null cells": c0["planted"]["PASS"], "noise twin silent": c0["noise"]["PASS"],
          "no lead on null cells": l0["leads"] == [], "valley_x_stream (or stream/valley) is a lead when planted in every fire":
          bool(set(l1["leads"]) & {"valley_x_stream", "stream_near", "valley_floor"}),
          "A57b: per-fire offsets tied to valley floor: noise twin silent and no corridor term named": bool(c2["noise"]["PASS"] and not (set(CORR) & set(l2["pooled"]["named"])))}
    print(json.dumps(dict(checks=ok, null_named=l0["pooled"]["named"], planted_leads=l1["leads"], planted_named=l1["pooled"]["named"]), indent=1, default=float))
    return all(ok.values())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("paths", nargs="*"); ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--gridzip", default=os.path.expanduser("~/gridzip-lab")); a = ap.parse_args()
    if a.selftest:
        ok = selftest(a.gridzip); print("SELFTEST", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    data, runs, out = a.paths; os.makedirs(out, exist_ok=True); sys.path.insert(0, a.gridzip)
    from physlib import bo_loop as B, engine as E, terms as T
    FS, R, wind = {}, {}, {}
    for fz in FIRES:
        FS[fz] = D.load_fire(fz, data, runs); R[fz] = corridor_rows(FS[fz]); wind[fz] = R[fz]["_wind"]
        print(fz, "rows", len(FS[fz]["y"]), "wind", wind[fz], flush=True)
    t = cells(FS, R)
    res = dict(protocol="gridzip-lab PROTOCOL-FIRE A57", fires=FIRES, wind=wind, alignment_terms="align_road" in t,
               n_cells={fz: int((t["fire"] == i).sum()) for i, fz in enumerate(FIRES)})
    res["checks"] = checks(t, B, E, T)
    res["read"] = lead_read(t, B, E, T, FIRES)
    res["valid"] = bool(res["checks"]["planted"]["PASS"] and res["checks"]["noise"]["PASS"])
    json.dump(res, open(os.path.join(out, "score.json"), "w"), indent=1, default=float)
    print(json.dumps(dict(valid=res["valid"], checks=res["checks"], pooled=res["read"]["pooled"]["named"], transfers=res["read"]["pooled"]["transfers"],
                          corridor_named=res["read"]["corridor_named"], leads=res["read"]["leads"], signs=res["read"]["signs"],
                          almeda_only=res["read"].get("almeda_only", {}).get("named"), almeda_left_out=res["read"].get("almeda_left_out", {}).get("named")), indent=1, default=float))


if __name__ == "__main__":
    main()
