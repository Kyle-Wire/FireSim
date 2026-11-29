"""Protocol A32: add the USFS aerial-survey mountain pine beetle columns to an error table (no run; survey data only).

python scripts/add_ads_columns.py fires/<fire>.json <data_root> <runs_root> <table.npz> --out <new table.npz>

t12_mpb_tpa  ADS dead trees per acre summed over 2000 to the fire year at the point (firesim.ads.mortality)
t12_mpb_up   the same grid upwind of the point along the window-mean 20 ft wind (as error_table.py's ember column),
             weighted mean with weight exp(-x / L), L = 300, 1000, 3000 m (meta mpb_L)
The wind is rebuilt from the table's own run (result.json: wind source and gust share), as error_table.py does.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire  # noqa: E402
from firesim.ads import mortality  # noqa: E402

MPB_L = (300.0, 1000.0, 3000.0)
ap = argparse.ArgumentParser()
ap.add_argument("cfg"); ap.add_argument("data"); ap.add_argument("runs"); ap.add_argument("table"); ap.add_argument("--out", required=True)
a = ap.parse_args()
z = np.load(a.table, allow_pickle=True); meta = json.loads(str(z["meta"]))
res = json.load(open(os.path.join(a.runs, meta["run"], "result.json")))
fire = Fire(a.cfg, a.data, res["cell"])
if res["wind_source"] == "hrrr":
    fire.use_hrrr(gust_share=res["gust_share"])
R, C = z["t12_row"], z["t12_col"]
M = mortality(fire, a.data)
tpa = M["tpa"]
ux = np.zeros(len(R)); uy = np.zeros(len(R))
for h in range(fire.hours):
    sp_, an_ = fire.wind(h); ux += sp_[R, C] * np.cos(an_[R, C]); uy += sp_[R, C] * np.sin(an_[R, C])
ang = np.arctan2(uy, ux)
xs = np.arange(fire.res, 3 * max(MPB_L) + fire.res, fire.res)
rr = np.clip(np.rint(R[:, None] - xs[None, :] * np.sin(ang)[:, None] / fire.res), 0, fire.ny30 - 1).astype(int)
cc = np.clip(np.rint(C[:, None] - xs[None, :] * np.cos(ang)[:, None] / fire.res), 0, fire.nx30 - 1).astype(int)
up = tpa[rr, cc]
out = {k: z[k] for k in z.files if k != "meta"}
out["t12_mpb_tpa"] = tpa[R, C]
out["t12_mpb_up"] = np.stack([(up * np.exp(-xs / L)).sum(1) / np.exp(-xs / L).sum() for L in MPB_L], 1)
meta.update(mpb_L=list(MPB_L), mpb_source="USDA Forest Service, Forest Health Protection and its partners: IDS damage areas, all years; "
            "mountain pine beetle mortality, LEGACY_TPA summed 2000 to the fire year (firesim/ads.py)",
            mpb_years=[M["years"][0], M["years"][-1]], mpb_polygons=M["polygons"], mpb_box_mapped_share=round(float(M["mapped"].mean()), 4))
np.savez_compressed(a.out, meta=json.dumps(meta), **out)
v = out["t12_mpb_tpa"]
print(meta["fire"], f"points {len(R)}; mapped {float((v > 0).mean()):.3f}; tpa median where mapped {np.median(v[v > 0]) if (v > 0).any() else 0:.1f}; "
      f"up(L=1000) mean {out['t12_mpb_up'][:, 1].mean():.2f}; polygons {M['polygons']}")
