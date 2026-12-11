"""Terrain downscaling of a coarse 10 m wind (HRRR, already interpolated to the fire grid). Design and sources:
docs/research/WIND_DOWNSCALE.md. Sandbox: WD-S1 in sandbox/CASES.md.

Provenance: written fresh from the published equations. No code was read or copied from WindNinja, MicroMet or any
other model.

Grid convention (as firesim/real.py): array row 0 is the south edge, +x = column direction, +y = row direction; u is the
+x component and v the +y component, in m/s. `dem` is ground height in metres on the same grid, `cell` its spacing.

Two methods:

masscons  Mass-consistent adjustment in the manner of Sherman (1978, J. Appl. Meteor. 17, 312-319, cited through
          Forthofer et al. 2014, Part I, which states the functional): find the wind u closest to the initial field u0
          in the weighted sense  sum  a_h^2 (u-u0)^2 + a_h^2 (v-v0)^2 + a_v^2 (W-W0)^2  subject to zero divergence in
          every cell. The Lagrange multiplier mu solves an elliptic equation; u = u0 - C D^T mu.
          Discretisation: finite volume on a terrain-following (Gal-Chen) grid z = zs + eta (H - zs) / H with a flat lid
          H; staggered volume fluxes on x, y and eta faces. The penalty is put on the contravariant vertical velocity
          W = w - u dz/dx|eta - v dz/dy|eta instead of w (a stated simplification: it removes cross terms, so the
          operator is a 7-point SPD stencil). Ground: no flux. Lateral sides and lid: mu = 0 on the face (flow-through).
          Solved by conjugate gradients preconditioned with a geometric multigrid V-cycle (horizontal coarsening,
          red-black column-line Gauss-Seidel smoothing). The initial field is a log profile (z0) under `blend_agl` m,
          constant above, scaled to the given 10 m wind. The output at 10 m is the input plus the change found at the
          lowest cell centre, brought to 10 m with the same log ratio. alpha_v = a_v / a_h: 1 is neutral (the value
          Forthofer et al. 2014 used); larger values make vertical motion dearer, so flow goes around terrain (stable).
          Neutral, steady, no momentum: no lee separation, no downslope windstorm, no thermal slope flow.

micromet  Liston and Elder (2006, J. Hydromet. 7, 217-234), as summarised from the paper: speed weight
          W = 1 + gamma_s Om_s + gamma_c Om_c, Om_s = slope in the wind direction, Om_c = curvature at length scale eta,
          both scaled to [-0.5, 0.5] by the domain extreme; direction diverted by -0.5 Om_s sin(2 (aspect - theta))
          (Ryan 1977, as given by Liston and Elder).

`downscale(..., method="off")` returns the inputs themselves.
"""
from __future__ import annotations

import time

import numpy as np

KAPPA_NOTE = "log profile only; no stability correction"


