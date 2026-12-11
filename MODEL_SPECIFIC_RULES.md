# FireSim — model-specific development rules

Under the SPARC Labs Universal Model Development & Experimentation Standard v1.0 (project rule 8, adopted 11 Dec 2026):
`docs/standards/MODEL-DEV-STANDARD.md` in climate-home-inspection. Read it, then `STATUS.md`, then this file, before
changing the model or launching a run. `README.md` (residual gate directive, cite only opened sources) and
`docs/FAST-LOOP.md` still apply. The default branch is `claude/project-thread-duioh2` (no `main`).

## 1. The champion

- **Champion = M5** on the default branch (the model scored in cycle 2; nothing has been kept since). Candidates live
  behind options whose default is M5 bit for bit.
- Written fresh; no third-party model code. Every constant states its source.

## 2. Test tiers for FireSim

| Tier | What it means here | Where |
|---|---|---|
| T0 | Imports, units, fuel-table integrity, input checks | `pytest -q` |
| T1 | Published tables and exact cases: Rothermel against GTR-371 Table 17 digit for digit, crown within 2 %, level-set closed cases | `tests/test_rothermel.py`, `tests/test_published.py`, `sandbox/CASES.md` |
| T2 | One process in a made-up scene: ember transport and house ignition cases, town fuel front pace, wind downscaling (WD-S1), WUI fuel map strip (WUI-S1), planted ember recovery (EC-S1) | `sandbox/`, `docs/research/` |
| T3 | Processes together on spent fires, short windows, CPU | fast loop on DEV fires (Marshall, East Troublesome, Almeda) under the one-line rule in `docs/FAST-LOOP.md` |
| T4 | Full real-fire runs, frozen config, against M5 | the seven calibration fires (now DEV, a rehearsal), `scripts/ember_cal.py` searches |
| T5 | Fresh fires never opened | A42 blind set (10 fires drawn by seed, TEST) + SEALED, one look, keep rule pushed first |

Fire runs are CPU (THE-COW or AWS); the GPU stays with flood. "Heavy" = any run over an hour (real-fire searches take
13-20 h). They need an EXP id (`FireSim/EXP-YYYY-NNN`) approved with climate-home-inspection `tools/exp/exp.py`
(coordinator up to the equivalent of ~2 GPU h of THE-COW time; Kyle above; CPU runs are checked with `exp.py gate` by
the agent, not by a script), a SPARC Live log (`~/sparc-live/logs/Fire--<name>.log`) and a pinned worktree.

## 3. Verification areas and measurable checks

- Energy and fuel consumption: Rothermel reaction intensity and heat per unit area against published tables.
- Fuel characteristics and moisture: live-fuel moisture (A47), curing map (dropped in cycle 1), WUI fuel map (#1).
- Rate of spread, wind and slope: published pace ranges (town front 37-111 min/km), WD-S1 valley turning.
- Embers and house ignition: planted recovery (EC-S1), house bits against the fire's base rate, house AUC.
- Perimeter evolution: burned-area overlap (Jaccard) against mapped outlines with true time stamps; fire size ratio.
- Numerical stability: level-set closed cases at 5 m and 30 m.

## 4. Data buckets

DEV: Camp, Tubbs, Eaton, Palisades (tune), Marshall, East Troublesome, Almeda (fast loop), the five 1 Dec blind fires
(spent). TEST: A42 (10 fresh fires, unopened). SEALED: kept apart for the launch gate. Outlines with false time stamps
are not scored as progress (cycle 1 triage).

## 5. Diagnostics, regression, verification

`results/error_tables/*.npz` per-pixel residuals with a sidecar (group = fire; tiles for per-pixel chance checks).
No lead without `physlib.residuals.gate`. Inputs before physics: fuel map, weather (HRRR runs 10-15 deg clockwise at
Almeda), ignition time and outline. Accepted changes add a sandbox case and a pytest and keep the default path
bit-identical. Independent verification for T4 and up and for anything that reaches a report (the report's wildfire
section, CHI D99, uses open-data profiles and no FireSim score).
