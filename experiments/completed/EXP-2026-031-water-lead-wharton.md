# EXP-2026-031: Does the water-edge lead repeat on Wharton 2022?  (5-line proposal, T0)

Model / component: FireSim day-2 spread, edge stop (diagnostic)   Owner: FireSim owner (cycle 6, thread "Check the fire crew brake on western fires")   Date: 2026-12-16   Status: Done: SIGN ONLY (water lead does not repeat as a lead; no water-edge term)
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

## Result (append only), 16 Dec 2026
Approval CHI main c90eca1 (`registry/approvals/FireSim/EXP-2026-031.json`, standing approval 12 Dec), recorded with `exp.py propose` +
`approve --from-inbox` on the cloud host; run FIRE-BUR-20261216-5001 (cloud numbering). `scripts/pine_water_lead.py fetch|score`, 19 s
score + Overture fetch, about 0.02 core-hours. Outputs `results/pinelands/exp031_edge.csv` + `.meta.json` (sidecar check clean),
`exp031_gate.json`, `exp031_result.json`, chart `79_wharton_water_lead.png`.

| read (05:54Z 20 Jun edge, 2,121 points, 13 tiles, planted power 1.0) | Wharton 2022 | Jones Road 2025 (EXP-027) |
|---|---|---|
| edge share within 150 m of water / road / open | 0.55 / 0.00 / 0.45 | 0.09 / 0.15 / 0.76 |
| stopped: water-side vs open edge | 0.71 vs 0.40 | 0.88 vs 0.72 |
| `d_water_m` gate | rho -0.215, family p 0.002, gain 0.048: real but small | rho -0.113, p 0.002, gain 0.106: LEAD |
| `barrier` (here = water within 150 m) | rho +0.257, p 0.002, gain 0.148 (90 % -0.17 to 0.17): LEAD | gain -0.03: real but small |

- **Pass line: SIGN ONLY.** Nearer water the edge stopped more on both fires (same sign, family p 0.002), but the distance form is below the
  bar on Wharton. By the line fixed beforehand no water-edge term is proposed. Prediction right on water (sign repeats, gain below bar),
  wrong on roads: Wharton's night edge has no major road within 150 m at all, so the backfire-from-roads guess could not show.
- **Why the forms disagree.** On Wharton the stop rate is a step, not a slope: 0.71 within 150 m of water, 0.37-0.39 at 150-1,000 m, and
  0.68 again at 1-2 km (73 points). A rank correlation on distance sees only part of a step; the 150 m indicator sees all of it.
- **Sensitivity, decided after the main read (report only).** The D375 outlines have unburned holes along the rivers whose inner edges cannot
  grow. Outer boundary only (`scripts/pine_water_outer.py`): Jones `d_water_m` LEAD gain 0.175, `barrier` LEAD 0.125; Wharton `barrier`
  LEAD 0.193, `d_water_m` gain 0.058 (small), `d_road_m` LEAD 0.149 (rho -0.17: nearer a road, more stop). Not a verdict.
- **Learned.** A "water within 150 m" step is the form that both fires share; the distance slope is not. That form was found after looking,
  so it is a hypothesis for a third fire, not a lead. Confidence 55 that a water-side edge stop is real (two fires, same sign, both forms
  agree on the outer edge), 30 that it is physics (wet fuel at the bank) rather than crews anchoring on water.
- **Next.** Register the step form (`water within 150 m`, outer edge only) before reading a third fire, once the Pinelands pool grows
  (EXP-011 A1). Until then nothing moves the model.
