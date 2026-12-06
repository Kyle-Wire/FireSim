"""Protocol A52 fix F4 (S2): house loss probability calibrated on the model's lit share and distance to wildland.

Provenance: written fresh. p = sigmoid(a + b logit(clip(lit share, 0.01, 0.99)) + c ln(1 + d / 100 m)), d = distance
from the house to the nearest burnable non-urban fuel cell (B2's reading), fitted by maximum likelihood (A52 section 2,
FireSim sandbox/CASES.md "Fix S2"). Off: S1, p = s x lit share (structures.loss_given_lit).
"""
import numpy as np
from scipy.optimize import minimize

LO, HI = 0.01, 0.99


def features(lit_share, d_wild_m):
    l = np.clip(np.asarray(lit_share, float), LO, HI)
    return np.c_[np.ones(len(l)), np.log(l / (1 - l)), np.log1p(np.asarray(d_wild_m, float) / 100.0)]


def p_s2(theta, lit_share, d_wild_m):
    return 1.0 / (1.0 + np.exp(-features(lit_share, d_wild_m) @ np.asarray(theta, float)))


def fit_s2(lit_share, d_wild_m, y, weights=None):
    X = features(lit_share, d_wild_m); y = np.asarray(y, float)
    w = np.ones(len(y)) if weights is None else np.asarray(weights, float)

    def nll(t):
        z = X @ t
        return float(np.sum(w * (np.logaddexp(0, z) - y * z)))

    def grad(t):
        p = 1 / (1 + np.exp(-(X @ t)))
        return X.T @ (w * (p - y))
    return minimize(nll, np.zeros(3), jac=grad, method="BFGS").x


def fit_s1(lit_share, y, weights=None):
    """One share s: p = s x lit share, maximum likelihood over s in (0, 1]."""
    l = np.asarray(lit_share, float); y = np.asarray(y, float); w = np.ones(len(y)) if weights is None else np.asarray(weights, float)
    grid = np.linspace(0.001, 1.0, 1000)
    ll = [np.sum(w * (y * np.log(np.clip(s * l, 1e-4, 1)) + (1 - y) * np.log(np.clip(1 - s * l, 1e-4, 1)))) for s in grid]
    return float(grid[int(np.argmax(ll))])


def bits(p, y):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4); y = np.asarray(y, float)
    return float(-np.mean(y * np.log2(p) + (1 - y) * np.log2(1 - p)))
