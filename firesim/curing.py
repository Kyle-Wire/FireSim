"""Protocol A52 fix F2 (C1): grass curing coefficient.

Provenance: written fresh. phi_C = 0 for curing C < 20 %, else 1.036 / (1 + 103.989 exp(-0.0996 (C - 20))), the CSIRO
grassland curing function of Cruz et al. 2015 (Int. J. Wildland Fire 24: 838-848), as relayed in the A52 plan (CSIRO
SPARK model library). It multiplies the spread rate of grass (GR, 101-109) and grass-shrub (GS, 121-124) cells; which
fuel models count as "herbaceous" is a stated choice of the FireSim thread (A52 fix F2).
"""
import numpy as np

GRASS_MODELS = tuple(range(101, 110)) + tuple(range(121, 125))


def phi_c(curing_pct):
    c = np.asarray(curing_pct, np.float64)
    with np.errstate(over="ignore"):
        v = 1.036 / (1.0 + 103.989 * np.exp(-0.0996 * (c - 20.0)))
    return np.where(c < 20.0, 0.0, v)
