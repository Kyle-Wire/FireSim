# A41 run log: N1 seeds rerun, and M5 seeds capped

run.sh reruns a seed whole when it ends without a result (the 115-minute cap included); the M5 runs kept a capped seed as a partial result. A rerun uses the same seed number, so the same random draws: only wall time differs. Written by `scripts/a41_runlog.py`.

| Fire | N1 seed | Try | Cause | Simulated hour at stop | Kept try, seconds | Any M5 seed capped on this fire |
|---|---|---|---|---|---|---|
| marshall_2021 | none | - | - | - | - | none (runs/marshall_M3_14h_hrrr_g0_road0_E0_H3E3F1_ens8 (one 8-seed run)) |
| east_troublesome_2020 | none | - | - | - | - | none (runs/et_M3_43h_hrrr_g0_road0_E0_H3E3F1_ens8 (one 8-seed run)) |
| almeda_2020 | none | - | - | - | - | none (results/a38/almeda_2020/runs (8 one-seed runs)) |
| tubbs_2017 | none | - | - | - | - | none (runs/tubbs_M3_44h_hrrr_g0_road0_E0_H3E3F1_ens8 (one 8-seed run)) |
| camp_2018 | none | - | - | - | - | none (runs/camp_M3_24h_hrrr_g0_road0_E0_F1_ens8 (one 8-seed run)) |
| eaton_2025 | 2 | 1 | 115-minute cap | 63.7 | 3530.3 | none (results/a38/eaton_2025/runs (8 one-seed runs)) |
| eaton_2025 | 6 | 1 | memory watchdog stop (WSL MemAvailable under 3 GB; run.sh kills the seed) | - | not yet | none (results/a38/eaton_2025/runs (8 one-seed runs)) |
| palisades_2025 | none | - | - | - | - | none (results/a38/palisades_2025/runs (8 one-seed runs)) |

## Pauses

- 1 Dec 2026 21:58Z to about 2 Dec 01:47Z: WSL disk compaction. `pause_at_boundary.sh` wrote the shared hold after Camp seed 5 was saved; the chain was relaunched after (log `run_resume.log`). No seed was cut.
- 2 Dec 2026 17:07Z: Eaton seed 6 stopped by the memory watchdog when another session's WindSim benchmark took WSL memory; run.sh waited at its gate for 21 GB free and reruns the seed.
- 3 Dec 2026 09:00Z to 21:00Z (planned, coordinator note 2 Dec 19:04Z): no new seeds while an InSAR run needs about 18 GB. `pause_window.sh` lets a running seed finish (or the memory watchdog stop it, preferred over InSAR), stops run.sh before the next seed, and relaunches it at 21:00Z (log `run_resume2.log`). The shared no-wsl hold is not used, so InSAR is not blocked.
- 3 Dec 2026 21:00Z: the relaunch refused at run.sh's own seal ("model code moved beyond A41", run_resume2.log): HEAD now carries the A43/A44 U1 option code (firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv; defaults unchanged), and run.sh allows only firesim/structures.py to differ from FREEZE. Nothing has run since; Eaton seeds 6-7 and Palisades 0-7 wait for a decision (owner made flood the single priority on 3 Dec).
- 4 Dec 2026 (coordinator note 13:01Z): seal widened to allow firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv and scripts/run_fire.py. Checked first: run.sh passes no --urban-fuel; since the last A41 seed's commit (b2ba7e9) these files only add the --urban-fuel option (use_urban_fuel, applied only when the flag is given), the result fields that record it, and FM9 as fuel number 9 in the fuel table, a number no LANDFIRE FBFM40 cell carries (codes 91-99 and 101-204). So the command's path is unchanged; nothing was rerun to show it. Chain relaunched the documented way (log run_resume3.log).