# --------------------------------------------------------------------------------------------------------------------
# helpers
def _block_mean(a, k):
    """Mean over k x k blocks, padding the far edges by replication."""
    if k == 1:
        return np.asarray(a, np.float64)
    ny, nx = a.shape
    py, px = (-ny) % k, (-nx) % k
    b = np.pad(np.asarray(a, np.float64), ((0, py), (0, px)), mode="edge")
    return b.reshape(b.shape[0] // k, k, b.shape[1] // k, k).mean(axis=(1, 3))


def _upsample(a, k, shape):
    """Bilinear from a coarse grid of k x k blocks back to `shape` (block centres as nodes)."""
    if k == 1:
        return a
    from scipy.ndimage import map_coordinates
    ny, nx = shape
    yy = (np.arange(ny) + 0.5) / k - 0.5
    xx = (np.arange(nx) + 0.5) / k - 0.5
    Y, X = np.meshgrid(yy, xx, indexing="ij")
    return map_coordinates(a, [Y, X], order=1, mode="nearest")


def _eta_faces(H, nz, dz0):
    """Stretched eta faces 0..H with first thickness dz0 and geometric growth (ratio found by bisection)."""
    if nz * dz0 >= H:
        return np.linspace(0.0, H, nz + 1)
    lo, hi = 1.0 + 1e-9, 3.0
    for _ in range(200):
        r = 0.5 * (lo + hi)
        s = dz0 * (r ** nz - 1.0) / (r - 1.0)
        lo, hi = (r, hi) if s < H else (lo, r)
    d = dz0 * r ** np.arange(nz)
    f = np.concatenate([[0.0], np.cumsum(d)])
    return f * (H / f[-1])


# --------------------------------------------------------------------------------------------------------------------
# multigrid pieces for A = D C D^T on a (nz, ny, nx) cell grid
class _Level:
    def __init__(self, cx, cy, cw):
        # cx (nz, ny, nx+1), cy (nz, ny+1, nx), cw (nz+1, ny, nx); cw[0] = 0 (ground), cw[nz] = lid face (mu = 0 there)
        self.cx, self.cy, self.cw = cx, cy, cw
        self.shape = (cw.shape[0] - 1, cw.shape[1], cw.shape[2])
        self.diag = cx[:, :, :-1] + cx[:, :, 1:] + cy[:, :-1, :] + cy[:, 1:, :] + cw[:-1] + cw[1:]
        # Thomas factorisation of the vertical tridiagonal (diag, -cw) for every column
        nz = self.shape[0]
        a = -cw[1:nz]                                         # coupling k-1 <-> k for k = 1..nz-1
        cp = np.empty(self.shape); den = np.empty(self.shape)
        den[0] = self.diag[0]; cp[0] = a[0] / den[0] if nz > 1 else 0.0
        for k in range(1, nz):
            den[k] = self.diag[k] - a[k - 1] * cp[k - 1]
            if k < nz - 1:
                cp[k] = a[k] / den[k]
        self.a, self.cp, self.den = a, cp, den
        ny, nx = self.shape[1:]
        self.red = ((np.arange(ny)[:, None] + np.arange(nx)[None, :]) % 2 == 0)

    def apply(self, m):
        """A m."""
        r = self.diag * m
        cx, cy, cw = self.cx, self.cy, self.cw
        r[:, :, 1:] -= cx[:, :, 1:-1] * m[:, :, :-1]
        r[:, :, :-1] -= cx[:, :, 1:-1] * m[:, :, 1:]
        r[:, 1:, :] -= cy[:, 1:-1, :] * m[:, :-1, :]
        r[:, :-1, :] -= cy[:, 1:-1, :] * m[:, 1:, :]
        r[1:] -= cw[1:-1] * m[:-1]
        r[:-1] -= cw[1:-1] * m[1:]
        return r

    def line_solve(self, r):
        """Solve the vertical tridiagonal part for every column."""
        nz = self.shape[0]
        a, cp, den = self.a, self.cp, self.den
        d = np.empty_like(r)
        d[0] = r[0] / den[0]
        for k in range(1, nz):
            d[k] = (r[k] - a[k - 1] * d[k - 1]) / den[k]
        for k in range(nz - 2, -1, -1):
            d[k] -= cp[k] * d[k + 1]
        return d

    def smooth(self, x, b, order):
        for col in order:
            mask = self.red if col == 0 else ~self.red
            x += self.line_solve(b - self.apply(x)) * mask
        return x

    def coarsen(self):
        nz, ny, nx = self.shape
        if ny < 4 or nx < 4:
            return None
        Ny, Nx = (ny + 1) // 2, (nx + 1) // 2
        # x faces: coarse face J,I sits at fine face 2I; sum the 2 fine rows, halve (rediscretisation for 2 x spacing)
        fx = self.cx[:, :, ::2]
        if nx % 2 == 1:                                       # last coarse cell holds one fine column
            fx = np.concatenate([self.cx[:, :, :-1:2], self.cx[:, :, -1:]], axis=2)
        fx = np.pad(fx, ((0, 0), (0, ny % 2), (0, 0)))
        cx = 0.5 * (fx[:, 0::2, :] + fx[:, 1::2, :])
        fy = self.cy[:, ::2, :]
        if ny % 2 == 1:
            fy = np.concatenate([self.cy[:, :-1:2, :], self.cy[:, -1:, :]], axis=1)
        fy = np.pad(fy, ((0, 0), (0, 0), (0, nx % 2)))
        cy = 0.5 * (fy[:, :, 0::2] + fy[:, :, 1::2])
        cw = _restrict(self.cw)
        return _Level(cx, cy, cw)


def _restrict(a):
    """Sum over 2 x 2 horizontal aggregates (zero padding at odd edges)."""
    n0, ny, nx = a.shape
    b = np.pad(a, ((0, 0), (0, ny % 2), (0, nx % 2)))
    return b[:, 0::2, 0::2] + b[:, 1::2, 0::2] + b[:, 0::2, 1::2] + b[:, 1::2, 1::2]


def _prolong(a, shape):
    return np.repeat(np.repeat(a, 2, axis=1), 2, axis=2)[:, : shape[1], : shape[2]]


def _vcycle(levels, i, b, nu=2):
    L = levels[i]
    x = np.zeros_like(b)
    if i == len(levels) - 1:
        for _ in range(15):
            L.smooth(x, b, (0, 1)); L.smooth(x, b, (1, 0))
        return x
    for _ in range(nu):
        L.smooth(x, b, (0, 1))
    r = b - L.apply(x)
    x += _prolong(_vcycle(levels, i + 1, _restrict(r), nu), L.shape)
    for _ in range(nu):
        L.smooth(x, b, (1, 0))
    return x


def _pcg(levels, b, x0=None, tol=1e-6, maxit=200):
    L = levels[0]
    x = np.zeros_like(b) if x0 is None else x0.copy()
    r = b - L.apply(x)
    bn = float(np.sqrt((b * b).sum()))
    if bn == 0.0:
        return x, 0, 0.0
    rn = float(np.sqrt((r * r).sum()))
    if rn <= tol * bn:
        return x, 0, rn / bn
    z = _vcycle(levels, 0, r); p = z.copy(); rz = float((r * z).sum())
    it = 0
    for it in range(1, maxit + 1):
        Ap = L.apply(p)
        al = rz / float((p * Ap).sum())
        x += al * p; r -= al * Ap
        rn = float(np.sqrt((r * r).sum()))
        if rn <= tol * bn:
            break
        z = _vcycle(levels, 0, r)
        rz2 = float((r * z).sum())
        p = z + (rz2 / rz) * p; rz = rz2
    return x, it, rn / bn


# --------------------------------------------------------------------------------------------------------------------
def masscons(dem, cell, u, v, solve_cell=None, nz=20, dz0=20.0, top_agl=3000.0, alpha_v=1.0, z0=0.1,
             blend_agl=200.0, tol=1e-6, maxit=200, mu0=None, return_info=False):
    """Mass-consistent 10 m wind over `dem`. solve_cell: solve on k x k block means (k = round(solve_cell / cell))
    and add the change back on the input grid. mu0: a previous hour's multiplier (info["mu"]) as a warm start."""
    t0 = time.time()
    dem = np.asarray(dem, np.float64); u = np.asarray(u, np.float64); v = np.asarray(v, np.float64)
    k = 1 if not solve_cell or solve_cell <= cell else int(round(solve_cell / cell))
    zs, uc, vc = _block_mean(dem, k), _block_mean(u, k), _block_mean(v, k)
    dx = dy = float(cell) * k
    ny, nx = zs.shape
    H = float(zs.max()) + float(top_agl)
    ef = _eta_faces(H, nz, dz0 * H / (H - float(zs.mean())))
    deta = np.diff(ef); ec = 0.5 * (ef[:-1] + ef[1:])
    sc = (H - zs) / H                                         # column squash, (ny, nx)
    dz = deta[:, None, None] * sc[None]                      # cell thickness (nz, ny, nx)
    zagl = ec[:, None, None] * sc[None]                      # cell-centre height above ground
    prof = np.log(np.minimum(zagl, blend_agl) / z0) / np.log(10.0 / z0)
    u0 = uc[None] * prof; v0 = vc[None] * prof

    # faces: terrain at faces = mean of the neighbours (the edge face takes its cell's value)
    zsx = np.concatenate([zs[:, :1], 0.5 * (zs[:, 1:] + zs[:, :-1]), zs[:, -1:]], axis=1)       # (ny, nx+1)
    zsy = np.concatenate([zs[:1], 0.5 * (zs[1:] + zs[:-1]), zs[-1:]], axis=0)                     # (ny+1, nx)
    dzx = deta[:, None, None] * ((H - zsx) / H)[None]
    dzy = deta[:, None, None] * ((H - zsy) / H)[None]
    ux = np.concatenate([u0[:, :, :1], 0.5 * (u0[:, :, 1:] + u0[:, :, :-1]), u0[:, :, -1:]], axis=2)
    vy = np.concatenate([v0[:, :1], 0.5 * (v0[:, 1:] + v0[:, :-1]), v0[:, -1:]], axis=1)
    qx0 = dy * dzx * ux; qy0 = dx * dzy * vy
    zx = (zsx[:, 1:] - zsx[:, :-1]) / dx; zy = (zsy[1:] - zsy[:-1]) / dy                        # consistent with faces
    uw = np.concatenate([u0[:1], 0.5 * (u0[1:] + u0[:-1]), u0[-1:]], axis=0)                    # (nz+1, ny, nx)
    vw = np.concatenate([v0[:1], 0.5 * (v0[1:] + v0[:-1]), v0[-1:]], axis=0)
    W0 = -(uw * zx[None] + vw * zy[None]) * (1.0 - ef[:, None, None] / H)
    qw0 = dx * dy * W0; qw0[0] = 0.0                                                            # ground: no flux

    def div(qx, qy, qw):
        return (qx[:, :, 1:] - qx[:, :, :-1]) + (qy[:, 1:] - qy[:, :-1]) + (qw[1:] - qw[:-1])

    b = div(qx0, qy0, qw0)
    # coefficients C (face flux change per unit multiplier difference); mu = 0 on side faces and lid
    cx = dy * dzx / dx; cx[:, :, 0] *= 2.0; cx[:, :, -1] *= 2.0
    cy = dx * dzy / dy; cy[:, 0] *= 2.0; cy[:, -1] *= 2.0
    dzc = np.concatenate([np.zeros((1, ny, nx)), 0.5 * (dz[1:] + dz[:-1]), 0.5 * dz[-1:]], axis=0)
    cw = np.zeros_like(dzc); cw[1:] = dx * dy / (alpha_v ** 2 * dzc[1:])

    levels = [_Level(cx, cy, cw)]
    while True:
        nxt = levels[-1].coarsen()
        if nxt is None:
            break
        levels.append(nxt)
    use_mu0 = mu0 is not None and np.shape(mu0) == b.shape
    mu, it, rel = _pcg(levels, b, mu0 if use_mu0 else None, tol, maxit)

    # fluxes after the adjustment: q = q0 - C D^T mu
    gx = np.zeros_like(qx0); gx[:, :, 1:-1] = mu[:, :, :-1] - mu[:, :, 1:]; gx[:, :, 0] = -mu[:, :, 0]; gx[:, :, -1] = mu[:, :, -1]
    gy = np.zeros_like(qy0); gy[:, 1:-1] = mu[:, :-1] - mu[:, 1:]; gy[:, 0] = -mu[:, 0]; gy[:, -1] = mu[:, -1]
    gw = np.zeros_like(qw0); gw[1:-1] = mu[:-1] - mu[1:]; gw[-1] = mu[-1]
    qx = qx0 - cx * gx; qy = qy0 - cy * gy; qw = qw0 - cw * gw
    res = float(np.sqrt((div(qx, qy, qw) ** 2).sum())); res0 = float(np.sqrt((b ** 2).sum()))
    ua = qx / (dy * dzx); va = qy / (dx * dzy)
    du = 0.5 * (ua[0, :, 1:] + ua[0, :, :-1]) - u0[0]
    dv = 0.5 * (va[0, 1:, :] + va[0, :-1, :]) - v0[0]
    f10 = np.log(10.0 / z0) / np.log(np.minimum(zagl[0], blend_agl) / z0)                     # lowest centre -> 10 m
    du, dv = du * f10, dv * f10
    out_u = u + _upsample(du, k, u.shape); out_v = v + _upsample(dv, k, v.shape)
    if not return_info:
        return out_u, out_v
    return out_u, out_v, dict(method="masscons", iters=it, pcg_rel=rel, div_rel=res / res0 if res0 else 0.0,
                              div0=res0, seconds=time.time() - t0, grid=(nz, ny, nx), solve_cell=dx,
                              levels=len(levels), first_agl_flat=float(zagl[0].max()), mu=mu, warm=use_mu0,
                              alpha_v=alpha_v, top_m=H)


# --------------------------------------------------------------------------------------------------------------------
def micromet(dem, cell, u, v, gamma_s=0.5, gamma_c=0.5, eta=1000.0, return_info=False):
    """Liston and Elder (2006) terrain weighting of the given wind (speed weight and diverting angle)."""
    t0 = time.time()
    z = np.asarray(dem, np.float64); u = np.asarray(u, np.float64); v = np.asarray(v, np.float64)
    n = max(1, int(round(eta / cell)))
    p = np.pad(z, n, mode="edge")
    c = lambda dy_, dx_: p[n + dy_: n + dy_ + z.shape[0], n + dx_: n + dx_ + z.shape[1]]
    e2 = 2.0 * n * cell; e2d = 2.0 * np.sqrt(2.0) * n * cell
    om_c = 0.25 * ((z - 0.5 * (c(0, -n) + c(0, n))) / e2 + (z - 0.5 * (c(-n, 0) + c(n, 0))) / e2
                   + (z - 0.5 * (c(-n, -n) + c(n, n))) / e2d + (z - 0.5 * (c(-n, n) + c(n, -n))) / e2d)
    gy, gx = np.gradient(z, cell)
    slope = np.arctan(np.hypot(gx, gy))
    sp = np.hypot(u, v)
    gm = np.hypot(gx, gy)
    # cos(aspect - theta_from) = cos(angle between wind-to and the upslope direction): + on windward slopes
    cosd = np.where((gm > 0) & (sp > 0), (u * gx + v * gy) / np.maximum(gm * sp, 1e-12), 0.0)
    om_s = slope * cosd
    nz_ = lambda a: a / (2.0 * np.abs(a).max()) if np.abs(a).max() > 0 else a
    om_s, om_c = nz_(om_s), nz_(om_c)
    W = 1.0 + gamma_s * om_s + gamma_c * om_c
    # Ryan diverting angle; in bearings th_d = -0.5 Om_s sin(2 (aspect - theta)); as a counter-clockwise turn of the
    # wind-to vector this is -0.5 Om_s sin(2 (angle_up - angle_to)) (see WIND_DOWNSCALE.md for the sign working)
    ang_up = np.arctan2(gy, gx); ang_to = np.arctan2(v, u)
    turn = np.where(gm > 0, -0.5 * om_s * np.sin(2.0 * (ang_up - ang_to)), 0.0)
    s2 = sp * W; a2 = ang_to + turn
    out_u, out_v = s2 * np.cos(a2), s2 * np.sin(a2)
    if not return_info:
        return out_u, out_v
    return out_u, out_v, dict(method="micromet", seconds=time.time() - t0, eta=eta, gamma_s=gamma_s, gamma_c=gamma_c)


def downscale(dem, cell, u, v, method="masscons", **kw):
    """Switch point for run_fire.py --wind-down off|micromet|masscons."""
    if method in (None, "off"):
        return (u, v, dict(method="off")) if kw.get("return_info") else (u, v)
    if method == "masscons":
        return masscons(dem, cell, u, v, **kw)
    if method == "micromet":
        return micromet(dem, cell, u, v, **kw)
    raise ValueError(f"unknown wind-down method {method!r}")
