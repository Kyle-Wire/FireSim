"""Sandbox WUI-S1 "town fuel map at 10 m" (sandbox/CASES.md, rule fixed 11 Dec 2026 03:58Z before this was coded).
python sandbox/wui.py [seeds] ; writes sandbox/results_wui.json

Scene = COR-S2 (sandbox/corridor2.py): COR-S1's valley with town cells, the 50 m strip and fields beyond 300 m, painted by
the WUI_FUEL_MAP.md 4.3 rules: fields = green turf/pasture (GR1 101, green mask, embers cannot light green cells).
Arms (a)/(b): strip fuel SH5 (145), SH7 (147), SH9 (149). Arm (c): a 40 m meandering strip of SH7 (centre line
60 m amplitude, 1.5 km wavelength, as a creek bends) on the 10 m grid vs the same map made blocky at 30 m (mode of each
3 x 3 block, put back on 10 m), houses and ignition the same. Continuity break = the strip falls into pieces that share no cell edge (breaks4; corner-only
contact in breaks8). Column coverage (gaps) is kept beside it: a one-seed smoke run showed it cannot see a staircase that
only touches at corners, so the measure was changed to breaks4 before the full run (stated in REPORT.md).
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim.landscape import fields
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
import corridor as C

SH = {"SH5": 145, "SH7": 147, "SH9": 149}; GR1 = 101
NY, NX = 258, 498                                            # divisible by 3 for the blocky arm
here = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(here, "results_wui.json")


def houses(mask_strip):
    pitch = 2 * C.RAD + 10.0
    xs = np.arange(C.RAD + 5, NX * C.cell - C.RAD, pitch); ys = np.arange(C.RAD + 5, NY * C.cell - C.RAD, pitch)
    gx, gy = np.meshgrid(xs, ys); return gx.ravel(), gy.ravel()


def scene(kind, sfuel):
    rr, cc = np.mgrid[:NY, :NX]; yc = rr * C.cell + C.cell / 2; xc = cc * C.cell + C.cell / 2
    if kind == "straight":
        centre = np.full(NX, C.MIDY * C.cell + C.cell / 2); half = (C.HALF + 0.5) * C.cell      # 50 m, as COR-S1
    else:
        centre = C.MIDY * C.cell + C.cell / 2 + 60.0 * np.sin(2 * np.pi * (np.arange(NX) * C.cell) / 1500.0); half = 20.0
    d = np.abs(yc - centre[cc])
    strip = d <= half
    fuel = np.full((NY, NX), C.TOWN); fuel[strip] = sfuel
    dcell = np.maximum(d - half, 0.0); field = dcell > 300; fuel[field] = GR1
    hx, hy = houses(strip); col = np.clip((hx // C.cell).astype(int), 0, NX - 1)
    hd = np.abs(hy - centre[col]) - half
    keep = (hd > C.RAD) & (hd <= 300); hx, hy, hd = hx[keep], hy[keep], hd[keep]
    return fuel, strip, field, centre, half, hx, hy, hd


def blocky(a):
    b = a.reshape(NY // 3, 3, NX // 3, 3).transpose(0, 2, 1, 3).reshape(NY // 3, NX // 3, 9)
    out = np.empty(b.shape[:2], a.dtype)
    for i in range(b.shape[0]):
        for j in range(b.shape[1]):
            v, n = np.unique(b[i, j], return_counts=True); out[i, j] = v[np.argmax(n)]
    return np.repeat(np.repeat(out, 3, 0), 3, 1)


def run(arm, seed):
    kind = "straight" if arm in SH else "meander"; sfuel = SH.get(arm, 147)
    fuel, strip, field, centre, half, hx, hy, hd = scene(kind, sfuel)
    if arm == "m30":
        fuel = blocky(fuel); field = fuel == GR1
    rr, cc = np.mgrid[:NY, :NX]; band = np.abs(rr * C.cell + C.cell / 2 - centre[cc]) <= half
    gaps = int(((band & (fuel == sfuel)).sum(0) == 0).sum())                     # columns with no strip cell
    from scipy import ndimage
    breaks4 = int(ndimage.label(fuel == sfuel)[1]) - 1                            # strip pieces sharing no edge, minus one
    breaks8 = int(ndimage.label(fuel == sfuel, structure=np.ones((3, 3)))[1]) - 1  # pieces touching not even at a corner
    green = field
    F = fields(fuel, C.D1L1, C.U, 0.0, 0.0, 0.0, green=green)
    st = Structures(hx, hy, C.AREA, C.cell, seed=seed)
    sp = Spot(C.cell, F["fli"], C.U, 0.0, F["rate"] > 0, seed=seed, structures=st, green=green, p_ign_green=0.0)
    c0 = 20; r0 = int(centre[c0] // C.cell) - int(half // C.cell) - 15            # 150 m beside the strip, snapped to the nearest strip cell
    # (smoke run: with the meander the nearest burnable cell was a green field 140 m away, so the snap is to the strip)
    br, bc = np.nonzero((F["rate"] > 0) & (fuel == sfuel)); k = np.argmin((br - r0) ** 2 + (bc - c0) ** 2); r0, c0 = int(br[k]), int(bc[k])
    arr, _ = arrival(F["rate"], F["heading"], F["lb"], C.cell, [(r0, c0, 0.0, 0.0)], C.HOURS * 60.0, spot=sp)
    burnt = np.isfinite(arr); c4 = min(NX - 1, c0 + 400)
    t4 = np.min(np.where(band[:, c4], arr[:, c4], np.inf))
    bc_ = np.nonzero((burnt & band).any(0))[0]
    d = np.abs(rr * C.cell + C.cell / 2 - centre[cc]) - half
    return dict(strip_4km_min=float(t4) if np.isfinite(t4) else None, reach_m=float((bc_.max() - c0) * C.cell) if len(bc_) else 0.0,
                burn_far_km2=float((burnt & (d > 500)).sum() * C.cell ** 2 / 1e6), burn_km2=float(burnt.sum() * C.cell ** 2 / 1e6),
                gaps=gaps, breaks4=breaks4, breaks8=breaks8, lost_near=float(np.isfinite(st.t_ign)[hd <= 200].mean()), spots=sp.n_spots)


def main(n=8):
    t0 = time.time(); R = {}
    for arm in ("SH5", "SH7", "SH9", "m10", "m30"):
        R[arm] = []
        for s in range(n):
            R[arm].append(run(arm, s))
        print(arm, R[arm][0], round(time.time() - t0), "s", flush=True)
    med = lambda v, f: float(np.median([(r[f] if r[f] is not None else np.inf) for r in R[v]]))
    M = {v: {f: med(v, f) for f in ("strip_4km_min", "reach_m", "burn_far_km2", "burn_km2", "gaps", "breaks4", "breaks8", "lost_near")} for v in R}
    ra = abs(M["SH7"]["strip_4km_min"] - 29.19) <= 0.10 * 29.19                                   # COR-S1 (a) median
    rb = M["SH5"]["burn_far_km2"] == 0 and M["SH7"]["burn_far_km2"] == 0 and M["SH9"]["burn_far_km2"] == 0
    rc = M["m30"]["breaks4"] > M["m10"]["breaks4"] and (M["m30"]["strip_4km_min"] == np.inf or M["m30"]["strip_4km_min"] >= 1.25 * M["m10"]["strip_4km_min"])
    target = 41.7                                                                                 # m/min: ~10 km in 4 h along the greenway
    pace = {a: 4000.0 / M[a]["strip_4km_min"] for a in SH if np.isfinite(M[a]["strip_4km_min"])}
    pick = min(pace, key=lambda a: (abs(pace[a] - target), a != "SH7")) if pace else None
    out = dict(runs=R, med=M, rule_a=bool(ra), rule_b=bool(rb), rule_c=bool(rc), pass_=bool(ra and rb and rc),
               pace_m_min=pace, almeda_strip_fuel=pick, seconds=round(time.time() - t0))
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1, default=float))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
