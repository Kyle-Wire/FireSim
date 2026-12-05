"""PROTOCOL-FIRE A43 step 5 / A44: score M5 + U1b against M5, a copy of scripts/a41_score.py (the "N1" arm here is U1b,
runs/<fire>_M5U1b_ens; the seal also allows the U1/U1b option files). Original A41 text follows.

PROTOCOL-FIRE A41: score M5 + N1 against M5 on the seven fires with damage records, same code for both.

python scripts/a41_score.py <data_root> <runs_root> <out_dir> [--n1 M5N1] [fire ...]

Calibration fires (Marshall, East Troublesome, Tubbs, Camp), rescore.py logic (A8, A19):
- house part of A8 = bits per building / bits at the fire's own loss rate, every labelled USGS point, p clipped 0.005-0.995;
- house AUC on the same points;
- Jaccard at the fit outline (last in-window outline not from GeoMAC), mean over the 8 seeds.
  M5 = the A35 M4 8-seed run named in runs/a35_tables/<fire>.npz with p = 0.7121 x lit share; N1 = runs/<fire>_<n1>_ens.
Blind fires (Almeda, Eaton, Palisades): blind_score.score (A36) unchanged, pointed at runs/<fire>_<n1>_ens; M5 is
results/a38/score/<fire>.json. House part = population B bits / bits at population B's own rate (the "climatology"
candidate); AUC on population B; Jaccard at the G3 outline.
Self-check: --n1 M5 on the blind fires and the M4 run on the calibration fires must give M5's numbers exactly.
Exploration: these fires were seen before (A36 scored the blind ones once); nothing here is a blind score.
"""
import glob, json, os, re, subprocess, sys
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
from firesim.real import Fire, overlap  # noqa: E402

S = 0.7121
CAL = ["marshall_2021", "east_troublesome_2020", "tubbs_2017", "camp_2018"]
BLIND = ["almeda_2020", "eaton_2025", "palisades_2025"]
ORDER = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]


def bits(y, p):
    p = np.clip(p, 0.005, 0.995); return float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())


