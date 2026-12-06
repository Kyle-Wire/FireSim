"""Houses: ignition by flame, by embers and by a burning neighbour.

Provenance: written fresh for FireSim. Houses are points with a footprint area (a disc of the same area). They do
not burn by the level set. A house lights in one of three ways:

  flame      each step, burning cells within `r_f` of the wall add exposure E = sum I (MW/m) exp(-d/d_f) cell^2/d_f^2;
             the chance of lighting over the fire's passage is 1 - exp(-k_f s_flame E)
  ember      each effective ember landing on the footprint lights it with chance p_e s_ember
  neighbour  when house i lights, each unlit house j within `r_s` (edge to edge distance d) lights with chance
             1 - exp(-k_s s_flame_j exp(-d/d_s)), `tau_s` minutes later; a burning house also throws `brands` embers

`s_ember` and `s_flame` are per-house factors (1 = ordinary house). They are how hardening enters: roof, vents and
the 0-5 ft zone lower s_ember; siding, fences and attachments lower s_flame; spacing enters through d.

Protocol A41 setting N1 (`kernel="nist"`) replaces the neighbour chance by p0 exp(-(d/d_r)^4) with d_r = 9.6 m
(NIST IR 8436) growing downwind with the 20-ft wind above 4 m/s; see `_n1`.

Every number in `PRIORS` is a starting guess to be CALIBRATED on the calibration fires (gridzip-lab
`physics/PROTOCOL-FIRE.md`). None is a sourced constant.
"""
import numpy as np
from scipy.spatial import cKDTree

PRIORS = dict(
    k_s=1.5, d_s=10.0, r_s=50.0, tau_s=15.0,       # neighbour: strength, e-fold distance m, cutoff m, delay min
    k_f=0.5, d_f=10.0, r_f=40.0,                    # flame: strength, e-fold distance m, cutoff m
    p_e=0.05, tau_e=10.0,                           # ember: chance per effective ember on the footprint, delay min
    brands=20.0, i_b=5.0, tau_b=60.0,               # embers thrown by a burning house, their intensity scale MW/m, burn time min
    u_ref=0.0, p_u=2.0,                             # rule H1 (protocol A12): k_s and brands x min(1, U / u_ref)^p_u; u_ref 0 = off
    kernel="exp",                                   # neighbour step: "exp" (M5, above) or "nist" (protocol A41 setting N1)
    p0=0.95, d_r=9.6, n_exp=4.0, u0=4.0,            # N1: p0 exp(-(d/d_r)^n_exp); d_r from NIST IR 8436 (9.6 m wall reach at 4 m/s);
                                                    # downwind d_r x (1 + max(U - u0, 0) / u0); p0, n_exp, growth are stated choices
    u_nb=0.0, to_nb=0.0,                            # N1 wind when no ember object carries wind (sandbox): 20-ft m/s, rad (0 = +x)
    veg_r=0.0, tau_v=10.0, p_v=0.5,                 # TG1 (protocol A49): a lit house lights burnable cells within veg_r m of its
                                                    # edge at t + tau_v min with chance p_v x s_flame; veg_r 0 = off (M5). Stated choices
)
FLAME, EMBER, NEIGHBOUR, GIVEN = 1, 2, 3, 4


def loss_given_lit(lit_share, s=None):
    """Protocol A35 setting S1 (house survival): a house the model lights is lost with probability s, so its loss
    probability is s times the share of seeds that lit it. s = None: every lit house is lost (M4 and before).
    Lighting, neighbour spread and brands are unchanged; only the step from lit to lost."""
    lit_share = np.asarray(lit_share, np.float64)
    if s is None:
        return lit_share
    if not 0.0 < s <= 1.0:
        raise ValueError(f"house survival s must be in (0, 1], got {s}")
    return s * lit_share


