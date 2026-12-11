# Wind downscaling for FireSim: research, design and first sandbox (11 Dec 2026)

Status: CPU prototype `firesim/winddown.py`, sandbox WD-S1 run (`sandbox/CASES.md`, `sandbox/REPORT.md`). No real-fire run.
Not wired into `scripts/run_fire.py`; the wiring is designed below.

## 1. The problem

FireSim takes HRRR's 3 km hourly 10 m wind (`firesim/real.py`, `Fire._hrrr_at`) interpolated on a 600 m lattice and copied
to the 30 m grid (`Fire.wind`, `step = 20`). At 3 km HRRR does not resolve the terrain that steers wind at the scale of a
fire: ridge-top speed-up, lee shelter, or the turning of flow along a narrow valley. What we have seen so far:

- East Troublesome got much better with the whole wind scaled by 1.175 (FL1: house AUC 0.52 to 0.71, bits −0.258). That
  is a uniform factor, not terrain, but it says ET's spread is wind-limited.
- Almeda ran down the narrow Bear Creek valley under strong down-valley wind. The valley axis near the origin runs about
  309°. Medford ASOS (MFR) gusted to 34 kt while HRRR read about 5 m/s (FAST-LOOP, "Wind frame check").
- A 16° rightward lean of the model fire was traced to a frame mix-up in the read scripts (LANDFIRE grid north against
  true north), not to the HRRR wind (FAST-LOOP, "Wind frame check", 11 Dec). This design does not assume a 16° HRRR
  direction error. It aims at valley channelling and terrain speed.

The constraints: CPU only (the GPU belongs to flood), minutes per fire-hour on a 60 km box at 30-100 m, our own code,
open data only.

## 2. Options

### 2.1 Mass-consistent diagnostic models (Sherman 1978; WindNinja)
- **Method.** Find the wind closest to a first-guess field (from NWP or stations) that conserves mass over the terrain.
  Forthofer et al. 2014 (Part I) state the functional E = ∫ α1²(u−û)² + α1²(v−v̂)² + α2²(w−ŵ)² dΩ with ∂ui/∂xi = 0,
  which gives u = û + (1/2α1²)∂λ/∂x (similarly for v, w) and an elliptic equation for λ. They solve it with finite elements
  and conjugate gradients and set α1 = α2 = 1. Sherman 1978 (J. Appl. Meteor. 17, 312-319, the MATHEW code) is the
  standard origin. I opened only papers that cite it (Forthofer 2014; the LLNL 1997 preprint by Chan and Sugiyama; the OSTI
  record of the finite-element MATHEW analogue), not Sherman's own paper.
- **Stability weight.** The ratio of the horizontal to the vertical weight decides whether the adjustment sends flow over
  terrain (vertical change cheap) or around it (horizontal change cheap). Chan and Sugiyama say the differential weighting
  "reflect[s] atmospheric stability". Oettershagen et al. (ETH, arXiv 1712.03608) give α = α_h²/α_v² and cite Sherman's
  typical α ≈ 10⁻⁴. Conventions differ between papers. In our code `alpha_v` = α_v/α_h, where 1 is neutral and a larger
  value is more stable.
- **WindNinja** (USFS Missoula Fire Sciences Lab) is the fire-community implementation. Its native solver is
  mass-conserving, with an optional momentum solver built on OpenFOAM. It runs in "seconds to a few minutes" on a laptop,
  against 30-90 min for the momentum model (Forthofer 2014).
- **Licence.** WindNinja's `LICENSE` (GitHub firelab/windninja): the code written by federal employees is public domain
  (17 U.S.C. § 105). Outside contributions are under a BSD licence (© The WindNinja Authors). Both allow commercial use. It
  bundles or links third-party code (Boost, GDAL, NetCDF, Qt, OpenFOAM 2.2.x). OpenFOAM is GPL, so the momentum solver
  path is not something to copy. **We read no WindNinja code.** The prototype is written from the published equations.

