"""Lever 2, real fires: tune the five never-fitted ember numbers (gen, d_med, sig_theta, p_ign, house brands) by Bayesian optimization.

    python scripts/ember_cal.py check <data> <runs> <out>                     scores saved runs only, starts no fire run
    python scripts/ember_cal.py next  <data> <runs> <out>                     prints the next setting, starts no fire run
    python scripts/ember_cal.py eval  <data> <runs> <out> [--x g,d,s,p,b]     one setting (default: what `next` prints)
    python scripts/ember_cal.py loop  <data> <runs> <out> --budget N          until N settings are in tried.json
    python scripts/ember_cal.py best  <data> <runs> <out>                     the pick under rule EC-R1 (docs/FAST-LOOP.md), starts no fire run
  --seeds 2,3               other seeds (the confirmation; needs its own <out>)
  --fix p_ign=0.3           hold a knob (EC-S1)            --hours tubbs_2017=36     another window for a fire        --gridzip DIR   checkout that holds physlib/bo_loop.py

What one evaluation is (stated choices, fixed before any run):
- Tune fires: Camp, Tubbs, Eaton, Palisades. All four were seen before, so a best score here is exploration and optimistic.
  Marshall, East Troublesome and Almeda are NOT tuned on: the fast-loop rule (docs/FAST-LOOP.md) judges the result there.
- Reduced fidelity: seeds 0 and 1, first 17 h, every other flag the frozen M5 command. Ember and house random draws as M5.
- Score per fire = house bits per building (A52 population B, p = 0.7121 x lit share, clipped 0.005-0.995)
  + (1 - mean Jaccard over the R-QA-usable outlines inside the window). Score = mean of the four fires; lower is better.
- Tubbs has no outline before 35 h, so at 17 h it is scored on houses alone (its spread part is left out, not set to 0 or 1).
- The house record is the fire's final damage, the model is read at 17 h: every setting carries the same handicap, but a
  faster fire is favoured. Compare settings with M5 at this fidelity only, never with the stored full-length M5 scores.
- The score can still reward burning too much: on Camp "everything burns" beats M5. Each fire's area ratio, burned km2 and house
  AUC are stored; read them before believing a best setting (`everything_burns` in check.json is that trap's score per fire).
- The first evaluation is M5's own setting. A run that hits the time cap (a runaway) is marked `capped` and that
  fire scores at least 0.5 worse than M5 did. A run that fails for any other reason stops the script and is never scored.
Runs are refused while a hold file exists, or if model code differs from HEAD. CPU only, 8 threads, one run at a time.
"""
import argparse, hashlib, json, os, subprocess, sys, time
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import a52_score as SC  # noqa: E402
import a41_score as A41  # noqa: E402

FIRES = ["camp_2018", "tubbs_2017", "eaton_2025", "palisades_2025"]
KNOBS = ["gen", "d_med", "sig_theta", "p_ign", "brands"]
BOUNDS = [[5e-6, 2e-4], [50.0, 500.0], [0.05, 0.6], [0.05, 0.6], [2.0, 60.0]]     # EC-S1's bounds; d_med about a third to three times M5's
LOG = [True, True, False, False, True]
M5 = [2e-5, 150.0, 0.2, 0.3, 20.0]                                                # firesim.embers.PRIORS and structures.PRIORS
HOURS = 17.0; CAP_MIN = 60.0
FROZEN = ("--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --hold-flame 2.44 --hold-after-event "
          "--ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121").split()
HOLDS = ["/mnt/c/Users/kylew/sparc-live/no-wsl", os.path.expanduser("~/sparc-live/no-wsl"), os.path.expanduser("~/firesim_ws/fastloop_pause")]
MODEL = ["firesim", "scripts/run_fire.py", "scripts/wind_event.py"]


def git(*a):
    g = "/mnt/c/Program Files/Git/cmd/git.exe"      # as run.sh: WSL's own git sees every file mode as changed on this disk
    return subprocess.run([g if os.path.exists(g) else "git", *a], cwd=REPO, capture_output=True, text=True)


def context(fz, data, hours):
    c = SC.FireCtx(fz, data); c.T = hours * 60.0; c.outlines = [o for o in c.outlines if o["mins"] <= c.T and o["usable"]]; return c


