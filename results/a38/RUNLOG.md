# A38 blind runs: run log

Model: M5 under `physics/fire/FREEZE.json` (gridzip-lab). FireSim model code equals FREEZE `code_commit` 52a2c69
(`git diff --quiet 52a2c69 HEAD -- firesim scripts/run_fire.py scripts/wind_event.py`, checked before every fire).
Flags: the FREEZE command (`--candidate M3 --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115
--hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121`),
with `--wind hrrr`, or `--wind stations` for Lahaina (A37), 72 simulated hours (A38), 8 seeds per fire.
WSL, CPU only, 8 threads, one run at a time; the wrapper kills a run if WSL's free memory drops under 3 GB.
Runs were not scored, and no perimeter, progression or damage file was opened.

## Seed splitting

A38 allows seeds to be split across runs with `--seed-start`, each run expected under 100 minutes. Almeda seed 0
ran alone as a timing run (6 min). Seeds 1-7 then ran in one process, and memory grew seed to seed. Since then
every seed runs alone (`--seeds 1 --seed-start k`), and the runs are joined with `scripts/merge_seeds.py`. Before
each run, the chain waits for 21 GB of free WSL memory.

## Memory-watchdog stops and reruns

A seed stopped by the memory watchdog never finished, and the frozen `run_fire.py` keeps nothing for it: houses
are saved only at the end of the run, and partials only when the time cap stops a run's first seed. Such a seed
is run again. A seed stopped by the 115-minute time cap is never rerun (none has been).

| Time (UTC) | Run | What happened | Kept as |
|---|---|---|---|
| 05:37-06:11 | almeda_2020_M5_72h_s1to7 (seeds 1-7 in one process) | watchdog, rc 143, 2,013 s. Seeds 1 and 2 had finished, seed 3 was running. Memory grew seed to seed | `runs/almeda_2020_M5_72h_s1to7/` (stdout, wrap) |
| 06:32-06:33 | almeda_2020_M5_72h_s1to7 (restart) | started by mistake: a script variable named `GROUPS` is reserved in bash, so the group size stayed at 7. I stopped it after 30 s. The restart cleared the first stopped run's folder in `runs/`, which deleted its arrival files for seeds 1 and 2, so the planned rerun-matches check was lost | nothing |
| 06:33-06:45 | almeda_2020_M5_72h_s1 | watchdog, rc 143, 726 s, at simulated hour 38. Another session's WindSim GPU benchmark held 7.8 GB of WSL memory | `runs/almeda_2020_M5_72h_s1_killed_mem0/` |
| 06:46:00-06:46:20 | almeda_2020_M5_72h_s1 | stopped by me about 20 s in: it started with only 17 GB free while the benchmark still held its memory, so I raised the wait to 21 GB | nothing |
| 06:46-08:56 | (chain waiting) | waiting for 21 GB of free memory until the benchmark ended | - |
| 08:56 | almeda_2020_M5_72h_s1 | rerun, rc 0, 1,362 s | `runs/almeda_2020_M5_72h_s1/` |
| 06:11-06:11 | lahaina_2023_am_M5_72h_s0 | I stopped it 9 s after it started, while stopping the chain. Started again later from scratch | nothing |

No other run stopped: Eaton and Palisades had no watchdog stop and no capped seed. The chain finished at 2026-11-30T23:48:30Z. Commit 3994e57's message says "8 seeds" for Almeda, but it held only seed 0 and the stopped
seeds 1-7 run. The full 8-seed Almeda record is commit cee52b8.

## Fires

| Fire | Seeds finished | Seconds per seed | Time-capped seeds | Seeds at the box edge (sim. hour) | F1 cells with no rule | Commit |
|---|---|---|---|---|---|---|
| Almeda 2020 | 0-7 | 266-1,617 | none | none | 23,787 (21.4 km²) | cee52b8 |
| Lahaina 2023 AM | 0-7 | 270-296 | none | none | 0 | 8abf5cc |
| Lahaina 2023 PM | 0-7 | 310-356 | none | none | 0 | c6b39c8 |
| Smokehouse Creek 2024 | 0-7 | 821-882 | none | all 8 (23.5-24.5 h) | 0 | a645661 |
| Eaton 2025 | 0-7 | 3,191-3,940 | none | none | 3,453 (3.1 km²) | 01cebf1 |
| Palisades 2025 | 0-7 | 852-1,475 | none | none | 0 | 356d82b |

Source: `runs_record.json` (`scripts/blind_run_record.py`). The arrival files stay in `runs/`; their sha256 hashes are in that file.

This log was completed and pushed before any outcome (perimeter, progression or damage record) of a blind fire was read (A36 step 3).
