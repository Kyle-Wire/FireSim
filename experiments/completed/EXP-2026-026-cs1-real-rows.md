# EXP-2026-026: C1 + crown-fire shape (CS1) on the two Pinelands DEV fires  (5-line proposal, T3, coordinator approval)

Model / component: FireSim crown fire (A25 C1 + EXP-025 CS1)   Owner: FireSim owner (Pinelands cycle 4)   Date: 2026-12-16   Status: Done: PARTIAL (night size and direction fixed; Jones Jaccard 0.446 vs 0.45)
Champion: M5 (default path bit-identical)   Bucket: DEV (Jones Road 2025, Wharton 2022; both spent on M5, C1, C1 + H2). THE-COW CPU.

**Seen before this proposal (disclosed).** EXP-025 sandbox (result appended there): C1 + CS1 burns about half of C1's 12 h area at
3.5 and 5 m/s, keeps the forward reach and follows the wind; the shrub rate AS has no brake (dropped). The real-fire prediction
below was written in EXP-025 **before** its sandbox run (28594d1) and is kept as written; the sandbox halving was seen after.
Real fires seen before: every M5, C1 and C1 + H2 row of EXP-014, 017, 018, 020 and 023.

1. **Question.** Does making C1's torching cells crown-fire shaped (RP-438 eq. 10) fix the Pinelands night overrun and the light-wind
   drift on the real fires, with the head rate unchanged? If it fails on size, the crown rate itself (or the fuels, EXP-027) is next.
2. **Prediction (from EXP-025, unchanged).** Jones Road 07:47Z area ratio 1.1-1.5 (C1 1.94); Wharton 05:54Z night pass 1.5-2.2
   (C1 2.79), Wharton overnight spread bearing error inside 20 deg (C1 -34, EXP-023 method). Added now: Jaccard at least C1's on both
   (Jones 0.41, Wharton 0.28); Jones final scar ratio 2.5-4.0 (C1 4.57, day 2 still unbraked). Confidence 50.
3. **Test.** T3, DEV, CPU on THE-COW. Exactly EXP-017's Jones Road C1 command and EXP-020's Wharton C1 command (M5 flags + `--crown-rate
   cruz05`, seeds 0-2, same inputs and wall budget) plus `--crown-lb r91c`. Scored with `scripts/pine_m5_score.py --fire jones|wharton`
   unchanged, and the EXP-023 bearing script on the saved arrivals. Wharton day 2 (burnout-affected, cycle 3) is reported, not scored.
4. **Pass line (fixed now).** "CS1 earns a candidate" if Jones Road 07:47Z ratio is 0.6-1.6 AND Jaccard >= 0.45, AND Wharton night
   ratio 0.6-1.6 with |bearing error| <= 20 deg. "Partial" if both night ratios fall inside 0.6-1.6 but a Jaccard or bearing line
   fails. Drop CS1 if neither night ratio moves below 0.8 of C1's.
5. **Cost.** About 1 CPU h wall on THE-COW (Jones C1 970 s for 3 seeds; Wharton C1 about 30-50 min for 3 seeds), cap 3 core-hours.
   No GPU, no TEST/SEALED fire. Run ids from `tools/os/runs.py` (coastal-nj, burlington-nj), `tools/os/launch.sh`, Live logs.

## Result (append only), 16 Dec 2026
Approval: coordinator inbox file on CHI main e60d6d4, recorded on THE-COW with `exp.py propose` + `exp.py approve --from-inbox`.
Runs FIRE-NJC-20261216-0006 (Jones Road) and FIRE-BUR-20261216-0009 (Wharton), through `tools/os/launch.sh`, both rc=0, all 3 seeds
inside the 55-minute budget (Jones 1391 s, Wharton 793 s). Command: EXP-017 / EXP-020 C1 exactly (M5 flags, `--crown-rate cruz05`,
`--max-minutes 55`, seeds 0-2) plus `--crown-lb r91c`.

**Deviation.** The first launch (NJC-0005, BUR-0007) ran numpy on about 8.5 cores per run (load 45 on 24 cores) and was stopped at
5 min, before any seed finished, so it would not break the 3 core-hour cap. Relaunched with `OMP_NUM_THREADS=1` (and the BLAS
equivalents); numerics unchanged, and one thread was faster than eight on the loaded machine. BUR-0008 died at launch (WSL shell
closed) and wrote nothing. Cost about 2.2 core-hours in all (1.6 in the stopped launch, 0.6 in the scored runs). No GPU.