def read(c, seed_dirs, data):
    """Score of one fire from single-seed run folders, everything cut at the window. Same readings as a52_score."""
    A, H = [], []
    for d in seed_dirs:
        a = SC.arrivals(d)[1][0]; a = np.where(a <= c.T, a, np.inf); A.append(a)
        b = dict(np.load(os.path.join(d, "buildings.npz"), allow_pickle=True)); ls = np.atleast_2d(b["lit_seed"])
        assert ls.shape[0] == 1, f"{d}: need single-seed folders (house times are per seed)"
        b["lit_seed"] = ls & (np.where(ls[0], b["t_mean"], np.inf) <= c.T)[None]; H.append(house_rows(c, b, [a], data))
    lit = np.mean([h["lit"] for h in H], 0); y = H[0]["y"]; p = SC.S * lit
    s = c.spread(A); hb = SC.bits(y, p); own = float(np.clip(y.mean(), .005, .995))
    return dict(score=hb + (0.0 if s["jaccard"] is None else 1 - s["jaccard"]), house_bits=hb, own_rate_bits=SC.bits(y, np.full(len(y), own)), auc=A41.auc(y, p), jaccard=s["jaccard"],
                area_ratio=s["area_ratio"], outlines=[[r["hours"], round(r["observed_km2"], 1), round(r["model_km2"], 1)] for r in s["outlines"]],
                burned_km2=float(np.mean([np.isfinite(a).sum() for a in A]) * c.km2), expected_lost=float(p.sum()), destroyed=int(y.sum()), n=len(y), capped=False)


def house_rows(c, b, A, data):
    """a52_score's population B on an edited building table, without writing a file: np.load is given the table once."""
    real = np.load
    try:
        np.load = lambda p, *a, **k: b if os.path.basename(str(p)) == "buildings.npz" else real(p, *a, **k)
        return c.houses("memory", [0], A, data)
    finally:
        np.load = real


def runaway(c, like, data, m5=None):
    """A capped run: every house lit, no ground matched. On Camp, where 55 % of the houses were lost, that alone scores better
    than M5 (2.08 against 2.36), so a capped fire scores at least 0.5 worse than M5's first evaluation of the same fire."""
    r = read(c, like, data); n, d = r["n"], r["destroyed"]; y = np.r_[np.ones(d), np.zeros(n - d)]; hb = SC.bits(y, np.full(n, SC.S))
    sc = hb + (1.0 if c.outlines else 0.0); return dict(score=sc if m5 is None else max(sc, m5) + 0.5, everything_burns=sc, house_bits=hb, own_rate_bits=r["own_rate_bits"], auc=0.5, jaccard=0.0 if c.outlines else None, n=n, destroyed=d, capped=True)


def wait():
    """Between runs: wait while a hold file exists, WSL has under 21 GB free or another fire run is on (as run.sh's gate)."""
    told = False
    while True:
        mem = int(next(q for q in open("/proc/meminfo") if q.startswith("MemAvailable")).split()[1]) / 1048576
        other = subprocess.run(["pgrep", "-f", "scripts/run_fire.py"], capture_output=True, text=True).stdout.split()
        if not held() and mem >= 21 and not other: return
        if not told: print(time.strftime("%H:%M:%S"), "waiting: hold", held(), f"free {mem:.0f} GB, other fire runs", other, flush=True); told = True
        time.sleep(60)


def held():
    return [h for h in HOLDS if os.path.exists(h)]


