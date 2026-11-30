"""Protocol A38: what each blind fire's runs did, from the run folders only (no perimeter, detection or damage file).

python scripts/blind_run_record.py <runs_root> <out.json> <fire>=<run>[+<run>...] [...]

Per run: wall time, the seeds that finished, the seed stopped by the --max-minutes cap and its simulated hour (from
result_partial.json, or the 'stopped' note of a run that finished some seeds), and per seed the first simulated hour
at which modelled fire reaches the box edge (any cell of the outermost 30 m row or column with an arrival time), from
arrival_seed<k>.npz or arrival_seed<k>_partial.npz. Per fire: F1's cells with no rule, their count and area (30 m cells),
and the sha256 of every arrival file (they stay in runs/, not in git).
"""
import glob, hashlib, json, os, re, sys
import numpy as np


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def edge_hour(p):
    d = np.load(p); a = d["arrival_min"]
    e = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); e = e[np.isfinite(e)]
    return round(float(e.min()) / 60, 2) if e.size else None


def run_info(rd):
    r = dict(run=os.path.basename(rd))
    w = open(os.path.join(rd, "wrap.txt")).read().split() if os.path.exists(os.path.join(rd, "wrap.txt")) else []
    r.update({k: int(v) for k, v in (x.split("=") for x in w) if k in ("rc", "wall_s")})
    if os.path.exists(os.path.join(rd, "result.json")):
        R = json.load(open(os.path.join(rd, "result.json")))
        r["seeds_finished"] = [s["seed"] for s in R["runs"]]; r["seed_seconds"] = [s["seconds"] for s in R["runs"]]
        r["stopped"] = R.get("stopped"); r["fuel_disturbance_stats"] = R.get("fuel_disturbance_stats"); r["commit"] = R.get("commit")
        if R.get("stopped"):
            m = re.search(r"simulated hour ([\d.]+) of seed (\d+)", R["stopped"]); r["capped"] = dict(seed=int(m.group(2)), sim_hour=float(m.group(1)), kept="none (frozen run_fire keeps a partial only for a run's first seed)") if m else None
    elif os.path.exists(os.path.join(rd, "result_partial.json")):
        P = json.load(open(os.path.join(rd, "result_partial.json")))
        m = re.search(r"of seed (\d+)", P["stopped"])
        r["seeds_finished"] = []; r["capped"] = dict(seed=int(m.group(1)) if m else None, sim_hour=round(P["stop_hours"], 2), kept="result_partial.json, arrival_seed*_partial.npz")
        r["fuel_disturbance_stats"] = P.get("fuel_disturbance_stats"); r["commit"] = P.get("commit")
    r["edge"] = {}; r["arrival_files"] = {}
    for p in sorted(glob.glob(os.path.join(rd, "arrival_seed*.npz"))):
        s = re.findall(r"seed(\d+)", p)[0] + ("_partial" if "partial" in p else "")
        r["edge"][s] = edge_hour(p); r["arrival_files"][os.path.basename(p)] = dict(sha256=sha(p), bytes=os.path.getsize(p))
    return r


if __name__ == "__main__":
    root, outp = sys.argv[1], sys.argv[2]
    O = json.load(open(outp)) if os.path.exists(outp) else {}
    for arg in sys.argv[3:]:
        fz, runs = arg.split("=", 1)
        R = [run_info(os.path.join(root, x)) for x in runs.split("+")]
        f1 = next((r["fuel_disturbance_stats"] for r in R if r.get("fuel_disturbance_stats")), None) or {}
        edge = {s: h for r in R for s, h in r["edge"].items()}
        O[fz] = dict(runs=R, seeds_finished=sorted(s for r in R for s in r.get("seeds_finished", [])),
                     capped=[r["capped"] for r in R if r.get("capped")],
                     edge_reached={s: h for s, h in edge.items() if h is not None}, seeds_not_at_edge=sorted(s for s, h in edge.items() if h is None),
                     f1_no_rule=dict(cells=f1.get("no_rule"), km2=round(f1["no_rule"] * 900 / 1e6, 3) if f1.get("no_rule") is not None else None,
                                     note="30 m cells; left at their pre-fire fuel (A38)"))
        print(fz, json.dumps({k: v for k, v in O[fz].items() if k != "runs"}), flush=True)
    json.dump(O, open(outp, "w"), indent=1)
