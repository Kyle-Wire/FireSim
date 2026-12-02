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
