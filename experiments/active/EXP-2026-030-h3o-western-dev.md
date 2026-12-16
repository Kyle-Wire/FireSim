# EXP-2026-030: Does H3o hurt the western DEV fires?  (5-line proposal, T3; next cycle)

Model / component: FireSim held edge H3/H3o   Owner: FireSim owner (next cycle)   Date: 2026-12-16   Status: Approved (coordinator, CHI main 827511e, cap 4 core-h, no GPU); not run
Champion: M5   Candidate: H3o (`--hold-after-event --hold-op 6`), alone on M5 and with C1 + CS1 on Pinelands   Bucket: DEV only.

**Seen before (disclosed).** EXP-027-029. H3o start hours worked out from the configs only (no run): Marshall 19 h of a 14 h run (no effect),
Camp 24 h of 24 (no effect), Tubbs 34 h of 44, East Troublesome 16 h of 43, Almeda 21 of 72, Eaton 36 of 72, Palisades 20 of 72.
Their A24 cuts are in the saved run logs on THE-COW (Eaton 56 h, EXP-005); not reread here.

1. **Question.** H3o was built on one moderate-wind Pinelands fire. Does it break the western wind-event fires where the real fire kept
   running after the first morning (East Troublesome above all), or does it fix Eaton's late over-burn (EXP-004/005) as a side effect?
2. **Prediction.** East Troublesome area ratio falls (0.45 now with M5) and bits get worse: the risk case. Eaton final area moves toward 1
   (M5 about 2x). Almeda moves less than 10 %. Fires whose H3o hour is not earlier than their A24 cut are bit-identical.
3. **Test.** T3, the fast-loop one-line rule (`docs/FAST-LOOP.md`) on ET and Almeda (Marshall is unchanged by construction), seeds 0-3,
   M5 vs M5 + `--hold-op 6`; plus the Eaton area ratio from one 4-seed row (report, not in the rule). THE-COW CPU, one thread per run.
4. **Pass line.** Keep H3o only if the one-line rule does not fail (no fire's bits worse by more than the rule allows) AND ET's area ratio
   does not drop below 0.35. Drop H3o (and score Pinelands day 2 report-only) if ET fails.
5. **Cost.** Approved cap 4 core-hours (CHI `registry/approvals/FireSim/EXP-2026-030.json`, 827511e). From EXP-006's wall times (8 threads,
   `results/fastloop/EXP006/run.log`): ET about 1,050 s a seed; Almeda 380-520 s for seeds that die, 5,900 s for the one that lives.
   Run here at one thread (OMP_NUM_THREADS=1), so the budget is wall time x 1.

## Amendment A1 (16 Dec 2026, before any run; cycle 6 owner, thread "Check the fire crew brake on western fires")
- **Code and pairing.** FireSim at the tip of `claude/project-thread-kn3l9n` (c978737, has `--hold-op`), not the fast loop's pinned 7aec255.
  M5 rows are the saved fast-loop M5 seeds 0-3 (`fl_score.py`'s M5 runs). Off-switch check first: ET seed 0 with the frozen M5 command
  at c978737 must match the saved M5 seed 0 cell for cell (cells burned and house bits); if it does not, stop and report (no H3o rows).
- **Rows.** The fast loop's frozen M5 command (`results/fastloop/EXP006/runner.sh`, FROZEN, no `--params`) plus `--hold-op 6`, seeds 0-3,
  ET then Almeda; scored with `scripts/fl_score.py` as in EXP-006. Each run's log line "H3o: wind-event cut hour X, operational-period
  start hour Y" is recorded; a fire whose Y >= X must come out bit-identical to M5 (the prediction's last line).
- **Order inside the cap.** Off-switch check, ET x4, Almeda x4. Eaton (one 4-seed row, report only) runs only if the measured cost so far
  is <= 2.5 core-hours and the remaining budget covers it; otherwise it is deferred and said so. The pass line does not change.
- **Wall cap per run.** 115 min as frozen; a run cut by the wall cap is reported as cut, not scored as if finished.
