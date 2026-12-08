"""FAST-LOOP FL2 ignition snap and FL3 town creek-corridor fuel (docs/FAST-LOOP.md). Both are general rules on the
fire's own 30 m grids; neither reads a perimeter or a house record.

FL2 (--ign-snap M): the ignition's 30 m cell and its 8-connected burnable patch (FBFM40 >= 101). If the cell is not
burnable or the patch has fewer than 20 cells (1.8 ha), the fire starts at the nearest 30 m cell within M metres whose patch
has >= 20 cells (ties: first in row order); with none, unchanged.

FL3 (--creek-fuel D, --creek-lines nhd): channels = named NHD stream/river flowlines (USGS NHD Flowline - Large Scale, FType 460
with a GNIS name; fixed before any run), burned onto the 30 m grid. --creek-lines dem: a D8 flow path on the fire's LANDFIRE
elevation after a priority-flood fill, cells draining >= 30 km2 (FL0's threshold). FBFM 91 (NB1 urban) cells within D metres of a channel cell (centre to
centre) become burnable when the LANDFIRE 2016 EVT in the cell or its 8 neighbours is riparian or shrub: Scott and Burgan
(2005) SH5 (145, high-load dry-climate shrub) where that EVT is riparian or shrub without trees, TU5 (165, very high-load
dry-climate timber-shrub) where it is riparian tree. EVT classes from data/_national/landfire_frdb/LF16_EVT_200.csv
(EVT_PHYS = Riparian; EVT_LF = Shrub or Tree).
"""
import csv, heapq, os
import numpy as np

MIN_PATCH = 20; CHANNEL_KM2 = 30.0


def d8_accum(z):
    import numba as nb

    @nb.njit(cache=False)
    def run(z):
        ny, nx = z.shape; f = z.copy(); done = np.zeros((ny, nx), np.bool_); h = [(0.0, 0)]; h.pop()
        for r in range(ny):
            for c in range(nx):
                if r == 0 or c == 0 or r == ny - 1 or c == nx - 1:
                    heapq.heappush(h, (f[r, c], r * nx + c)); done[r, c] = True
        while len(h):
            e, k = heapq.heappop(h); r = k // nx; c = k % nx
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr = r + dr; cc = c + dc
                    if (dr or dc) and 0 <= rr < ny and 0 <= cc < nx and not done[rr, cc]:
                        done[rr, cc] = True
                        if f[rr, cc] <= e:
                            f[rr, cc] = e + 1e-3
                        heapq.heappush(h, (f[rr, cc], rr * nx + cc))
        rec = -np.ones(ny * nx, np.int64)
        for r in range(ny):
            for c in range(nx):
                best = 0.0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        rr = r + dr; cc = c + dc
                        if (dr or dc) and 0 <= rr < ny and 0 <= cc < nx:
                            s = (f[r, c] - f[rr, cc]) / (1.41421356 if dr and dc else 1.0)
                            if s > best:
                                best = s; rec[r * nx + c] = rr * nx + cc
        order = np.argsort(-f.ravel()); acc = np.ones(ny * nx)
        for k in order:
            if rec[k] >= 0:
                acc[rec[k]] += acc[k]
        return f, acc.reshape(ny, nx)
    return run(np.asarray(z, np.float64))


def channels(fire):
    _, acc = d8_accum(fire.elev)
    return acc * fire.res ** 2 / 1e6 >= CHANNEL_KM2


def snap(fire, r30, c30, max_m):
    from scipy.ndimage import label
    burn = fire.fuel >= 101
    lab, _ = label(burn, structure=np.ones((3, 3))); size = np.bincount(lab.ravel()); size[0] = 0
    big = size[lab] >= MIN_PATCH
    st = dict(cell_fuel=int(fire.fuel[r30, c30]), patch_cells=int(size[lab[r30, c30]]) if burn[r30, c30] else 0, moved=False)
    if big[r30, c30]:
        return r30, c30, st
    rr, cc = np.nonzero(big); d = np.hypot(rr - r30, cc - c30) * fire.res
    if not len(d) or d.min() > max_m:
        st["no_cell_within_m"] = float(max_m); return r30, c30, st
    i = int(np.argmin(d))
    st.update(moved=True, to_fuel=int(fire.fuel[rr[i], cc[i]]), dist_m=float(d[i]), to_patch_cells=int(size[lab[rr[i], cc[i]]]))
    return int(rr[i]), int(cc[i]), st


def evt_grid(fire):
    import rasterio
    from rasterio.windows import from_bounds
    p = os.path.join(os.path.dirname(os.path.join(fire.dir, fire.cfg["landfire"]["fbfm40"])), "LF2016_EVT.tif")
    with rasterio.open(p) as ds:
        w = from_bounds(fire.left, fire.bottom, fire.left + fire.nx30 * fire.res, fire.top, ds.transform).round_offsets().round_lengths()
        a = ds.read(1, window=w)
    assert a.shape == fire.fuel.shape, (a.shape, fire.fuel.shape)
    return a[::-1].astype(int), p


def nhd_channels(fire):
    """Named NHD stream/river flowlines (FType 460, GNIS name present) in <folder>/nhd/nhd_flowline.geojson, burned onto the
    fire's 30 m grid (all touched), row 0 = south."""
    import geopandas as gpd
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    p = os.path.join(fire.dir, "nhd", "nhd_flowline.geojson")
    g = gpd.read_file(p)
    g = g[(g["ftype"] == 460) & g["gnis_name"].notna() & (g["gnis_name"].astype(str).str.strip() != "")].to_crs(fire.crs)
    m = rasterize(((geom, 1) for geom in g.geometry), out_shape=fire.fuel.shape, transform=from_origin(fire.left, fire.top, fire.res, fire.res),
                  all_touched=True, dtype="uint8")
    return m[::-1].astype(bool), dict(lines="NHD Flowline - Large Scale, FType 460 StreamRiver with a GNIS name", features=int(len(g)),
                                      names=sorted(set(g["gnis_name"]))[:12])


def creek_fuel(fire, data_root, dist_m, lines="nhd"):
    from scipy.ndimage import distance_transform_edt, maximum_filter
    if lines == "nhd":
        ch, info = nhd_channels(fire)
    else:
        ch = channels(fire); info = dict(lines=f"DEM D8 channels draining >= {CHANNEL_KM2} km2")
    near = distance_transform_edt(~ch) * fire.res <= dist_m
    evt, src = evt_grid(fire)
    rip, shrub, tree = set(), set(), set()
    for row in csv.DictReader(open(os.path.join(data_root, "_national", "landfire_frdb", "LF16_EVT_200.csv"))):
        v = int(row["VALUE"])
        if row["EVT_PHYS"] == "Riparian":
            rip.add(v); (tree if row["EVT_LF"] == "Tree" else shrub).add(v)
        elif row["EVT_LF"] == "Shrub":
            shrub.add(v)
    ring_tree = maximum_filter(np.isin(evt, list(tree & rip)).astype(np.uint8), 3) > 0
    ring_shrub = maximum_filter(np.isin(evt, list(shrub)).astype(np.uint8), 3) > 0
    town = (fire.fuel == 91) & near
    to_tu5 = town & ring_tree; to_sh5 = town & ~ring_tree & ring_shrub
    fuel = fire.fuel.copy(); fuel[to_sh5] = 145; fuel[to_tu5] = 165
    st = dict(channel_cells=int(ch.sum()), town_cells_near_channel=int(town.sum()), to_SH5=int(to_sh5.sum()), to_TU5=int(to_tu5.sum()),
              evt=os.path.relpath(src, data_root), dist_m=float(dist_m), **info)
    return fuel, st
