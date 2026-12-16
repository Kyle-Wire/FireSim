# EXP-2026-017: the Cruz 2005 crown rate (setting C1) on Jones Road, with the compressor read first  (short proposal, T3)

Model / component: FireSim crown fire (`--crown-rate cruz05`, PROTOCOL-FIRE A25 C1)   Owner (thread): FireSim owner (Pinelands cycle)   Date: 2026-12-16   Status: Proposed (needs the coordinator: T3)
Champion commit: M5   Candidate: C1 (an existing switch; off = M5 bit for bit). Region coastal-nj, hazard fire, bucket DEV (Jones Road only).

1. **Question.** EXP-016: M5's Rothermel 1991 crown rate is 4-7 m/min at Jones Road winds against an observed mean head pace of about 27 m/min,
   and no cell goes active. Does the Cruz, Alexander and Wakimoto 2005 rate (already in M5 as C1, applied once a cell torches) bring the
   first 15.5 h to the right size without the late overrun C1 showed at East Troublesome?
2. **Prediction.** By A25's eq. 3 as quoted there (CROS_A = 11.02 U10^0.90 CBD^0.19 exp(-0.17 EFFM)), the afternoon (U10 about 16 km/h,
   CBD 0.09, 1-h 6-7 %) gives about 25 m/min, the night (7 km/h, 13 %) about 5 m/min. So at 07:47Z the area ratio is 0.5-1.5 and Jaccard
   0.30-0.55; at the final scar the ratio is 0.8-2.0. Most torching cell-hours fall outside Cruz's fitted range (CBD under 0.12), as at
   East Troublesome; that share is reported.
3. **Test.** First (T0, no run): the compressor (gridzip-lab, project rule "issues go through the compressor") reads the EXP-014 residual on the
   07:47Z outline with crown and surface terms (ln of the R91 active rate, ln of the Cruz rate, CBD, SH8 share, midflame wind), to check a
   crown term is named before C1 is run. Then T3: `scripts/run_fire.py` exactly as EXP-014 (same inputs, M5 flags, seeds 0-2) plus
   `--crown-rate cruz05`, new run id from `tools/os/runs.py`, `tools/os/launch.sh`, scored by `scripts/pine_m5_score.py` unchanged.
4. **Pass line.** C1 is a Pinelands lead if, at 07:47Z (D 375 m), the median Jaccard >= 0.45 and area ratio 0.6-1.6, and at the final
   scar the area ratio is <= 2.0. It is not kept from one fire: a lead goes to Berkeley 2014 and Wharton 2022 (DEV) before any keep rule.
   Drop C1 for the Pinelands if the 07:47Z area ratio stays under 0.3.
5. **Cost.** About 4 CPU min for 3 seeds (EXP-014 took 200 s); the compressor read under 10 min. No GPU, no TEST/SEALED fire.

## Amendment A1 (16 Dec 2026, before the C1 run; nothing of C1 seen)
- **Approval.** `exp.py approve FireSim/EXP-2026-017 --by coordinator --ref "coordinator approval 16 Dec, CPU"` (recorded on Kyle's OK to write it).
- **Compressor read: deferred, not run.** Read against gridzip-lab's fire compressor (`physics/fire_a46.py` pattern: a term library across
  seven fires, a planted check, a within-fire shuffled null, a "5 of 7 fires" lead rule). On one fire that rule cannot be met, and the Jones Road
  residual is a reach residual (cells the model never reached), which depends on the path the fire took more than on any per-cell term.
  So a one-fire read could not name a crown term in a way that counts. It runs when Berkeley 2014 and Wharton 2022 (DEV) have M5 rows.
  C1 is an existing switch with a fixed published rate (A25), not a tuned term, so the "compressor before tuning" rule is not bypassed;
  nothing is fitted here.
- **Run.** As section 3, run id from `tools/os/runs.py`, `--crown-rate cruz05` added to EXP-014's command, the cell share outside Cruz's
  fitted range read from the run's stdout if printed, else reported as not measured.

## Result (append only, never edit the lines above)
2026-12-16 03:03-03:19Z, commit 22d0ad5, run **FIRE-NJC-20261216-0002** (THE-COW, CPU, 970 s for 3 seeds; `tools/os/launch.sh`,
Live log `Fire--FIRE-NJC-20261216-0002.log`). Same inputs and flags as EXP-014 plus `--crown-rate cruz05`. Score: `scripts/pine_m5_score.py`
unchanged except output names (`--exp 017`), `results/pinelands/exp017_result.json`, chart `results/pinelands/62_jones_road_c1.png`.

| Outline | observed km2 | M5 (EXP-014) | M5 + C1 km2 | C1 area ratio | C1 Jaccard |
|---|---|---|---|---|---|
| 18:36Z, D 375 m (not scored, inflated) | 16.0 | 0.5 | 7.1 | 0.44 | 0.41 |
| **07:47Z, D 375 m (scored)** | **41.3** | 5.0 | **79.9** | **1.94** | **0.41** |
| 07:47Z, D 750 m (reported only) | 49.6 | 5.0 | 79.9 | 1.61 | 0.50 |
| final scar at 40 h | 55.3 | 20.3 | 252.8 | 4.57 | 0.22 |

- **Verdict: FAIL** (line: Jaccard >= 0.45, ratio 0.6-1.6 at 07:47Z, final ratio <= 2.0). C1 goes from 8x short to about 2x over at
  15.5 h and 4.6x over at 40 h. Not dropped either (drop line was a 07:47Z ratio under 0.3). Seeds agree within 1 %.
- **Prediction wrong on size, right on shape of the error.** Predicted 0.5-1.5 at 07:47Z and 0.8-2.0 at the end; got 1.94 and 4.57.
- **When it overruns.** By 00:10Z (8 h) C1 has about 55 km2 against 13 km2 reported, so the crown rate is too fast in the first evening too.
  Then it doubles again on the second afternoon (hours 20-30, 1-h moisture 6-8 %), when the real fire was held: NJFFS reported 47 km2 at 11:51Z
  23 Apr and 61 km2 the next day. By 40 h the model fire touches the south edge of the 29 x 25 km box, so 4.6x is a floor.
- **Houses.** C1 lights 1,070-1,270 building points; the real fire destroyed one commercial building (scored nowhere, a warning only).
- **Fitted range.** Over the box and 40 h, 26 % of C1's torching cell-hours sit inside the range Cruz et al. fitted (U10 5-32 km/h,
  1-h 7-12 %, CBD 0.12-0.48); only 51 % of canopy cells have CBD >= 0.12. Most of the run uses the rate outside its range, as at East Troublesome.
- **Learned.** The two crown rates bracket the fire: R91 is about 8x too slow, Cruz about 2x too fast by morning and far too fast on day 2.
  Neither is a Pinelands baseline. The day-2 growth points at something M5 does not have for this fire: the held edge (H3) only starts at
  hour 35 because the Pinelands run had no wind event to end, so nothing slows the fire after its first burning period. Next: EXP-2026-018.
