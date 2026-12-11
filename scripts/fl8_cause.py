"""FAST-LOOP FL8 read (b): one instrumented Almeda seed (FL2+3 settings, seed 1, stopped at 17.25 h): what lit each cell.

python scripts/fl8_cause.py <data_root> <runs_root> <out_dir>      (about 15-30 min CPU; run when no other FireSim run is on)

Runs scripts/run_fire.py unchanged with firesim.embers.Spot replaced by a subclass that records every spot fire and whether
the ember came from a burning cell or a burning house. It draws the same random numbers, and the arrival must equal the saved
seed 1 up to 17 h or the script stops. The 72 h setup is kept (the hold rule's event-end hour needs it); the hook stops the run.
Lineage: each burned 10 m cell points to its earliest-lit neighbour; following that back ends at a cell nothing beside it lit:
the start, or an ember spot. So a cell is "lit" by contact unless it is a spot, and "descends" from the start or from a spot.
"""
import json, os, runpy, sys
import numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "scripts"))
import firesim.embers as EM  # noqa: E402
STOP = 1035.0; REC = dict(spots=[], landed=[], arr=None, sp=None)


class Rec(EM.Spot):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.Ls = np.empty(0, np.int8); self._src = 0; st = self.st; step = st.step; REC["sp"] = self
        assert self.fixed is None and self.green is None and self.cr1 is None and self.cc15 is None and st.p["veg_r"] == 0
        def tagged(*x):
            self._src = 1
            try: return step(*x)
            finally: self._src = 0
        st.step = tagged

    def emit(self, *a, **k):
        n0 = len(self.Lt); super().emit(*a, **k); self.Ls = np.r_[self.Ls, np.full(len(self.Lt) - n0, self._src, np.int8)]

    def __call__(self, t0, t1, arr, phi, rows, cols):           # embers.Spot.__call__, M5 path, plus the source tag
        REC["arr"] = arr
        if t0 >= STOP: raise TimeoutError("fl8_cause: 17.25 h reached")
        p = self.p; i_mw = self._s(t0, self.fli)[rows, cols] / 1000.0
        if p["gen"] > 0 and len(rows):
            i_n = i_mw if self.fli_n is None else self._s(t0, self.fli_n)[rows, cols] / 1000.0
            lam = np.where((i_mw if self.gate_fli else i_n) * 1000.0 >= p["fli_min"], p["gen"] * i_n * self.cell ** 2, 0.0)
            self.emit(rows, cols, arr[rows, cols], i_mw, self.rng.poisson(lam))
        self.st.step(t0, t1, rows, cols, i_mw); self.st.take_veg(t1)
        due = self.Lt <= t1
        if not due.any(): return None
        lt, lx, ly, ls = self.Lt[due], self.Lx[due], self.Ly[due], self.Ls[due]; self.Lt, self.Lx, self.Ly, self.Ls = self.Lt[~due], self.Lx[~due], self.Ly[~due], self.Ls[~due]
        if self.st.n:
            hit = self.st.ember_hits(lx, ly, lt); lt, lx, ly, ls = lt[~hit], lx[~hit], ly[~hit], ls[~hit]
        r = np.round(ly / self.cell).astype(int); c = np.round(lx / self.cell).astype(int); ny, nx = self.burnable.shape
        ok = (r >= 0) & (r < ny) & (c >= 0) & (c < nx); r, c, lt, ls = r[ok], c[ok], lt[ok], ls[ok]
        REC["landed"].append(np.c_[r, c, lt, ls])
        ok = self.burnable[r, c] & ~np.isfinite(arr[r, c]); ok &= self.rng.random(len(r)) < p["p_ign"]; r, c, lt, ls = r[ok], c[ok], lt[ok], ls[ok]
        if not len(r): return None
        o = np.argsort(lt, kind="stable"); _, first = np.unique(r[o] * nx + c[o], return_index=True); k = o[first]; self.n_spots += len(k)
        REC["spots"].append(np.c_[r[k], c[k], lt[k], ls[k]])
        return [(int(a), int(b), float(tt), 0.0) for a, b, tt in zip(r[k], c[k], lt[k])]


