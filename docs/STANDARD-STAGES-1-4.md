# FireSim under the Model Development Standard: Stages 1-4 (11 Dec 2026)

Fresh owner thread "Improve the fire model under the new standard". Read before writing: `STATUS.md`,
`MODEL_SPECIFIC_RULES.md`, `docs/FAST-LOOP.md`, `results/fl0_almeda/NOTES.md`, `results/a55_rehearsal/TABLE.md`,
`results/ember_cal/`, `docs/research/*`, the project notes of the two older fire threads. DEV data only; A42 (TEST) still
0 of 2 looks. Chart: project files `fire-standard/46_m5_scorecard.png`.

## Stage 1: the problem, reproduced from saved numbers

Champion M5 on the seven DEV fires (A55 8-seed full runs for Marshall, East Troublesome, Almeda; EC-R1 evaluation 1,
seeds 0-1, first 17 h, for Camp, Tubbs, Eaton, Palisades):

| Fire | Area, model / mapped | House AUC | Houses lost, model / record | House bits | Bits of the fire's own loss rate (oracle) |
|---|---|---|---|---|---|
| Marshall | 0.83 | 0.88 | 1,239 / 1,196 | 0.280 | 0.417 |
| Tubbs | no timed outline | 0.78 | 7,379 / 5,185 | 0.665 | 0.629 |
| Camp | 0.51 | 0.71 | 8,640 / 16,493 | 1.821 | 0.993 |
| Palisades | 1.39 | 0.66 | 2,449 / 6,845 | 1.262 | 0.793 |
| East Troublesome | 0.44 | 0.53 | 73 / 618 | 0.808 | 0.498 |
| Almeda | 1.85 | 0.43 | 2,126 / 2,402 | 0.808 | 0.635 |
| Eaton | 1.84 | 0.37 | 28,306 / 9,419 | 1.573 | 0.595 |

The oracle column knows each fire's true loss share, so it is a hard bar, not a fair baseline; it shows only that on
six of seven fires the model's house map carries less information than that one number. Only Marshall beats it.

Classification (Stage 1 list): mainly **input/data** (fuel in and around towns, wind direction and gusts, Almeda's start
point), **physical-model** (no process that stops a fire when the wind event ends; house ignition driven only by
arrival), and **measurement** (outline time stamps; Eaton/Palisades population B counts Overture points up to 2 km
outside the perimeter as survived, so any over-reach is punished twice). Several act on the same fire.

## Stage 2: diagnosis (facts, then suspicions)

Facts:
1. Area misses go both ways: under on Camp (0.51) and East Troublesome (0.44), over on Eaton, Almeda (1.85) and
   Palisades. One global speed knob cannot fix both sides; FL1's wind scale showed it (ET better, Almeda and Marshall
   worse).
2. The two backwards fires (Eaton 0.37, Almeda 0.43) are both over-spread fires.
3. Almeda (FL0): 82 % of scored houses lie outside the final perimeter and the runaway seeds light 82 % of them; inside
   the perimeter AUC is 0.47. Real losses follow the I-5 / Bear Creek corridor (nearness to I-5 alone: AUC 0.865); model
   p is flat across it. 97 % of model house loss is in place by 17.25 h (FL11), so "refusing to stop" explains area,
   not houses.
4. Eaton burns about 2x too much in all 18 EC-R1 ember settings (area 1.72-2.39), so its over-reach is not embers.
5. EC-R1 (18 settings, finished 20:02Z 11 Dec): best #17 scores 1.764 vs M5 1.910 (rule needs 0.09); farther, more,
   narrower embers. Camp's area 0.51 -> 0.78 and Eaton AUC 0.37 -> 0.47, Tubbs a little worse. Two knobs sit at or near
   their upper bounds (brands 56.5 of 60, d_med 397 of 500), which the EC-R1 rule reads as a sign the knob is making up
   for something else. Confirmation on seeds 2-3 running (FireSim/EXP-2026-001).
6. Seed luck: about 0.03 sd per evaluation (EC-R1 check), larger than most single fixes tried since 6 Dec.

Not yet measured: on Eaton, Palisades and Camp, how much of the house error comes from houses the model reached that the
real fire did not (reach) versus the ranking among houses the real fire did reach. FL0 did this for Almeda only.

## Stage 3: research (what others found; sources opened)

- Spread models under-predict more often than not: in Cruz and Alexander (2013, Environmental Modelling & Software 47),
  75 % of 49 data sets were under-predicted, with errors of 20-310 %; ±35 % is their reasonable standard for forward
  spread (https://research.fs.usda.gov/treesearch/49457). Our under-spread on Camp and ET is normal; over-spread on three
  fires is the less common miss and points at something specific to those places.
- Real-time WRF-SFIRE run of the 2007 Santa Ana fires (arXiv 1202.3209): over-burn in towns that did not burn, under-burn
  where a wind shift was missed; static fuel moisture and no suppression named as causes; no stop process beyond fuel or
  moisture. Same family of misses as ours.
- Already in this repo and still standing: `docs/research/urban_fire_research.md` (embers dominate town spread; radiant
  kernel alone cannot explain spread rates), `docs/research/WUI_FUEL_MAP.md` (LANDFIRE NB1 around towns; fuel map lever),
  `docs/research/WIND_DOWNSCALE.md` (valley turning; speed-up not reproduced), `docs/research/A45_size_bias.md`.

## Stage 4: competing hypotheses for the over-spread, backwards fires (Eaton, Almeda, Palisades)

| | Hypothesis | For | Against | What would kill it |
|---|---|---|---|---|
| H1 | Fuel in and around towns is wrong (LANDFIRE NB1 blocks corridors, open land around town too burnable) | FL0 corridor; compressor A14 town ground 6/7; FL3 creek fuel helped both controls | FL3 did nothing for Almeda; WUI-S1 (c) failed | the excess house error sits inside the real perimeter, not outside it |
| H2 | Wind input: direction 10-15 deg off, gusts under-read, no valley speed-up | station check (4 of 5 Almeda stations); FL1 helped ET | FL1 hurt Almeda; a 10-15 deg turn moves the head, cannot double area | model over-burn spread evenly on both flanks rather than to one side |
| H3 | No stop: the model keeps spreading after the wind event | FL11: half of Almeda area after 17 h | 97 % of house loss is in by 17 h; Eaton 2x already at 17 h | over-burn on Eaton mostly before the event ended |
| H4 | House model too flat: arrival = loss, no density or corridor term | real losses track density and corridors; FL6 DENS2 weak pass | FL6 gains tiny; ranks inside perimeter only | reach error is most of the excess error |
| H5 | Embers are mis-set | EC-R1 #17 gains 0.146 | Eaton area unchanged by any ember setting; knobs at bounds | confirmation on seeds 2-3 loses the gain |
| H6 | Scoring: population B counts houses far outside the perimeter as survived, so reach is double counted | Eaton/Palisades population B; Almeda 82 % outside | that is still the real outcome | (it cannot be killed; it is a read of how to report) |

H1-H4 predict different places for the error, so one cheap split separates them: **where do the excess house bits
sit, outside the real perimeter (reach: H1/H2/H3) or inside it (ranking: H4, and H1 at town scale)?** That is the first
proposed experiment, `experiments/proposed/EXP-2026-002-reach-split.md`. H5 is being settled by EXP-2026-001.
