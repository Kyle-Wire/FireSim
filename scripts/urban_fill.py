"""Urban step 1: how much of each building attribute the urban-fire terms need is filled, on the seven fires.

python scripts/urban_fill.py <data_root> results/urban
Reads, per fire: the post-fire Overture buildings (buildings/overture_*.parquet), the pre-fire outlines
(buildings_prefire/: Microsoft gpkg or Overture 2024-12 parquet) and the CAL FIRE DINS points (damage/dins_*.geojson).
Fill = share of rows with a value that is not empty and not 'Unknown'. Writes fill.json and FILL.md: shares and row
counts only, no address, parcel, value or coordinate (DINS address, APN and value columns are never read).
"""
import glob, json, os, sys
import numpy as np, pyarrow.parquet as pq, pyogrio

data, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
ORDER = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]
OV = ["height", "num_floors", "roof_material", "roof_shape", "facade_material", "class"]
DINS = ["DAMAGE", "STRUCTURETYPE", "ROOFCONSTRUCTION", "EAVES", "VENTSCREEN", "EXTERIORSIDING", "WINDOWPANE",
        "DECKPORCHONGRADE", "DECKPORCHELEVATED", "FENCEATTACHEDTOSTRUCTURE", "PROPANETANKDISTANCE", "UTILITYMISCSTRUCTUREDISTANCE", "YEARBUILT"]


def fill(v):
    v = np.asarray(v, dtype=object)
    bad = np.array([x is None or (isinstance(x, float) and np.isnan(x)) or str(x).strip().lower() in ("", "unknown", "0", "none", "nan") for x in v])
    return float(1 - bad.mean()) if len(v) else None


R = {}
for f in ORDER:
    r = R[f] = {}
    p = sorted(glob.glob(os.path.join(data, f, "buildings", "overture_*.parquet")))
    if p:
        t = pq.read_table(p[-1], columns=OV + ["sources"]).to_pydict(); n = len(t["height"])
        r["overture_postfire"] = dict(file=os.path.basename(p[-1]), n=n, **{c: fill(t[c]) for c in OV})
        ds = [s[0]["dataset"] if s else None for s in t["sources"]]
        hz = [h is not None for h in t["height"]]
        r["overture_postfire"]["height_by_source"] = {d: round(float(np.mean([h for h, s in zip(hz, ds) if s == d])), 3)
                                                     for d in sorted(set(x for x in ds if x))}
    pf = glob.glob(os.path.join(data, f, "buildings_prefire", "*.gpkg")) + glob.glob(os.path.join(data, f, "buildings_prefire", "*.parquet"))
    if pf:
        q = pf[0]
        if q.endswith(".gpkg"):
            info = pyogrio.read_info(q); r["prefire"] = dict(file=os.path.basename(q), n=int(info["features"]), fields=list(info["fields"]), height=None)
        else:
            s = pq.read_schema(q).names; n = pq.read_metadata(q).num_rows
            r["prefire"] = dict(file=os.path.basename(q), n=n, fields=s, height=fill(pq.read_table(q, columns=["height"])["height"].to_pylist()) if "height" in s else None)
    else:
        r["prefire"] = None
    d = glob.glob(os.path.join(data, f, "damage", "dins_*.geojson"))
    if d:
        cols = [c for c in DINS if c in pyogrio.read_info(d[0])["fields"]]
        df = pyogrio.read_dataframe(d[0], columns=cols, read_geometry=False)
        r["dins"] = dict(n=int(len(df)), **{c: (fill(df[c].values) if c in df else None) for c in DINS})
    else:
        r["dins"] = None
json.dump(R, open(os.path.join(out, "fill.json"), "w"), indent=1)

pc = lambda v: "-" if v is None else f"{100 * v:.0f} %"
L = ["# Urban step 1: building attributes filled on the seven fires", "",
     "Share of buildings with a value (not empty, not 'Unknown'). Shares and counts only; no address, parcel, value or coordinate.", "",
     "## Overture buildings (post-fire release, the only file with heights)", "",
     "| Fire | Buildings | Height | Floors | Roof material | Roof shape | Facade material | Class | Height filled, by first source |", "|---|---|---|---|---|---|---|---|---|"]
for f in ORDER:
    o = R[f].get("overture_postfire")
    if o: L.append(f"| {f} | {o['n']:,} | {pc(o['height'])} | {pc(o['num_floors'])} | {pc(o['roof_material'])} | {pc(o['roof_shape'])} | "
                   f"{pc(o['facade_material'])} | {pc(o['class'])} | " + ", ".join(f"{k} {100 * v:.0f} %" for k, v in o["height_by_source"].items()) + " |")
L += ["", "## Pre-fire outlines", "", "| Fire | File | Buildings | Fields besides geometry | Height |", "|---|---|---|---|---|"]
for f in ORDER:
    p = R[f]["prefire"]
    L.append(f"| {f} | none on disk | - | - | - |" if not p else
             f"| {f} | {p['file']} | {p['n']:,} | {', '.join(x for x in p['fields'] if x != 'geometry') or '(none)'} | {pc(p['height'])} |")
L += ["", "## CAL FIRE DINS inspections (California fires only)", "", "| Field | " + " | ".join(f for f in ORDER if R[f]["dins"]) + " |",
      "|---|" + "---|" * sum(1 for f in ORDER if R[f]["dins"])]
L.append("| inspected structures | " + " | ".join(f"{R[f]['dins']['n']:,}" for f in ORDER if R[f]["dins"]) + " |")
for c in DINS:
    L.append(f"| {c} | " + " | ".join(pc(R[f]["dins"][c]) for f in ORDER if R[f]["dins"]) + " |")
L += ["", "## Reading", "",
      "- Roof and facade materials are empty on every fire in Overture (and so in OpenStreetMap and Microsoft): material terms cannot come from them.",
      "- Heights exist only in the post-fire Overture release. Joined to pre-fire outlines they would miss destroyed buildings that were never "
      "re-mapped, and the miss is tied to the outcome. So height terms from that file would leak; a pre-fire height source is needed.",
      "- Materials exist only in DINS, on the four California fires, and only for inspected structures (mostly the damaged and nearby ones). "
      "That is the step-3 California-only pass, with its own lead rule written first.",
      "- So step 2's all-fire terms use outlines only: spacing, density, clusters, ember and radiant kernels, building roughness from "
      "plan area. Height enters only through a fixed assumed height (stated), until a pre-fire height source is approved."]
open(os.path.join(out, "FILL.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n"); print("\n".join(L))