def main():
    data, runs, out = [os.path.abspath(v) for v in sys.argv[1:4]]; import a52_score as SC
    sv = os.path.join(runs, "fastloop", "FL23", "almeda_2020", "fix", "seed1"); tmp = os.path.join(runs, "fastloop", "FL8cause", "seed1"); os.makedirs(tmp, exist_ok=True)
    EM.Spot = Rec; os.chdir(REPO)
    sys.argv = ["run_fire.py", "fires/blind/almeda_2020.json", data, tmp] + "--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121 --ign-snap 500 --creek-fuel 30 --creek-lines nhd --seeds 1 --seed-start 1".split()
    try: runpy.run_path(os.path.join(REPO, "scripts", "run_fire.py"), run_name="__main__")
    except SystemExit as e: print("run stopped:", e)
    arr = np.where(REC["arr"] <= STOP, REC["arr"], np.inf); k = 3; a30 = arr[k // 2::k, k // 2::k].astype(np.float32); old = SC.arrivals(sv)[1][0].astype(np.float32); lim = 1020
    same = np.array_equal(np.where(a30 <= lim, a30, np.inf), np.where(old <= lim, old, np.inf)); print("arrival to 17 h equals the saved seed 1:", same); assert same
    S = np.vstack(REC["spots"]); LD = np.vstack(REC["landed"]); st = REC["sp"].st
    np.savez_compressed(os.path.join(tmp, "cause.npz"), arr=arr.astype(np.float32), spots=S, landed=LD, t_ign=st.t_ign, cause=st.cause); analyse(data, runs, out, arr, S, LD, st)


def analyse(data, runs, out, arr, S, LD, st):
    import a52_score as SC
    from firesim.real import Fire
    from firesim.corridor import evt_grid
    from fl8_almeda_runaway import evt_group
    f = Fire(SC.cfg_path("almeda_2020"), data, 10.0); f.use_fuel_disturbance("ads", data); f.use_creek_fuel(30, data, "nhd"); fuel = np.asarray(f.fuel); g = evt_group(data, evt_grid(f)[0])
    rr, cc = np.nonzero(np.isfinite(arr)); r0, r1, c0, c1 = rr.min() - 1, rr.max() + 2, cc.min() - 1, cc.max() + 2; a = arr[r0:r1, c0:c1]; ny, nx = a.shape
    best = a.copy(); par = np.arange(a.size, dtype=np.int32).reshape(ny, nx); idx = par.copy()
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr or dc:
                s = np.full_like(a, np.inf); q = idx.copy(); A = (slice(max(dr, 0), ny + min(dr, 0)), slice(max(dc, 0), nx + min(dc, 0))); B = (slice(max(-dr, 0), ny + min(-dr, 0)), slice(max(-dc, 0), nx + min(-dc, 0)))
                s[B] = a[A]; q[B] = idx[A]; m = s < best; best[m] = s[m]; par[m] = q[m]
    p = par.ravel()
    while True:
        q = p[p]
        if np.array_equal(q, p): break
        p = q
    kind = np.full(a.size, -1, np.int8); sr, sc_ = S[:, 0].astype(int) - r0, S[:, 1].astype(int) - c0; ok = (sr >= 0) & (sr < ny) & (sc_ >= 0) & (sc_ < nx)
    took = ok.copy(); took[ok] = np.abs(a[sr[ok], sc_[ok]] - S[ok, 2]) <= 1.5                                     # the spot really lit its cell
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            x, y = np.clip(sr[ok] + dr, 0, ny - 1), np.clip(sc_[ok] + dc, 0, nx - 1); kind[x * nx + y] = S[ok, 3]
    iy, ix = f.ignitions()[0][:2]; f.use_ign_snap(500); iy, ix = f.ignitions()[0][:2]
    for dr in range(-3, 4):
        for dc in range(-3, 4): kind[(iy - r0 + dr) * nx + ix - c0 + dc] = 2
    b = np.isfinite(a).ravel(); root = kind[p]; N = b.sum(); n30 = {}
    res = dict(burned_km2=float(N * 1e-4), spot_fires=int(len(S)), spots_that_lit_their_cell=int(took.sum()), lit_directly_by_spot_share=float(took.sum() / N), lit_by_contact_share=float(1 - took.sum() / N), lit_by_house_contact_share=0.0,
               spots_from_cells=int((S[took, 3] == 0).sum()), spots_from_houses=int((S[took, 3] == 1).sum()), embers_landed=dict(from_cells=int((LD[:, 3] == 0).sum()), from_houses=int((LD[:, 3] == 1).sum())),
               descends_from=dict(start=float((root[b] == 2).mean()), cell_ember_spot=float((root[b] == 0).mean()), house_ember_spot=float((root[b] == 1).mean()), unmatched=float((root[b] == -1).mean())),
               houses_lit_by={n: int(((st.cause == i) & (st.t_ign <= STOP)).sum()) for i, n in ((1, "flame"), (2, "ember"), (3, "neighbour"))})
    R, C = S[took, 0].astype(int) // 3, S[took, 1].astype(int) // 3; Lr, Lc = LD[:, 0].astype(int) // 3, LD[:, 1].astype(int) // 3
    ct = lambda v: {str(k): int(n) for k, n in sorted(zip(*np.unique(v, return_counts=True)), key=lambda z: -z[1])[:12]}
    res["spots_by_fbfm40"], res["spots_by_evt"], res["landed_by_fbfm40"], res["landed_by_evt"] = ct(fuel[R, C]), ct(g[R, C]), ct(fuel[Lr, Lc]), ct(g[Lr, Lc])
    bands = [(0, 120), (120, 240), (240, 360), (360, 720), (720, 1035)]; av = a.ravel()
    res["descends_by_hour"] = {f"{lo/60:g}-{hi/60:g}": {n: float((root[(av > lo) & (av <= hi)] == i).mean()) for i, n in ((2, "start"), (0, "cell_ember"), (1, "house_ember"), (-1, "unmatched"))} for lo, hi in bands}
    json.dump(res, open(os.path.join(out, "fl8_cause.json"), "w"), indent=1); print(json.dumps(res, indent=1))


main()