def evaluate(x, a, hours, tried):
    if held(): raise SystemExit(f"hold file present, nothing started: {held()}")
    if git("diff", "--quiet", "HEAD", "--", *MODEL).returncode: raise SystemExit("model code differs from HEAD, nothing started")
    commit = git("rev-parse", "HEAD:firesim").stdout.strip()[:10] + "-" + git("rev-parse", "HEAD:scripts/run_fire.py").stdout.strip()[:10]
    if len(commit) != 21: raise SystemExit("cannot read the model commit, nothing started")
    if tried["tried"] and tried["tried"][0]["model"] != commit: raise SystemExit("model code changed since the first evaluation: start a new <out>")
    key = hashlib.sha1(json.dumps([x, hours, commit]).encode()).hexdigest()[:10]; base = os.path.join(a.runs, "ember_cal", key); os.makedirs(base, exist_ok=True)
    e, h = dict(zip(KNOBS, map(float, x))), {}; h["brands"] = e.pop("brands")
    pf = os.path.join(base, "params.json"); json.dump(dict(embers=e, houses=h), open(pf, "w"), indent=1)
    env = {**os.environ, **{k: "8" for k in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}, "CUDA_VISIBLE_DEVICES": ""}
    if not tried["tried"] and list(map(float, x)) != M5: raise SystemExit("the first evaluation must be M5's own setting (no --x)")
    M5S = {f: tried["tried"][0]["fires"][f]["score"] for f in FIRES} if tried["tried"] else None; t0 = time.time(); out = {}
    for fz in FIRES:
        ds, capped = [], False
        for k in tried["seeds"]:
            d = os.path.join(base, fz, f"seed{k}"); ds.append(d)
            if not os.path.exists(os.path.join(d, "result.json")) and not os.path.exists(os.path.join(d, "result_partial.json")):
                wait()
                os.makedirs(d, exist_ok=True); print(time.strftime("%H:%M:%S"), key, fz, "seed", k, flush=True)
                with open(os.path.join(d, "stdout.txt"), "w") as log:
                    subprocess.run(["nice", "-n", "10", sys.executable, "scripts/run_fire.py", os.path.relpath(SC.cfg_path(fz), REPO), a.data, d, *FROZEN, "--hours", str(hours[fz]),
                                    "--max-minutes", str(CAP_MIN), "--params", pf, "--seeds", "1", "--seed-start", str(k)], cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT)
            if os.path.exists(os.path.join(d, "result.json")): continue
            if not os.path.exists(os.path.join(d, "result_partial.json")): raise SystemExit(f"{d}: run failed, see stdout.txt; not scored")
            if M5S is None: raise SystemExit(f"{d}: M5 itself hit the time cap; raise CAP_MIN")
            capped = True; break
        c = context(fz, a.data, hours[fz])
        out[fz] = runaway(c, saved(fz, a.runs)[:1], a.data, M5S[fz]) if capped else read(c, ds, a.data); print("  ", fz, {q: out[fz][q] for q in ("score", "house_bits", "jaccard", "capped")}, flush=True)
    rec = dict(x=list(map(float, x)), score=float(np.mean([r["score"] for r in out.values()])), fires=out, minutes=round((time.time() - t0) / 60, 1), model=commit, runs=key)
    tried["tried"].append(rec); json.dump(tried, open(os.path.join(a.out, "tried.json"), "w"), indent=1); return rec


def saved(fz, runs):
    """Saved single-seed folders, for the check and for a capped run's house list. Camp and Tubbs have them only under the old U1b switch."""
    pat = "{}_M5U1b_s{}" if fz in SC.CAL else "{}_M5_72h_s{}"; return [p for p in (os.path.join(runs, pat.format(fz, k)) for k in range(8)) if os.path.exists(os.path.join(p, "buildings.npz"))]


def check(a, hours):
    """No fire run. (1) Uncut, read() must reproduce a52_score's own house rows; (2) the 17 h score of four saved seed pairs: how much is seed luck."""
    res = {}
    for fz in FIRES:
        ds = saved(fz, a.runs); full = context(fz, a.data, 1e6); full.T = (72 if fz not in SC.CAL else float(full.cfg["hours"])) * 60
        ks, A, idx = SC.arrivals(ds[0]); h = full.houses(ds[0], idx, A, a.data); r = read(full, ds[:1], a.data); hb = SC.bits(h["y"], SC.S * h["lit"])
        assert abs(r["house_bits"] - hb) < 1e-3, (fz, r["house_bits"], hb)
        c = context(fz, a.data, hours[fz]); P = [read(c, ds[i:i + 2], a.data) for i in range(0, 8, 2)]; S = [p["score"] for p in P]
        res[fz] = dict(window_h=hours[fz], outlines_h=[o["hours"] for o in c.outlines], runs=os.path.basename(ds[0])[:-3], uncut_house_bits=[r["house_bits"], hb], pair_scores=S, pair_sd=float(np.std(S, ddof=1)),
                       house_bits=float(np.mean([p["house_bits"] for p in P])), jaccard=None if P[0]["jaccard"] is None else float(np.mean([p["jaccard"] for p in P])), everything_burns=runaway(c, ds[:1], a.data)["score"],
                       lost_at_window=float(np.mean([p["expected_lost"] for p in P])), lost_full_length=float(np.mean([read(full, ds[i:i + 2], a.data)["expected_lost"] for i in range(0, 8, 2)])), destroyed=P[0]["destroyed"])
        print(fz, json.dumps(res[fz]), flush=True)
    res["score_sd_from_seeds"] = float(np.sqrt(sum(res[f]["pair_sd"] ** 2 for f in FIRES)) / len(FIRES))
    print("seed noise of one evaluation's score (sd):", round(res["score_sd_from_seeds"], 4)); json.dump(res, open(os.path.join(a.out, "check.json"), "w"), indent=1)


def suggest(tried, gridzip):
    if not tried["tried"]: return list(M5)
    sys.path.insert(0, os.path.expanduser(gridzip)); from physlib import bo_loop as B
    fx = tried.get("fixed", {}); free = [i for i, k in enumerate(KNOBS) if k not in fx]      # EC-S1: gen and p_ign trade off, so p_ign can be held
    to_unit, from_unit = B._scaler([tried["bounds"][i] for i in free], [tried["log"][i] for i in free]); T = tried["tried"]
    u = from_unit(B.suggest([to_unit([t["x"][i] for i in free]) for t in T], [t["score"] for t in T], len(free), np.random.default_rng(len(T))))
    x = [fx.get(k) for k in KNOBS]
    for i, v in zip(free, u): x[i] = float(v)
    return x


