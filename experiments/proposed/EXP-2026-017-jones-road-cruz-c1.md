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
