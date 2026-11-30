"""Protocol A36 step (1): check that each blind fire's run inputs load through the frozen model code; no fire is run.

python scripts/blind_input_check.py <data_root> <out.json> <fire> [...]

For each fires/blind/<fire>.json: builds firesim.real.Fire at 10 m (fuels, canopy, terrain, stations), loads HRRR
when the config's wind is HRRR, applies F1 (--fuel-disturbance ads) and reports its counts, loads the buildings
(positions only; the config has no label field), and writes the input files with their sha256 and size. Reads no
perimeter, detection or damage file (the configs name none).
"""
import hashlib, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire  # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check(fz, data):
    cfgp = os.path.join(REPO, "fires", "blind", f"{fz}.json"); c = json.load(open(cfgp))
    out = dict(fire=fz, config=f"fires/blind/{fz}.json", runnable=c["runnable"], missing=c.get("missing", []),
               stations_used=[s["id"] for s in c["stations"]],
               stations_a36_unused=dict(used=False, note="PROTOCOL-FIRE A38: the 23 Nov lists, picked from the perimeter centroid, kept for the record and not used",
                                        stations=c.get("stations_a36_unused", [])))
    if not c["runnable"]:
        return out
    fd = os.path.join(data, c["folder"])
    files = [v for k, v in c["landfire"].items() if isinstance(v, str) and k != "units_source"]
    files += [f"a37/landfire/LF2016_{L}.tif" for L in ("EVT", "EVC", "EVH")] + [c["buildings"]["file"]] + [s["file"] for s in c["stations"]]
    hr = c["wind"].startswith("hrrr")
    if hr:
        files.append("weather/hrrr_f00.npz")
    out["inputs"] = [dict(path=f"{c['folder']}/{p}", sha256=sha(os.path.join(fd, p)), bytes=os.path.getsize(os.path.join(fd, p))) for p in files if os.path.exists(os.path.join(fd, p))]
    out["missing"] = [p for p in files if not os.path.exists(os.path.join(fd, p))]
    if out["missing"]:
        out["runnable"] = False; return out
    f = Fire(cfgp, data, 10.0)
    out["grid_30m"] = [int(f.ny30), int(f.nx30)]; out["km"] = [round(f.ny30 * f.res / 1000, 1), round(f.nx30 * f.res / 1000, 1)]
    fu = np.asarray(f.fuel); out["fuel"] = dict(burnable_share=round(float(((fu < 91) | (fu > 99)).mean()), 3), nodata_share=round(float((fu == 99).mean() if False else 0.0), 3),
                                               top_models={int(k): int(v) for k, v in zip(*np.unique(fu, return_counts=True)) if v > 0.02 * fu.size})
    ix, iy = f.xy(c["ignition"]["lon"], c["ignition"]["lat"]); r, cc_ = f.rowcol(c["ignition"]["lon"], c["ignition"]["lat"])
    out["ignition_cell_fuel"] = int(fu[min(max(int(r) // f.k, 0), f.ny30 - 1), min(max(int(cc_) // f.k, 0), f.nx30 - 1)])
    if hr:
        f.use_hrrr(gust_share=0.0); out["hrrr_vs_stations"] = f.hrrr_vs_stations()
    sp = [float(f.wind(h)[0].mean()) for h in range(f.hours)]
    out["box_wind_20ft_ms"] = dict(first12_mean=round(float(np.mean(sp[:12])), 2), max_hour=int(np.argmax(sp)), max=round(max(sp), 2))
    out["moisture_1h_first12"] = [round(float(f.moist[h][0]), 3) for h in range(0, 12, 3)]
    out["F1"] = f.use_fuel_disturbance("ads", data)
    bx, by, area, lab, extra = f.buildings()
    out["buildings"] = dict(n=int(len(bx)), labels=sorted(set(int(v) for v in lab)))
    sys.path.insert(0, os.path.join(REPO, "scripts")); from wind_event import cut_hour  # noqa: E402
    out["wind_event_cut_hour"] = int(cut_hour(sp)[0])
    return out


if __name__ == "__main__":
    data, outp = sys.argv[1], sys.argv[2]
    R = json.load(open(outp)) if os.path.exists(outp) else {}
    for fz in sys.argv[3:]:
        R[fz] = check(fz, data); print(json.dumps({k: v for k, v in R[fz].items() if k != "inputs"}, default=str)[:1500], flush=True)
        json.dump(R, open(outp, "w"), indent=1, default=str)
