"""USFS Insect and Disease Detection Survey (aerial detection survey, ADS) on a fire's 30 m grid (protocol A32).

Source: USDA Forest Service, Forest Health Protection and its partners, IDS damage areas, all-years regional files
(data/_national/usfs_ids/CONUS_Region*_AllYears.gdb.zip; public domain; no accuracy assessment, as the data say).

mortality(fire) reads every regional file's damage areas inside the fire box, keeps DAMAGE_TYPE "Mortality" of the agent
(default mountain pine beetle) from 2000 to the fire year, and burns them onto the fire's 30 m grid one survey year at a
time, keeping the highest LEGACY_TPA (dead trees per acre) where polygons of one year overlap. Returns, row 0 = south:
  tpa      dead trees per acre summed over the years (0 where never mapped);
  peak     the survey year with the most dead trees per acre at the cell (where only PERCENT_AFFECTED is recorded:
           the last year mapped; 0 where never mapped);
  mapped   True where any year maps the agent's mortality (also polygons that carry only PERCENT_AFFECTED);
  years    the survey years read.
"""
import glob, os
import numpy as np

AGENT = "mountain pine beetle"


def files(data_root):
    return sorted(glob.glob(os.path.join(data_root, "_national", "usfs_ids", "CONUS_Region*_AllYears.gdb.zip")))


def mortality(fire, data_root, agent=AGENT, first_year=2000):
    import pyogrio
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from rasterio.warp import transform_bounds
    year1 = fire.t0.year
    years = list(range(first_year, year1 + 1))
    shp = (fire.ny30, fire.nx30); tf = from_origin(fire.left, fire.top, fire.res, fire.res)
    per = {y: np.zeros(shp, np.float32) for y in years}; mapped = np.zeros(shp, bool); last = np.zeros(shp, int); n_poly = 0
    for path in files(data_root):
        src = "/vsizip/" + os.path.abspath(path)
        lyr = [n for n, _ in pyogrio.list_layers(src) if "DAMAGE_AREA" in n.upper()][0]
        crs = pyogrio.read_info(src, layer=lyr)["crs"]
        bb = transform_bounds("EPSG:4326", crs, *fire.cfg["box"], densify_pts=21)
        df = pyogrio.read_dataframe(src, layer=lyr, bbox=bb, columns=["SURVEY_YEAR", "DAMAGE_TYPE", "DCA_COMMON_NAME", "LEGACY_TPA", "PERCENT_MID"],
                                    where=f"SURVEY_YEAR >= {first_year} AND SURVEY_YEAR <= {year1}")
        if not len(df):
            continue
        df = df[(df["DAMAGE_TYPE"].str.lower() == "mortality") & (df["DCA_COMMON_NAME"].str.lower() == agent)].to_crs(fire.crs)
        n_poly += len(df)
        for y in years:
            s = df[df["SURVEY_YEAR"] == y]
            if not len(s):
                continue
            v = s["LEGACY_TPA"].astype(float).fillna(0.0).clip(lower=0.0).values
            o = np.argsort(v)                                   # rasterize keeps the last shape: highest last
            geoms = [g for g in s.geometry.values[o]]
            shapes = [(g, float(x)) for g, x in zip(geoms, v[o]) if g is not None and not g.is_empty]
            if not shapes:
                continue
            a = rasterize(shapes, out_shape=shp, transform=tf, fill=-1.0, dtype="float32")[::-1]
            mapped |= a >= 0; last = np.where(a >= 0, y, last)
            per[y] = np.maximum(per[y], np.maximum(a, 0.0))
    stack = np.stack([per[y] for y in years])
    tpa = stack.sum(0)
    peak = np.where(tpa > 0, np.array(years)[np.argmax(stack, 0)], 0)
    peak = np.where(mapped & (tpa <= 0), last, peak)              # mapped only with percent affected: its last survey year
    return dict(tpa=tpa.astype(np.float64), peak=peak.astype(int), mapped=mapped, years=years, polygons=n_poly)
