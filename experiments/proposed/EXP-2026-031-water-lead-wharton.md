# EXP-2026-031: Does the water-edge lead repeat on Wharton 2022?  (5-line proposal, T0)

Model / component: FireSim day-2 spread, edge stop (diagnostic)   Owner: FireSim owner (cycle 6, thread "Check the fire crew brake on western fires")   Date: 2026-12-16   Status: Proposed
Champion: M5 (no model change, no model run)   Bucket: DEV (Wharton 2022, Pinelands pool P06).

**Seen before (disclosed).** EXP-027 on Jones Road: `d_water_m` is a gate LEAD (rho -0.11, gain 0.106 vs bar 0.10, 29 tiles). EXP-019/020
outlines and scar for Wharton (scar 4,148 ha; VIIRS passes; scored night pass 05:54Z 20 Jun). Cycle 3: NJFFS ran backfiring operations on
20 Jun 2022 inside a 15,175 ac containment area, so part of Wharton's day-2 growth is deliberate. No Wharton edge, water or road value read.

1. **Question.** PROTOCOL-FIRE needs a lead to repeat on other fires before it moves the model. On Wharton, does the real fire's edge at the
   scored night pass (05:54Z 20 Jun, D375 outline, EXP-020 scorer) stop more often near water and streams (Overture base water
   2026-12-16.0) by the final scar? If not, the water lead stays a one-fire note and no water-edge term is built.
2. **Prediction.** Sign repeats (rho < 0: nearer water, more stop) but the gain falls below the bar, because burnouts from roads blur the
   stops: verdict "real but small" or "not found" on water; `d_road_m` positive (growth past road edges from backfires). Confidence 40
   that water is a LEAD on Wharton.
3. **Test.** T0, cloud CPU, no model run. EXP-027's edge method exactly (edge points every ~40 m, grew-past = >= 25 % of outside cells
   within 300 m in the final scar, 150 m barrier line, 2 km tiles), with Wharton's box, night pass and scar; `physlib.residuals.gate` from
   gridzip-lab on `stop_resid` (sidecar written beside the table). New script `scripts/pine_water_lead.py` reusing `pine_day2_stop.py`'s
   functions unchanged (Jones numbers must re-score identically).
4. **Pass line (fixed now).** "Repeats" = `d_water_m` is a LEAD on Wharton with rho < 0 (same sign as Jones). "Sign only" = rho < 0 and
   family p <= 0.05 but gain < bar. Anything else = "does not repeat". Only "repeats" lets a water-edge suppression term be proposed (and
   then only as a proposal tested on a third fire); planted power < 0.6 makes the read "no verdict".
5. **Cost.** About 0.1 core-hours (EXP-027 took 0.1), standing approval (T0, CPU, < 1 h, DEV).
