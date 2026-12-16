# EXP-2026-001: EC-R1 confirmation, M5 and pick #17 on seeds 2-3  (T4 search finishing; rule pre-registered)

Model / component: FireSim embers        Owner (thread): Improve the fire model under the new standard        Date: 11 Dec 2026        Status: running
Champion commit: M5 (worktree 7aec255)   Candidate: pick #17 of EC-R1 (gen 2.76e-5, d_med 397, sig_theta 0.063, p_ign 0.3 fixed, brands 56.5)

The proposal is the EC-R1 rule in `docs/FAST-LOOP.md` (fixed 11 Dec 02:50Z, before any evaluation), approved by Kyle
10 Dec 9:40 PM ET ("Go for it", 18 search + 2 confirmation evaluations). Registered under the standard after the fact
because the search started the day before it. Search result: `results/ember_cal/run1/tried.json` (18 of 18, rc=0,
20:02Z 11 Dec): #17 scores 1.764 vs M5 1.910, all 18 pass the area clause, brands and d_med near their upper bounds.

Pass line (unchanged from EC-R1): #17 must beat M5 on seeds 2-3 by >= 0.045 with the same area clause; else seed luck,
dropped. A pass goes to the fast loop (Marshall, East Troublesome, Almeda) only on Kyle's separate yes. Independent
verification: re-score tried.json from the saved runs in a second session before any fast-loop row.

## Result (append only, never edit the lines above)
12 Dec 2026, 03:27Z, worktree 7aec255, results/ember_cal/confirm (FireSim 4662b3b). Seeds 2-3, first 17 h, p_ign 0.3.
| | Camp | Tubbs | Eaton | Palisades | score | mean abs ln area |
|---|---|---|---|---|---|---|
| M5 | 2.624 (area 0.53, AUC 0.71) | 0.684 (AUC 0.77) | 2.446 (area 1.85, AUC 0.37) | 2.012 (area 1.41, AUC 0.63) | 1.941 | 0.530 |
| #17 | 2.233 (area 0.79, AUC 0.72) | 0.742 (AUC 0.76) | 2.290 (area 2.09, AUC 0.48) | 1.764 (area 1.35, AUC 0.70) | 1.757 | 0.423 |

**PASS**: #17 beats M5 by 0.184 (line 0.045); area clause holds (0.423 < 0.530); no fire capped. Search gain (0.146) held on fresh seeds.
Caveats: brands 56.5 sits near its upper bound (60) and d_med 397 near 500, which the EC-R1 rule reads as a knob possibly making up for something else; Tubbs worse (+0.058); Eaton over-burns more (2.09 vs 1.85) while its AUC rises. Tuned and confirmed on the same four seen fires: DEV evidence only.
Verification (cloud, second session, 12 Dec): recomputed each evaluation's score from the stored per-fire components (house bits + 1 - Jaccard where an outline exists, mean of 4) and the area clause from the stored area ratios: 1.9414 / 1.7571 and 0.5297 / 0.4228, equal to the stored values. This checks the arithmetic and the rule, not the fire runs themselves.
Next: the fast loop on Marshall, East Troublesome and Almeda under the one-line rule needs Kyle's separate yes. M5 stays champion.