class Structures:
    def __init__(self, x, y, area, cell, seed=0, s_ember=1.0, s_flame=1.0, lit=(), **kw):
        bad = set(kw) - set(PRIORS)
        if bad:
            raise TypeError(f"unknown house parameters {bad}")
        self.p = {**PRIORS, **kw}
        self.x = np.asarray(x, np.float64); self.y = np.asarray(y, np.float64); self.n = len(self.x)
        self.rad = np.sqrt(np.broadcast_to(np.asarray(area, np.float64), (self.n,)) / np.pi)
        self.cell = float(cell)
        self.s_e = np.broadcast_to(np.asarray(s_ember, np.float64), (self.n,)).copy()
        self.s_f = np.broadcast_to(np.asarray(s_flame, np.float64), (self.n,)).copy()
        self.rng = np.random.default_rng(seed + 7919)
        self.t_ign = np.full(self.n, np.inf); self.cause = np.zeros(self.n, np.int8)
        self.t_sched = np.full(self.n, np.inf); self.c_sched = np.zeros(self.n, np.int8)
        self.E = np.zeros(self.n)
        self.embers = None
        self.veg = []                                   # TG1: pending vegetation ignitions (row, col, time)
        for i, t in lit:
            self.t_sched[i] = t; self.c_sched[i] = GIVEN
        if self.n:
            self.tree = cKDTree(np.c_[self.x, self.y])
            self.rmax = float(self.rad.max())

    def _sched(self, j, t, cause):
        better = t < self.t_sched[j]
        self.t_sched[j] = np.where(better, t, self.t_sched[j]); self.c_sched[j] = np.where(better, cause, self.c_sched[j])

    def _n1(self, i, ti):
        """Protocol A41 setting N1: research-shaped house-to-house step (no fitted number)."""
        p = self.p
        u, to = p["u_nb"], p["to_nb"]
        if self.embers is not None:
            e = self.embers; ny, nx = e.burnable.shape
            ri = min(max(int(round(self.y[i] / self.cell)), 0), ny - 1); ci = min(max(int(round(self.x[i] / self.cell)), 0), nx - 1)
            u = float(np.asarray(e._s(ti, e.wind)[np.array([ri]), np.array([ci])])[0])
            to = float(np.asarray(e._s(ti, e.wdir)[np.array([ri]), np.array([ci])])[0])
        d_dn = p["d_r"] * (1.0 + max(u - p["u0"], 0.0) / p["u0"])
        nb = np.asarray(self.tree.query_ball_point([self.x[i], self.y[i]], 3 * d_dn + self.rad[i] + self.rmax), int)
        nb = nb[~np.isfinite(self.t_ign[nb]) & (nb != i)]
        if not len(nb):
            return
        dx, dy = self.x[nb] - self.x[i], self.y[nb] - self.y[i]
        d = np.maximum(np.hypot(dx, dy) - self.rad[nb] - self.rad[i], 0.0)
        down = (dx * np.cos(to) + dy * np.sin(to)) > 0
        dr = np.where(down, d_dn, p["d_r"])
        keep = d <= 3 * dr
        nb, d, dr = nb[keep], d[keep], dr[keep]
        pr = p["p0"] * np.exp(-(d / dr) ** p["n_exp"]) * self.s_f[nb]
        got = nb[self.rng.random(len(nb)) < pr]
        self._sched(got, ti + p["tau_s"], NEIGHBOUR)

    def _tg1(self, i, ti):
        """Protocol A49 setting TG1: house i, lit at ti, lights burnable cells within veg_r of its edge."""
        p = self.p; e = self.embers; ny, nx = e.burnable.shape; R = p["veg_r"] + self.rad[i]
        r0, r1 = max(int((self.y[i] - R) // self.cell), 0), min(int((self.y[i] + R) // self.cell) + 2, ny)
        c0, c1 = max(int((self.x[i] - R) // self.cell), 0), min(int((self.x[i] + R) // self.cell) + 2, nx)
        rr, cc = np.mgrid[r0:r1, c0:c1]
        ok = (np.hypot(cc * self.cell - self.x[i], rr * self.cell - self.y[i]) <= R) & e.burnable[r0:r1, c0:c1]
        rr, cc = rr[ok], cc[ok]
        go = self.rng.random(len(rr)) < p["p_v"] * self.s_f[i]
        self.veg.extend((int(a), int(b), float(ti + p["tau_v"])) for a, b in zip(rr[go], cc[go]))

    def ring_embers(self, rows, cols, lam, times, d_in=30.0, d_out=100.0, d_e=50.0):
        """Protocol A52 fix F3 (CR1): torching canopy cells (rows, cols) with E3 ember output lam add embers to houses
        30-100 m away (edge distance), expected lam x exp(-d / 50 m) each; each lights with chance p_e x s_ember."""
        pts = np.c_[cols * self.cell, rows * self.cell]
        near = self.tree.query_ball_point(pts, d_out + self.rmax)
        k = np.repeat(np.arange(len(pts)), [len(v) for v in near])
        if not len(k):
            return
        j = np.concatenate([np.asarray(v, int) for v in near if len(v)])
        d = np.hypot(pts[k, 0] - self.x[j], pts[k, 1] - self.y[j]) - self.rad[j]
        mu = np.where((d >= d_in) & (d <= d_out), lam[k] * np.exp(-d / d_e), 0.0)
        n = self.rng.poisson(mu)
        hit = n > 0
        if not hit.any():
            return
        jj, nn, tt = j[hit], n[hit], times[k][hit]
        p = 1.0 - (1.0 - np.clip(self.p["p_e"] * self.s_e[jj], 0, 1)) ** nn
        ok = (self.rng.random(len(jj)) < p) & ~np.isfinite(self.t_ign[jj])
        for a, b in zip(jj[ok], tt[ok]):
            self._sched(a, b + self.p["tau_e"], EMBER)

    def close_canopy(self, rows, cols, lam, flame, times, reach=15.0):
        """Protocol A52c fix F5 (CC15): a torching canopy cell whose edge is within 15 m of a house's edge lights it if
        that distance is at most the cell's flame length; otherwise it adds its E3 embers (lam) to the house."""
        pts = np.c_[cols * self.cell, rows * self.cell]
        near = self.tree.query_ball_point(pts, reach + self.rmax + self.cell)
        k = np.repeat(np.arange(len(pts)), [len(v) for v in near])
        if not len(k):
            return
        j = np.concatenate([np.asarray(v, int) for v in near if len(v)])
        dx = np.maximum(np.abs(pts[k, 0] - self.x[j]) - self.cell / 2, 0.0); dy = np.maximum(np.abs(pts[k, 1] - self.y[j]) - self.cell / 2, 0.0)
        d = np.maximum(np.hypot(dx, dy) - self.rad[j], 0.0)           # cell edge to house edge
        inr = d <= reach
        k, j, d = k[inr], j[inr], d[inr]
        unlit = ~np.isfinite(self.t_ign[j])
        touch = (d <= flame[k]) & unlit
        for a, b in zip(j[touch], times[k][touch]):
            self._sched(a, b, FLAME)
        e = ~touch & unlit
        if e.any():
            n = self.rng.poisson(lam[k][e]); jj = j[e]; tt = times[k][e]
            h = n > 0
            p = 1.0 - (1.0 - np.clip(self.p["p_e"] * self.s_e[jj[h]], 0, 1)) ** n[h]
            ok = self.rng.random(int(h.sum())) < p
            for a, b in zip(jj[h][ok], tt[h][ok]):
                self._sched(a, b + self.p["tau_e"], EMBER)

    def take_veg(self, t1):
        """TG1 ignitions due by t1 (removed from the pending list)."""
        if not self.veg:
            return []
        due = [v for v in self.veg if v[2] <= t1]; self.veg = [v for v in self.veg if v[2] > t1]
        return due

    def ember_hits(self, lx, ly, lt):
        """Embers landing at (lx, ly) at times lt. Returns the mask of embers that fell on a footprint."""
        d, j = self.tree.query(np.c_[lx, ly], k=1)
        hit = d <= self.rad[j]
        jj, tt = j[hit], lt[hit]
        ok = (self.rng.random(len(jj)) < self.p["p_e"] * self.s_e[jj]) & ~np.isfinite(self.t_ign[jj])
        for a, b in zip(jj[ok], tt[ok]):
            self._sched(a, b + self.p["tau_e"], EMBER)
        return hit

    def step(self, t0, t1, rows, cols, i_mw):
        p = self.p
        if not self.n:
            return
        if len(rows):
            pts = np.c_[cols * self.cell, rows * self.cell]
            near = self.tree.query_ball_point(pts, p["r_f"] + self.rmax)
            k = np.repeat(np.arange(len(pts)), [len(v) for v in near])
            if len(k):
                j = np.concatenate([np.asarray(v, int) for v in near if len(v)])
                d = np.maximum(np.hypot(pts[k, 0] - self.x[j], pts[k, 1] - self.y[j]) - self.rad[j], 0.0)
                e = np.where(d <= p["r_f"], i_mw[k] * np.exp(-d / p["d_f"]) * self.cell ** 2 / p["d_f"] ** 2, 0.0)
                de = np.bincount(j, e, self.n)
                self.E += de
                cand = np.nonzero((de > 0) & ~np.isfinite(self.t_ign) & (p["k_f"] > 0))[0]
                lit = cand[self.rng.random(len(cand)) < 1 - np.exp(-p["k_f"] * self.s_f[cand] * de[cand])]
                self._sched(lit, t1, FLAME)
        while True:
            due = np.nonzero((self.t_sched <= t1) & ~np.isfinite(self.t_ign))[0]
            if not len(due):
                break
            i = due[np.argmin(self.t_sched[due])]
            ti = self.t_sched[i]
            self.t_ign[i] = ti; self.cause[i] = self.c_sched[i]
            wf = 1.0
            if p["u_ref"] > 0 and self.embers is not None:     # H1: the 20-ft wind at this house when it lights
                e = self.embers; ny, nx = e.burnable.shape
                ri = min(max(int(round(self.y[i] / self.cell)), 0), ny - 1); ci = min(max(int(round(self.x[i] / self.cell)), 0), nx - 1)
                u = float(np.asarray(e._s(ti, e.wind)[np.array([ri]), np.array([ci])])[0])
                wf = min(1.0, max(u, 0.0) / p["u_ref"]) ** p["p_u"]
            if p["veg_r"] > 0 and self.embers is not None:
                self._tg1(i, ti)
            if p["kernel"] == "nist":
                self._n1(i, ti)
            elif p["k_s"] > 0:
                nb = np.asarray(self.tree.query_ball_point([self.x[i], self.y[i]], p["r_s"] + self.rad[i] + self.rmax), int)
                nb = nb[~np.isfinite(self.t_ign[nb])]
                d = np.maximum(np.hypot(self.x[nb] - self.x[i], self.y[nb] - self.y[i]) - self.rad[nb] - self.rad[i], 0.0)
                nb, d = nb[d <= p["r_s"]], d[d <= p["r_s"]]
                got = nb[self.rng.random(len(nb)) < 1 - np.exp(-p["k_s"] * wf * self.s_f[nb] * np.exp(-d / p["d_s"]))]
                self._sched(got, ti + p["tau_s"], NEIGHBOUR)
            if self.embers is not None and p["brands"] > 0 and self.embers.fixed is None:
                n = self.rng.poisson(p["brands"] * wf)
                if n:
                    r = np.full(n, int(round(self.y[i] / self.cell))); c = np.full(n, int(round(self.x[i] / self.cell)))
                    ny, nx = self.embers.burnable.shape
                    r = np.clip(r, 0, ny - 1); c = np.clip(c, 0, nx - 1)
                    self.embers.emit(r, c, ti + self.rng.random(n) * p["tau_b"], np.full(n, p["i_b"]), np.ones(n, int))