### 2.2 Terrain-exposure corrections
- **MicroMet** (Liston and Elder 2006): the speed weight is W = 1 + γs Ωs + γc Ωc. Ωs is the terrain slope in the wind
  direction and Ωc is the curvature at length scale η (about half the dominant topographic wavelength). Both are scaled to
  [−0.5, 0.5] by the domain's extreme. γ runs from 0 to 1, and 0.5 gives slope and curvature about equal weight; calibrated
  values were 0.58 and 0.42. The direction is diverted by θd = −0.5 Ωs sin(2(aspect − θ)), after Ryan 1977. The cost is
  nothing (a few stencils). Licence: we use only the paper's equations, and MicroMet's own code licence was not checked.
- **Winstral Sx** (Winstral et al. 2002; Winstral and Marks 2002): the maximum upwind slope along a search vector, averaged
  over an angular window. Negative is exposed, positive is sheltered (SMRF documentation, © USDA ARS). It was built to
  redistribute snow from station winds. SMRF notes it works with stations, not atmospheric models. I did not open the
  original papers, so the search distance and window are not given here.
- **Linear hill theory and its rules of thumb** (Jackson and Hunt 1975, cited via Walmsley and Taylor 1996; Taylor and Lee
  1984): the fractional speed-up at the crest is ΔS = B h/L, with B = 2 for 2-D ridges, 0.8 for escarpments and 1.6 for 3-D
  hills. With h negative, the same rule gives the speed-down across valleys. L is the distance from the crest to the upwind
  half-height point. The rules are valid for h/L ≤ 0.5, slopes ≤ 0.35, L from 0.1 to 2 km, near-neutral wind above about
  6 m/s, and not for major mountain ranges. Separation is likely for slopes above 0.3. Valley wind directions may differ
  from the flow above by 20-30°. On Askervein the guideline gave 0.85 at 10 m at the hilltop, against about 0.87 measured
  (Walmsley and Taylor 1996).

### 2.3 How fire models do it
- **FARSITE and FlamMap** run WindNinja inside the program (FlamMap help, "Wind Vectors"). FARSITE runs one WindNinja
  solution per weather record. The WindNinja resolution is typically 2-3 × the landscape cell, with fewer than 200,000
  cells advised when memory is short. Diurnal slope flow can be added and matters only in light wind.
- **WRF-SFIRE** (Mandel, Beezley and Kochanski 2011, GMD 4:591) interpolates the atmospheric wind horizontally to the fire
  mesh and vertically to midflame height on a log profile. It does no separate terrain downscaling, because the terrain is
  resolved by the atmosphere at about 60 m or finer, with a fire mesh about 10 × finer. SFIRE is public domain, but this
  route needs a coupled LES, which is far beyond the CPU budget.
- **NWCG PMS 437**, "Estimating winds for fire behavior": WindNinja gives gridded winds. It lists acceleration over and
  around isolated peaks, gap (venturi) acceleration in the exit region, and night inversions that keep general winds off
  valley floors.

### 2.4 Skill numbers known (versus NWP alone)
- **Wagenbrenner et al. 2016** (ACP 16:5229), Big Southern Butte (5 km, 800 m relief, 53 anemometers at 3 m), WindNinja
  initialised from each model at 30 m. NWP-alone figure first, downscaled in parentheses:
  - HRRR speed bias −0.40 (−0.14) m/s, RMSE 2.52 (2.47) m/s.
  - Externally driven (high-wind) periods: HRRR speed RMSE 3.17 (2.59) m/s, bias −0.94 (−1.03).
  - NAM 12 km: RMSE 2.31 (2.04), externally driven 3.06 (2.48).
  - Direction RMSE barely moved: HRRR 80° (76°).
  - Gains were on ridges and windward slopes. Lee-side over-prediction in high wind was not fixed, and lee recirculation
    was missed.
- **Forthofer et al. 2014**, Askervein: mass-conserving speeds within 30 % except the lee (errors up to 150 %), against 10 %
  and 32 % for the momentum model. On Waterworks Hill the mass-conserving model under-read hilltops.