| row | Jones 07:47Z 23 Apr: ratio / Jaccard | Jones final 40 h: ratio / Jaccard | Wharton 05:54Z 20 Jun: ratio / Jaccard | Wharton night bearing minus HRRR (EXP-023) | Wharton final (report only) |
|---|---|---|---|---|---|
| C1 (EXP-017/020/023) | 1.94 / 0.41 | 4.57 / - | 2.79 / 0.28 | -34 deg (seed 0) | 0.88 / 0.24 |
| C1 + CS1 seed 0 | 1.04 / 0.436 | 3.25 / 0.30 | 1.61 / 0.43 | +3.4 deg | 0.48 / 0.31 |
| C1 + CS1 seed 1 | 1.11 / 0.446 | 3.02 / 0.33 | 1.54 / 0.42 | +2.3 deg | 0.46 / 0.28 |
| C1 + CS1 seed 2 | 1.10 / 0.448 | 3.14 / 0.31 | 1.52 / 0.42 | +4.1 deg | 0.45 / 0.29 |
| **C1 + CS1 median** | **1.10 / 0.446** | **3.14 / 0.31** | **1.54 / 0.42** | **+3.4 deg** (bearing 145.5, observed 140.7, HRRR 142.1) | 0.46 / 0.29 |

(Area ratios and Jaccard at D 375 m, the EXP-014/020 primary. At D 750 m: Jones 0.91 / 0.53, Wharton 0.96 / 0.53.)

- **Pass line: PARTIAL.** Both night ratios are inside 0.6-1.6 (1.10, 1.54) and the Wharton bearing is inside 20 deg (+3.4), but
  Jones Road Jaccard is 0.446 against the 0.45 line (short by 0.004). Not rounded up. Drop line not met (both ratios fell well below
  0.8 of C1's: 0.57x and 0.55x).
- The chart titles say "FAIL": that is the scorer's built-in EXP-014 line, unchanged as the proposal required, not this pass line.
- **Prediction: right on every line.** Jones 1.10 (said 1.1-1.5, at the bottom edge), Wharton 1.54 (1.5-2.2), bearing within 20 deg,
  Jaccard above C1 on both (0.446 vs 0.41, 0.42 vs 0.28), Jones final 3.14 (2.5-4.0).
- Shape: the Wharton second lobe is now on the right side (south-east along the Mullica), the C1 drift is gone. Wharton still stalls
  from 20 Jun 00Z and misses the south-west widening (day 2, burnout-affected, report only). Jones still runs 3.1x over by 40 h on day 2,
  and the early 18:36Z pass is under (0.19), as with C1.
- Side read (T0, under 1 CPU min, `scripts/pine_path_fuels.py`, LF 2020, 0.2-5 km from the ignition, `exp026_wharton_path_fuels.json`):
  C1's 76-110 deg path is SH8 68 %, CBD median 0.11 kg/m3; the observed 136-146 deg path is SH8 43 %, SH3 23 %, water 14 %, CBD 0.08.
  CC 45 %, CH 15 m and CBH 1.8-2.0 m are the same on both. C1 was running along the denser-crown SH8 band; CS1 removes the round
  crown runs that let it.
- Outputs: `results/pinelands/exp026_jones_result.json`, `exp026_wharton_result.json`, `exp026_bearing.json` (`scripts/pine_cs1_bearing.py`,
  EXP-023 functions unchanged, seeds 0-2), charts `74_jones_road_c1_cs1.png`, `75_wharton22_c1_cs1.png`, run summaries in
  `results/pinelands/exp026_runs/`.

**Next proposal (for the coordinator):** CS1 stays as the crown-shape candidate. The Jones Jaccard miss is small and day 2 still
overruns on Jones and stalls on Wharton, so the next lever is the day-2 behaviour (hold and burnout on Wharton, the unbraked day-2
crown runs on Jones), not the crown rate. Confidence 70 in the night result (3 seeds agree within 0.07 ratio, two fires).
