# EXP-2026-006: Ember setting #17 on the fast-loop fires (Marshall, East Troublesome, Almeda)  (short proposal, T3)

Model / component: FireSim embers        Owner (thread): Improve the fire model under the new standard        Date: 12 Dec 2026        Status: Proposed
Champion commit: M5 (worktree 7aec255)   Candidate: EC-R1 #17 (gen 2.7616908e-05, d_med 397.16, sig_theta 0.062658, p_ign 0.3, brands 56.47), confirmed in EXP-2026-001
Approval: Kyle, decision card "Run the confirmed ember setting through the fast loop" -> "Yes, run the fast loop", 2026-12-12T03:50Z.

1. **Question.** Does the ember setting tuned and confirmed on Camp, Tubbs, Eaton and Palisades hold on three fires it never saw in tuning? Kills H5 (embers mis-set) as a kept fix if it fails here.
2. **Prediction** (before running). Almeda house AUC moves by less than 0.05 (its miss is the start point and inside-burn ranking, EXP-2026-002/003), so the row FAILS the one-line rule on Almeda. Marshall house bits within +-0.005 of M5 or better (an ember-driven grass-into-town fire). East Troublesome area ratio rises toward 1 (from 0.44), by more than x1.1. No seed capped.
3. **Test.** T3 fast loop, `docs/FAST-LOOP.md` setup: 4 seeds (0-3) per fire, paired with M5's own seeds 0-3, full run windows, A41 scorer + R-QA, S1, the frozen M5 command with only the five ember numbers changed (same mechanism ember_cal.py uses: its --params file). Pinned worktree 7aec255. DEV fires only.
4. **Pass line.** The one-line rule: Almeda house AUC up >= 0.05 on M5 (same seeds), Marshall and East Troublesome house bits not worse by > 0.005, no fire's area ratio moves by more than x1.25. Almeda's area may move toward 1 freely (10 Dec amendment). **Amendment written now, before any run:** East Troublesome is an under-spread fire (0.44), so like Almeda its area ratio may move toward 1 freely; it fails only if it moves away from 1 by more than x1.25 or passes above 1.25. Also reported beside the rule (not in it): house bits and AUC on all three, area ratios, seeds alive. A fail on Almeda alone with both controls better is logged as "fail, controls better", and #17 is not kept.
5. **Cost.** About 2-3 h CPU on THE-COW (Almeda ~6 min/seed; East Troublesome the longest), no GPU. Over 1 h, so it is Kyle-approved (above).

## Result (append only, never edit the lines above)