- **Fovell and Capps 2025** (Atmosphere 16:16), HRRRv4 against stations:
  - ASOS is nearly unbiased (station-mean bias +0.11 m/s).
  - HRRR over-predicts RAWS by almost 40 %, with about 90 % of 2,138 stations over-forecast. RAWS sit at 6.1 m, often
    sheltered (mean grid z0 0.39 m against 0.29 m for ASOS).
  - The windiest stations are under-predicted in every network.
  - So a station check must handle RAWS exposure before it credits a downscaler.
- I found no published RAWS skill table for HRRR plus WindNinja on wildfire days. Our station check would be new evidence.

## 3. Recommendation: build the mass-consistent solver first (`masscons`)

- It is the only CPU-cheap method that both conserves mass and turns flow along valleys. It is the method fire agencies
  already run (FARSITE and FlamMap through WindNinja), and the method has a measured HRRR skill gain on ridges
  (Wagenbrenner 2016).
- MicroMet is near-free but failed the sandbox on what matters for Almeda-type fires. Because of its domain-extreme scaling,
  its crest speed-up does not depend on hill height, and its valleys slow down whichever way the wind blows. It never turns
  flow on a flat valley floor. Keep it only as a baseline arm.
- Sx is a shelter index built for snow and station-driven use, and has no direction model. It is a candidate term for the
  compressor's lead search (gridzip-lab `physlib/terms.py`), not an engine.
