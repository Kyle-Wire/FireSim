# EXP-2026-010: Marshall 2021 town fuel map, built with the frozen Almeda rules, one fresh blind label check (V1)  (short proposal, T0)

Model / component: FireSim town (WUI) fuel map, `firesim/wui_map.py`   Owner (thread): Improve the fire model under the new standard   Date: 2026-12-12   Status: Proposed
Champion commit: M5 (unchanged)   Candidate: the Almeda rules as frozen after EXP-2026-009, with amendment 5 (the commit is named in the Result). Kyle chose this route by card at 17:18Z on 12 Dec.

1. **Question.** Almeda's map failed mostly because of the 2009 lidar (11 years old) and 30 m pavement in town.
   Marshall has DRCOG 2020 lidar, about a year before the fire. Do the same rules, frozen now and not tuned on Marshall, give a map that passes a blind check there?
   This also separates "the rules are wrong" from "Almeda's inputs are old".
2. **Prediction (written before the build).**
   - Overall merged by area: 0.80-0.88.
   - Woody users: 0.65-0.80. Fresh lidar should fix the tree/shrub mix-up.
   - Town-grass users: 0.45-0.60. The pavement problem is the same: NLCD at 30 m, and no new rule.
   - Grass (with orchard) users and producers: 0.75 or higher. Marshall is mostly grassland.
   - Built-up overall: 0.55-0.70.
   - If woody passes here but failed at Almeda, lidar age was the main Almeda cause.
3. **Test.** T0, DEV (Marshall is a fast-loop DEV fire).
   - **Rules.** The rules are wui_map.py as at amendment 5, with no Marshall-specific change. The settings file holds only data paths and dates.
   - **Greenness.** Greenness uses Sentinel-2 Nov-Dec 2021 (fire 30 Dec 2021). It is labelled from NAIP Jul-Aug 2021, so summer photo greenness is not the fire-time state. Green/dry is therefore REPORTED, not scored.
   - **Draw.** Seed 7010, 390 points:
     - 150 built-up (NLCD 22-24, any map class);
     - 60 in the town-edge band (within 100 m outside the built-up edge, where grass met homes);
     - the rest with floors of 20 for trees, grass (with orchard), roof and pavement, 25 for woody, 10 for water and 5 per unknown class, and the remainder by area.
     The draw script is pushed first.
   - **Labels and scoring.** Chips, key and labelling are the same as in 008 A1, and so is scoring: area-weighted, can't-tell excluded, void above 10 %. The town cells' "hard share uncertain" flag is reported.
   - **Labeller bias.** The labeller has seen the Almeda results, but never any Marshall map or point location.
4. **Pass line (fixed now).**
   - Overall merged by area >= 0.75.
   - Woody users >= 0.60.
   - Grass (with orchard) users and producers >= 0.60.
   - Town-edge band >= 0.70.
   - Town-grass users and built-up overall are REPORTED, not scored. The Almeda fallback already flags them uncertain.
   - **On a pass:** the map goes to step 8 (`use_wui_fuel`, off = M5 bit for bit). A Marshall fast-loop fire proposal follows, CPU, with its own prediction.
   - **On a fail:** no fire runs on it, and the WUI lever is reported as blocked by mapping accuracy from open inputs.
   - These Marshall labels are used once, never for tuning.
5. **Cost.** About 1-2 CPU h on THE-COW for the build (lidar metrics), which is over the 1 h standing approval, so the coordinator is asked. Draw and chips take under 0.2 h, then labelling in the cloud. No GPU, and no burn perimeter or damage data.

## Result (append only, never edit the lines above)

Amendment A1 (written 2026-12-16 01:0xZ, after the build at 43d9832 and before any draw; the map was not used to judge any class):
- **Why.** As written, the floors put 45 points (roof, pavement, yard rule outside town) on less than 0.1 km2. That gives them almost no weight. Meanwhile about 60 % of the woody area is in town, where only about 11 woody points would land. The woody check would carry an effective n of about 20 (±0.21).
- **New quotas.** Still 390 points, seed 7010, same pass line:
  - 40 built-up woody;
  - 130 built-up other;
  - 60 in the town-edge band;
  - 160 for the rest, with floors outside town of 5 each for roof and pavement and 15 for woody; the other floors stay as written.
  Scoring stays area-weighted, so the shift does not tilt any score. Expected woody effective n is about 34 (±0.16).
- **Reading notes, before scoring.**
  - The frozen lidar roof rule finds 62 % of Marshall's mapped roof cells, against 93 % at Almeda. The rule needs 90 % single returns, and Marshall roofs give 72-86 %. Footprints fill much of the gap. Nothing was changed, because the rules are frozen.
  - The town-edge band is 83 km2 (28 % of the map) and 83 % grass, so its 0.70 check is mostly a grass check.

### Result (2026-12-16 ~01:55Z): WITHDRAWN before any draw; no labels spent
- The Marshall map was built at 43d9832 with the frozen rules, and A1 quotas were set at 942d35d.
- Before the draw, the THE-COW data folders (marshall_2021, almeda_2020) were gone. Kyle removed them around 14 Dec, thinking the work was finished.
- A re-fetch started on Kyle's card at 01:43Z. It was stopped at about 01:52Z when Kyle moved the first regional release to PA/NJ/NY. Fire moves to a NJ Pinelands case, to be scoped by a new fire agent under the company operating system.
- What carries over to Pinelands:
  - the frozen rules (ab81c29);
  - the blind-label method and its lessons from 007/008/009: pavement placement at 10 m, the age of the lidar, quotas weighted by area, and sizing before the draw;
  - the Marshall build and draw scripts, as templates.
