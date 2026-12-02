"""Protocol A43 setting U1: burnable town fuel.

Provenance: written fresh for FireSim (2 Dec 2026). Moran et al. 2025 (Int. J. Wildland Fire 34, WF24132) note that
Rothermel systems treat towns as non-burnable (FBFM 91) and give Anderson FM9 (hardwood litter) as the nearest stock fuel
model to their burnable urban model. U1 burns FBFM 91 cells as FM9 where LANDFIRE's existing vegetation type (EVT) is
named Developed-Low Intensity, Developed-Medium Intensity or Developed-Open Space. Developed-High Intensity, roads, water,
snow and barren stay non-burnable. The rule is by EVT name, because EVT codes differ between LANDFIRE versions.
FM9's parameters live in firesim/data/urban_fuels.csv with their sources.
"""
import csv, glob, os
import numpy as np

U1_NAMES = ("Developed-Low Intensity", "Developed-Medium Intensity", "Developed-Open Space")
FM9 = 9


def _evt_raster(fire):
    lf = os.path.join(fire.dir, "landfire")
    hits = sorted(glob.glob(os.path.join(lf, "*EVT*.tif")))
    hits = [h for h in hits if "EVC" not in os.path.basename(h) and "EVH" not in os.path.basename(h)]
    if not hits:
        raise FileNotFoundError(f"U1 needs a LANDFIRE EVT raster in {lf}")
    return hits[-1]


def _names(data_root, legend=None):
    """EVT value -> name from a LANDFIRE EVT legend CSV (VALUE, EVT_NAME)."""
    from .fuel_disturbance import FRDB, EVT_LEGEND
    path = legend or os.path.join(data_root, *FRDB, EVT_LEGEND)
    out = {}
    for r in csv.DictReader(open(path, newline="")):
        try:
            out[int(float(r["VALUE"]))] = r["EVT_NAME"].strip()
        except (ValueError, KeyError):
            pass
    return out


def town_mask(fuel, evt, names, which=U1_NAMES):
    """Cells that U1 makes burnable: FBFM 91 and EVT name in `which`."""
    codes = [v for v, n in names.items() if n in which]
    return (np.asarray(fuel) == 91) & np.isin(evt, codes)


def apply(fire, data_root, legend=None):
    from .fuel_disturbance import _read
    from .rothermel import BY_NUMBER
    if FM9 not in BY_NUMBER:
        raise RuntimeError("FM9 is not loaded: fill its 1-h SAV in firesim/data/urban_fuels.csv from a quoted source")
    path = _evt_raster(fire)
    evt = _read(fire, path)
    names = _names(data_root, legend)
    m = town_mask(fire.fuel, evt, names)
    by = {n: int(((np.asarray(fire.fuel) == 91) & np.isin(evt, [v for v, k in names.items() if k == n])).sum()) for n in U1_NAMES}
    fire.fuel = np.where(m, FM9, fire.fuel)
    return dict(evt_raster=os.path.basename(path), cells_91=int((np.asarray(fire.fuel) == 91).sum() + m.sum()),
                cells_made_fm9=int(m.sum()), by_evt_name=by)