- Momentum CFD (WindSim LBM/RANS, or WindNinja's OpenFOAM path) stays as the GPU route (W3), for when the GPU is free.

## 4. The prototype (`firesim/winddown.py`)

`downscale(dem, cell, u, v, method="masscons"|"micromet"|"off", **kw) -> (u, v)`. The grid follows real.py: row 0 is south,
and u, v are the +x and +y components.

masscons, as built:
- **Grid.** Terrain-following (Gal-Chen) coordinates z = zs + η(H − zs)/H, with a flat lid H = max terrain + 3 km. There
  are 20 levels, the first 20 m thick over mean terrain, growing geometrically. Staggered volume fluxes sit on x, y and η
  faces.
- **Penalty.** It is put on the contravariant vertical velocity W = w − u ∂z/∂x|η − v ∂z/∂y|η rather than on w. This is a
  stated simplification: it keeps the operator a 7-point SPD stencil, and it differs from the true w penalty only on steep
  slopes.
- **Boundaries.** Ground: no flux. Sides and lid: λ = 0 (flow through).
- **Initial field.** A log profile (z0 0.1 m) up to 200 m above ground, constant above, scaled to the given 10 m wind. Both
  are stated choices, not fitted.
- **Solver.** Conjugate gradients with a geometric multigrid V-cycle as preconditioner: horizontal 2 × 2 coarsening,
  red-black column-line Gauss-Seidel. It converges in 5-7 iterations to 1e-6 whatever the grid size.
- **Output.** The input 10 m wind plus the change found at the lowest cell centre, taken to 10 m with the log ratio. The
  change is computed on `solve_cell` blocks (for example 90 m on the 30 m grid) and interpolated back bilinearly.
- **Warm start.** `info["mu"]` from the previous hour can be passed as `mu0`.
- **Cost.** 60 km × 60 km at 100 m (600 × 600 × 20 = 7.2 M cells): 20 s cold and 15 s warm, single process, 2.2 GB peak.
  At 90 m (667 × 667) expect about 25 s per fire-hour. At 30 m (2000 × 2000 × 20 = 80 M cells) memory would be about 20 GB,
  so do not solve at 30 m.
- **What it cannot do.** It has no momentum, so no lee separation and no recirculation. It is neutral, with no thermal slope
  flow and no stratified dynamics: no downslope windstorm, no hydraulic jump, no gap jet. On flat ground it returns its input
  exactly.

micromet: Liston and Elder's weights and Ryan's diverting angle as above, with γs = γc = 0.5 and η = 1000 m (stated
choices). The bearing-to-math-angle sign working is in the code comment: the diverting term becomes a counter-clockwise turn
of −0.5 Ωs sin(2(angle_upslope − angle_wind_to)).

Tests: `tests/test_winddown.py` (5 pass). They cover off as identity, flat terrain unchanged, mass residual, warm start and
block solve, and micromet.

## 5. Sandbox WD-S1: verdict

Rules were fixed before coding (CASES.md, 11 Dec 02:15Z). The full table is in REPORT.md.

masscons at alpha_v = 1 passes 7 of 8 parts:
- 2-D ridge: ΔS 0.217 against the Taylor and Lee guideline of 0.30.
- 3-D hill: 0.171 against 0.24.
- Height scaling: 2.03.
- Valley with flow along the axis: unchanged.
- Valley with flow across the axis: floor 0.64 ×, windward crest 1.78 ×.
- Mass residual: 6e-7.
- Runtime: 20 s.

It **fails C30 by 0.4°**: a 30° off-axis inflow leaves the valley floor 20.4° off the axis, against a rule of ≤ 20°.

MicroMet fails 4 of 6 parts (height scaling 1.00, floor slow-down along the axis, floor shelter across, no turning).

## 6. What a 30° off-axis inflow does in a 2-4 km valley with 300-600 m relief

The coordinator asked for this. It comes from the WD-S1 valley and the post-hoc sweep (REPORT.md); the sweep is
exploration, not a rule.

- **Mass-consistent model, neutral (alpha_v = 1).** The floor turns toward the axis by about 6-13°: 23.7°, 20.4° and 16.8°
  off the axis for relief of 300, 450 and 600 m with crests 4 km apart. A narrower valley turns more: 11.7° off with crests
  2 km apart. The mechanism is the speed-down of the cross-valley component (Taylor and Lee's 2h/L with h negative). The
  along-valley component is untouched, because in a long straight valley nothing varies along the axis, so the adjustment
  cannot change it.
- **Stable (alpha_v 1.5-3).** The turning becomes near-complete (alpha_v 2 at 600 m relief: 3.9°; alpha_v 3 at 450 m:
  1.7°). Above that it overshoots past the axis, which is unphysical. So in this method, channelling is a stability setting,
  and the method does not know the stability. Taylor and Lee's observed 20-30° valley-versus-aloft difference sits within
  this range.
- **MicroMet.** No turning on the valley floor (Ωs = 0 there). Only the side slopes divert.
- **For Almeda.** If HRRR's flow is 10-20° off the Bear Creek axis (309° against 320-330°, before the frame correction is
  settled), neutral masscons would remove about a third of that and a stable setting nearly all of it. Neither raises the
  floor speed: at neutral the floor is always at or below the inflow. The speed shortfall (MFR gusts 34 kt against HRRR
  about 5 m/s) is not a terrain-weight problem. It points to gust or momentum mixing (the existing `--gust-share`, the HRRR
  80 m wind) or stratified gap and downslope flow, which needs a momentum solver.

## 7. Wiring design for `scripts/run_fire.py` (not done; no edit made)

- **Flags.** `--wind-down off|micromet|masscons` (default `off`), `--wind-down-alpha 1.0`, `--wind-down-cell 90`. The
  switch requires `--wind hrrr` and refuses `--windsim` (W3 already replaces the surface wind in its sub-domain).
- **`firesim/real.py`.** Add `Fire.use_wind_down(method, alpha_v, solve_cell)`, which stores the settings and clears
  `_cache` and `_coarse`. In `Fire.wind()`, only when `level is None` and the switch is on:
  - Interpolate the 600 m lattice to the 30 m grid bilinearly rather than with `up()`'s block copy. Block steps would read
    as false divergence.
  - Run `winddown.downscale(self.elev, self.res, ux, uy, method, solve_cell=..., alpha_v=..., mu0=self._wd_mu)` in the
    LANDFIRE grid frame. `elev` and the wind already share that frame after `wx.to_grid`, and the solver needs no true
    north.
  - Keep `self._wd_mu` for the next hour's warm start, then apply `scale` and `turn_deg` as now.
  - When the switch is off the branch is never entered, so it is bit-identical (check on Marshall seed 0, as FL9 did).
- **Cache.** The wind does not depend on seed. Write `runs/winddown/<fire>_<method>_<alpha>_<cell>.npz` (hourly u, v on
  30 m) once and reuse it for every seed and variant. That is about 25 s × fire-hours, for example 10 min for Almeda's
  24 h, once.
- **Ember wind.** Leave the ember wind (`--ember-wind 80/850`) undownscaled: the method is a surface-layer correction.
- **Records.** Record `wind_down`, `alpha_v`, `solve_cell`, CG iterations and the mass residual in `result.json`.
  `hrrr_vs_stations()` gains a downscaled column, read at each station's own cell.

## 8. Next step: station check on the DEV fires (no fire run)

Before any fire run, score HRRR against downscaled HRRR at the RAWS and ASOS stations already in each config. That means
Almeda (MFR and the nearby RAWS), Marshall and East Troublesome. Use
every hour of each fire window.

- **Write the rule first.** Speed bias, RMSE and vector RMSE per station and pooled, with the station as the unit.
  Baselines: HRRR alone, HRRR × the FL1 scale, MicroMet.
- **RAWS exposure.** Correct RAWS at 6.1 m with Fovell and Capps's log adjustment, stated in advance, or score ASOS and
  RAWS apart.
- **alpha_v.** Choose it on these DEV stations only (for example 1, 2, 3), and fix it before any fire score.
- **Pass suggestion.** Pooled vector RMSE down ≥ 10 % with no station-type worse. Then the fast-loop row: an FL entry with
  `--wind-down masscons`, 4 seeds, the one-line rule.
- **Compressor first.** The repo directive applies: add the terrain-exposure terms (crest ΔS = 2h/L, Sx, curvature,
  valley-axis alignment) to gridzip-lab's term library and run them against the wind residuals before tuning alpha_v.

## Sources opened
- Forthofer, Butler, Wagenbrenner 2014, IJWF 23:969 (Part I), USFS copy: https://fs.usda.gov/rm/pubs_other/rmrs_2014_forthofer_j001.pdf
- Wagenbrenner et al. 2016, ACP 16:5229: https://acp.copernicus.org/articles/16/5229/2016/acp-16-5229-2016.pdf
- WindNinja licence: https://raw.githubusercontent.com/firelab/windninja/master/LICENSE ; repo: https://github.com/firelab/windninja
- Liston and Elder 2006 (MicroMet), USFS copy: https://research.fs.usda.gov/download/treesearch/26813.pdf
- Taylor and Lee 1984, Climatological Bulletin 18(2): https://www.cmosarchives.ca/CB/cb1802.pdf
- Walmsley and Taylor 1996, BLM (Askervein review): https://data-ww3.ifremer.fr/BIB/Walmsley_Taylor_BLM1996.pdf
- Lubitz and White 2007, JWEIA 95:639: https://research.engineering.ucdavis.edu/wind/wp-content/uploads/sites/17/2014/03/lubitz-2007.pdf
- Chan and Sugiyama 1997, LLNL UCRL-JC-125035: https://narac.llnl.gov/sites/narac/files/2024-02/UCRL-JC-125035.pdf
- OSTI record, finite-element analogue of MATHEW: https://www.osti.gov/biblio/6866652
- Oettershagen et al., arXiv 1712.03608: https://arxiv.org/pdf/1712.03608
- Mandel, Beezley, Kochanski 2011, GMD 4:591: https://gmd.copernicus.org/articles/4/591/2011/gmd-4-591-2011.pdf
- FlamMap help, Wind Vectors: https://owfflammaphelp62.firenet.gov/FileTypes/Wind_Vectors.htm
- NWCG PMS 437, Estimating winds for fire behavior: https://nwcg.gov/publications/pms437/weather/estimating-winds-for-fire-behavior
- Fovell and Capps 2025, Atmosphere 16:16: https://www.mdpi.com/2073-4433/16/1/16
- SMRF wind models (Winstral Sx description): https://smrf.readthedocs.io/en/latest/user_guide/wind_models.html

Cited only through the sources above, and not opened: Sherman 1978; Jackson and Hunt 1975; Winstral et al. 2002; Winstral
and Marks 2002; Ryan 1977.