def pick(tried, gridzip):
    """EC-R1: among tries whose mean |ln area ratio| (fires with an outline) is at most ln 1.25 above M5's and that have no capped fire,
    the lowest score by the GP mean over all tries; a candidate only if its own score beats M5's by at least 0.09."""
    sys.path.insert(0, os.path.expanduser(gridzip)); from physlib import bo_loop as B
    T = tried["tried"]; free = [i for i, n in enumerate(KNOBS) if n not in tried.get("fixed", {})]
    to_unit, _ = B._scaler([tried["bounds"][i] for i in free], [tried["log"][i] for i in free]); X = [to_unit([t["x"][i] for i in free]) for t in T]
    ar = lambda t: float(np.mean([abs(np.log(max(q["area_ratio"], 1e-6))) for q in t["fires"].values() if q.get("area_ratio") is not None]))
    ok = [i for i, t in enumerate(T) if not any(q["capped"] for q in t["fires"].values()) and ar(t) <= ar(T[0]) + np.log(1.25)]
    m = B.predict(B.fit(X, [t["score"] for t in T]), np.asarray(X))[0] if len(T) >= 3 else np.array([t["score"] for t in T]); i = min(ok, key=lambda k: m[k])
    return dict(tries=len(T), allowed=len(ok), pick=i, x=dict(zip(KNOBS, T[i]["x"])), on_bound=[KNOBS[f] for f, u in zip(free, X[i]) if min(u, 1 - u) <= .02], score=T[i]["score"], M5=T[0]["score"], better_by=T[0]["score"] - T[i]["score"],
                abs_ln_area=ar(T[i]), abs_ln_area_M5=ar(T[0]), candidate=bool(T[0]["score"] - T[i]["score"] >= 0.09), lowest_raw=int(np.argmin([t["score"] for t in T])))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=("check", "next", "eval", "loop", "best")); ap.add_argument("--seeds", default="0,1"); ap.add_argument("data"); ap.add_argument("runs"); ap.add_argument("out")
    ap.add_argument("--x"); ap.add_argument("--budget", type=int, default=0); ap.add_argument("--hours", nargs="*", default=[]); ap.add_argument("--gridzip", default="~/firesim_ws/gridzip-resid")
    ap.add_argument("--fix", nargs="*", default=[], help="knob=value held at that value, e.g. p_ign=0.3 (EC-S1: only gen x p_ign is found)")
    a = ap.parse_args(); a.data, a.runs, a.out = map(os.path.abspath, (a.data, a.runs, a.out)); os.makedirs(a.out, exist_ok=True)
    hours = {f: HOURS for f in FIRES}
    for s in a.hours:
        f, v = s.split("="); assert f in hours, f; hours[f] = float(v)
    if a.cmd == "check": return check(a, hours)
    seeds = [int(v) for v in a.seeds.split(",")]; tf = os.path.join(a.out, "tried.json"); fixed = {k: float(v) for k, v in (f.split("=") for f in a.fix)}; assert all(k in KNOBS for k in fixed), fixed
    tried = json.load(open(tf)) if os.path.exists(tf) else dict(knobs=KNOBS, bounds=BOUNDS, log=LOG, hours=hours, seeds=seeds, fixed=fixed, tried=[])
    if tried.get("fixed", {}) != fixed: raise SystemExit("tried.json was made with other --fix values: start a new <out>")
    if tried["hours"] != hours or tried["seeds"] != seeds: raise SystemExit("tried.json was made with other windows or seeds: start a new <out>")
    if a.cmd == "best": return print(json.dumps(pick(tried, a.gridzip), indent=1))
    if a.cmd == "next": return print(json.dumps(dict(zip(KNOBS, suggest(tried, a.gridzip)))))
    if a.cmd == "eval":
        x = [float(v) for v in a.x.split(",")] if a.x else suggest(tried, a.gridzip); assert len(x) == len(KNOBS); return print(json.dumps(evaluate(x, a, hours, tried), indent=1))
    while len(tried["tried"]) < a.budget:
        r = evaluate(suggest(tried, a.gridzip), a, hours, tried); print(len(tried["tried"]), [round(v, 6) for v in r["x"]], round(r["score"], 4), r["minutes"], "min", flush=True)


if __name__ == "__main__":
    main()
