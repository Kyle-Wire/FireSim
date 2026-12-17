# EXP-2026-030: Does H3o hurt the western DEV fires?  (5-line proposal, T3; next cycle)

Model / component: FireSim held edge H3/H3o   Owner: FireSim owner (next cycle)   Date: 2026-12-16   Status: Done: FAIL on East Troublesome; H3o dropped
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

## Result (append only), 16 Dec 2026
Approval CHI main 827511e, recorded on THE-COW from the inbox (propose, approve --from-inbox, gate, finish). Run FIRE-VDWESTER-20261216-0001,
model code c978737, one thread a run. Files `results/fastloop/EXP030/` (RESULT.md, score.json, offswitch.json, cost.tsv, h3o_lines.tsv,
runner and scoring scripts). Cost 1.19 of 4 core-hours, no GPU, no wall-cap cut.

| East Troublesome, seeds 0-3 (modelled) | M5 (saved fast loop) | M5 + H3o |
|---|---|---|
| house bits (S1) | 0.8245 | 0.8451 (+0.021; rule allows +0.005) |
| house AUC | 0.516 | 0.500 |
| area ratio at 72 h | 0.447 | 0.362 (floor 0.35) |
| Jaccard | 0.382 | 0.327 |
| seeds alive | 4/4 | 4/4 |

- **Off-switch check: PASS.** M5 at c978737 = saved M5 seed 0 (422,387 cells, all 5,648 house probabilities identical).
- **H3o hours (every seed): wind-event cut 27, operational-period start 16.** The hold starts 11 h early (the proposal's 16 h, right).
- **Pass line: FAIL.** ET's area stays above 0.35 but its house bits worsen by 0.021 (> 0.005). **H3o is dropped**; Pinelands day 2 is
  scored report-only from now on. The code stays behind `--hold-op` (off = M5 bit for bit).
- **Deviations.** Almeda not run: its inputs (`FireSim/data/almeda_2020/`) and Marshall's are missing on THE-COW (the ~14 Dec loss already
  in project notes; not in the cleanup log). The verdict needs only ET. Eaton (report only) skipped. ET was scored with fl_score.py's
  per-fire `one()` (`score_one.py`) because `main()` needs all three fires; not independently checked.
- **Prediction.** ET area falls (right: 0.45 -> 0.36) and bits worse (right). Almeda and Eaton: not read.
- **Learned.** A clock-based crew brake cannot be one rule for both fire types: on a western wind-event fire the real fire kept running
  after the first morning (crews could not hold it), so holding weak edges from hour 16 takes away real burned ground and the houses in
  it. On the moderate-wind Pinelands fire it was right. Splitting the rule by fire type would be tuned on one fire per type: not done.
  Confidence 70 in the drop (one fire, four seeds agree, the rule is explicit).