def auc(y, p):
    y = y.astype(bool); o = np.argsort(p, kind="stable"); r = np.empty(len(p)); r[o] = np.arange(1, len(p) + 1)
    # ties: average ranks
    ps = p[o]; i = 0
    while i < len(ps):
        j = i
        while j + 1 < len(ps) and ps[j + 1] == ps[i]:
            j += 1
        if j > i:
            r[o[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    n1, n0 = y.sum(), (~y).sum()
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def nbr_vs_record(run):
    """A40-correction diagnostic on a calibration fire (USGS points are both the model's buildings and the record):
    the model's untimed neighbours-lost (share of other buildings within 30 m lit, seed mean) against the record's
    (share of labelled buildings within 30 m destroyed), Pearson over labelled buildings with a neighbour."""
    from scipy.spatial import cKDTree
    b = np.load(os.path.join(run, "buildings.npz"), allow_pickle=True); x, y = b["x"], b["y"]; lit = b["lit_seed"].astype(float)
    lit = lit.mean(0) if lit.ndim == 2 else lit; lab = b["label"].astype(float); kn = (lab >= 0).astype(float)
    pr = cKDTree(np.c_[x, y]).query_pairs(30.0, output_type="ndarray"); n = len(x)
    sm = lambda v: np.bincount(pr[:, 0], v[pr[:, 1]], n) + np.bincount(pr[:, 1], v[pr[:, 0]], n)
    cnt = sm(np.ones(n)); kc = sm(kn); mod = np.divide(sm(lit), cnt, out=np.zeros(n), where=cnt > 0)
    obs = np.divide(sm(np.where(lab > 0, 1.0, 0.0) * kn), kc, out=np.zeros(n), where=kc > 0)
    m = (lab >= 0) & (cnt > 0) & (kc > 0)
    c = lambda a, b_: float(np.corrcoef(a, b_)[0, 1]) if a.std() > 0 and b_.std() > 0 else None
    return dict(vs_record=c(mod[m], obs[m]), vs_loss=c(mod[m], lab[m]), n=int(m.sum()))


def calib_one(cfg, data, run, scale):
    old = json.load(open(os.path.join(run, "result.json")))
    fire = Fire(cfg, data, old.get("cell", 10.0)); T = float(old["hours"]) * 60.0
    files = sorted(glob.glob(os.path.join(run, "arrival_seed*.npz")), key=lambda p: int(re.findall(r"seed(\d+)", p)[0]))
    arrs = [np.load(p)["arrival_min"] for p in files]
    pers = fire.perimeters(); inside = [p for p in pers if p[0] <= T + 1e-6]
    sat = [p for p in inside if p[2] != "GeoMAC"] or inside; fit = max(sat, key=lambda p: p[0])
    js = [overlap(A <= fit[0], fit[1])[0] for A in arrs]
    b = np.load(os.path.join(run, "buildings.npz")); known = b["label"] >= 0
    y = b["label"][known].astype(float); p = scale * b["p_model"][known]
    own = float(np.clip(y.mean(), 0.005, 0.995))
    km2 = float(fire.res) ** 2 / 1e6; mk = [float((A <= fit[0]).sum()) * km2 for A in arrs]; ob = float(np.asarray(fit[1]).sum()) * km2
    return dict(run=os.path.basename(os.path.abspath(run)), seeds=len(arrs), commit=old.get("commit"), n=int(len(y)), destroyed=int(y.sum()),
                house_bits=bits(y, p), own_rate_bits=bits(y, np.full(len(y), own)), house_part=bits(y, p) / bits(y, np.full(len(y), own)),
                auc=auc(y, p), sum_p=float(p.sum()), fit_outline=dict(source=fit[2], hours=round(fit[0] / 60, 2)), jaccard=float(np.mean(js)), jaccard_seeds=js,
                model_km2=float(np.mean(mk)), model_km2_seeds=mk, observed_km2=ob, area_ratio=float(np.mean(mk)) / ob)


def calib(fz, data, runs, n1):
    cfg = os.path.join(REPO, "fires", f"{fz}.json")
    m = json.loads(str(np.load(os.path.join(runs, "a35_tables", f"{fz}.npz"))["meta"]))
    base = os.path.join(runs, m["run"])
    M5 = calib_one(cfg, data, base, S)   # M4 run, p = 0.7121 x lit share
    N = calib_one(cfg, data, os.path.join(runs, f"{fz}_{n1}_ens"), 1.0) if n1 != "M5" else calib_one(cfg, data, base, S)
    M5["nbr"] = nbr_vs_record(base); N["nbr"] = nbr_vs_record(os.path.join(runs, f"{fz}_{n1}_ens") if n1 != "M5" else base)
    return dict(fire=fz, kind="calibration", M5=M5, N1=N)


def blind_part(r):
    h = r["houses"]["B"]; s = h["scores"]
    return dict(n=h["n"], destroyed=h["destroyed"], house_bits=s["M5"]["bits"], own_rate_bits=s["climatology"]["bits"],
                house_part=s["M5"]["bits"] / s["climatology"]["bits"], auc=s["M5"]["auc"], sum_p=s["M5"]["sum_p"],
                fit_outline=dict(source=r["g3_outline"]["source"], hours=r["g3_outline"]["hours"]), jaccard=r["g3_outline"]["jaccard"],
                jaccard_seeds=r["g3_outline"]["jaccard_seeds"],
                model_km2=r["g3_outline"].get("model_km2_mean"), observed_km2=r["g3_outline"].get("observed_km2"), area_ratio=r["g3_outline"].get("area_ratio"))


def blind(fz, data, runs, n1):
    import blind_score as BS
    M5 = json.load(open(os.path.join(REPO, "results", "a38", "score", f"{fz}.json")))
    orig = BS.arrivals

    def arr(root, key):
        d = os.path.join(root, f"{key}_{n1}_ens") if n1 != "M5" else os.path.join(root, f"{key}_M5_72h_ens")
        files = sorted(glob.glob(os.path.join(d, "arrival_seed[0-9].npz")), key=lambda p: int(re.findall(r"seed(\d+)", p)[0]))
        assert len(files) == 8, (key, files)
        return d, [np.load(p) for p in files]

    def seal(fz_):   # A41 runs: model code = FREEZE code_commit except firesim/structures.py (the N1 option); checked by run.sh too
        cs = set()
        for k in BS.FIRES[fz_]["runs"]:
            for p in glob.glob(os.path.join(runs, f"{k}_{n1}_s[0-9]", "result.json")):
                cs.add(json.load(open(p))["commit"])
        for c in cs:
            d = subprocess.run(["git", "diff", "--quiet", BS.FREEZE_CODE, c, "--", "firesim", "scripts/wind_event.py", ":!firesim/structures.py", ":!firesim/urban.py", ":!firesim/data/urban_fuels.csv", ":!firesim/real.py", ":!firesim/rothermel.py"], cwd=REPO)
            if d.returncode != 0:
                raise SystemExit(f"{fz_}: run commit {c[:7]} moved model code beyond A41")
        return sorted(cs)
    BS.arrivals = arr
    if n1 != "M5":
        BS.seal = seal
    try:
        R = BS.score(fz, data, runs)
    finally:
        BS.arrivals = orig
    return dict(fire=fz, kind="blind", M5=blind_part(M5), N1=blind_part(R), N1_full=R)


if __name__ == "__main__":
    args = sys.argv[1:]; n1 = "M5U1b"
    if "--n1" in args:
        i = args.index("--n1"); n1 = args[i + 1]; del args[i:i + 2]
    data, runs, out = args[:3]; os.makedirs(out, exist_ok=True)
    for fz in (args[3:] or ORDER):
        p = os.path.join(out, f"{fz}.json")
        if os.path.exists(p):
            print(fz, "kept"); continue
        r = calib(fz, data, runs, n1) if fz in CAL else blind(fz, data, runs, n1)
        json.dump(r, open(p + ".tmp", "w"), indent=1, default=float); os.replace(p + ".tmp", p)
        print(fz, {k: {q: round(r[k][q], 4) for q in ("house_part", "auc", "jaccard")} for k in ("M5", "N1")}, flush=True)
