# EXP-2026-007: Almeda town fuel map, class accuracy against blind hand labels (V1)  (short proposal, T0-T3)

Model / component: FireSim town (WUI) fuel map, `firesim/wui_map.py`   Owner (thread): Improve the fire model under the new standard   Date: 2026-12-12   Status: Proposed
Champion commit: M5 (unchanged; the map is not used by any run yet)   Candidate: Almeda 2020 map at 1fbda2d plus the NLCD-21 amendment (commit named in the Result)

1. **Question.** Does the Almeda map put each 10 m cell in the right cover class, judged from the July 2020 aerial photo
   without seeing the map? This test decides whether the map goes to step 8 (the `use_wui_fuel` switch) and the FL-WUI row.
   If it fails, the class rules are fixed first, and no fire runs on the map.
2. **Prediction (written before any label).**
   - Overall agreement is about 0.70-0.80 on the coarse classes below.
   - Roof, pavement and water are the best, at 0.85 or more.
   - Shrub is the worst, at 0.55-0.65. Shrub and small trees are hard to separate from a 2009 lidar.
   - Built-up cells the map calls dry grass are, per the photo, green lawn in roughly 25-40 % of cases (the yard worry).
   - Cells without lidar score about 0.1 lower than cells with lidar.
3. **Test.** T0, DEV only (Almeda is a fast-loop DEV fire).
   - **Points.** THE-COW draws 300 random 10 m cells with a fixed seed (7007) and writes the draw script to git first.
     - The draw covers the town mask plus the 50 m Bear Creek strip.
     - It is stratified by the map's coarse class, with at least 20 points per class and the rest in proportion to area.
   - **Chips.** For each point it exports a 60 x 60 m NAIP July 2020 chip with the centre cell outlined, under a random id.
     - The map class goes only into a separate key file. The labeller never sees the key, the map or any fire data.
   - **Labels.** The cloud session labels every chip: cover (roof, pavement, water, trees, shrub, grass/turf, orchard or
     vineyard, bare/other) and, for vegetation, green or dry. The labels file is committed before the key is opened.
   - **Merging.** Map classes are merged to the same coarse set:
     - all tree classes and forest become trees;
     - thicket and hedge become shrub;
     - lawn, dry grass, tall grass and pasture become grass/turf;
     - the two "unknown" classes are reported apart.
   - **Report.** A confusion matrix, users and producers accuracy per class, the green/dry agreement in built-up cells,
     and lidar vs no-lidar cells.
4. **Pass line (fixed now, from WUI_FUEL_MAP.md V1).**
   - Overall coarse agreement must be at least 0.75.
   - Shrub and grass/turf must each reach users and producers accuracy of at least 0.6.
   - Green/dry agreement in built-up vegetation cells must be at least 0.70.
   - A failure on any of these sends the map back to the class rules, with a dated amendment before any re-label.
     A miss of 0.05 or more on the overall agreement drops this rule set for the NAIP-free rules.
   - Only one fire can be scored now, so leave-one-fire-out waits for Marshall.
   - No threshold may be tuned on these labels and then rescored on them.
5. **Cost.** Under 0.2 CPU h on THE-COW (draw and chips), plus labelling in the cloud. No GPU, and no burn or damage data.
   A cheaper test would be the visual check already done, which does not measure accuracy. This is the cheapest real check.
   It falls under the coordinator's standing approval (T0, CPU, under 1 h, DEV, proposal pushed first).

## Result (append only, never edit the lines above)

Amendment A1 (2026-12-12 ~17:05Z, written after the chips were drawn and before any chip is labelled; key not seen):
- The pass line's overall agreement is area-weighted, using the stratum sizes in the key. The plain count is reported beside it.
- The two "unknown" map classes (LANDFIRE kept, yard rule; 51 points) are left out of the overall score and reported apart.
- "Built-up" for the green/dry check means NLCD 22-24, as flagged in the key.
- Chips with no usable photo over the centre cell (25815 and 46631, at the photo edge) are labelled "can't tell" and left out, not replaced. Other unclear chips are also labelled "can't tell". The count is reported, and if it exceeds 10 % the test is void.
- Labeller note: the cloud labeller saw the whole-map PNG (chart 53) before the draw. It does not know any point's location, and the chips carry no coordinates.

Time correction (appended 2026-12-12 17:00Z, wording above unchanged): A1 says "~17:05Z", and LABELS-README says the labels were made at 17:10-17:40Z. Both times were wrong guesses by the labeller. The commit times are what count: A1 at 1dc258c (16:54Z), labels at a3a718b (16:55Z, labelled ~16:35-16:55Z), scoring script at 81bf30d (16:56Z), key opened and scored at 8ccd2e2 (16:57Z). The order (amendment, labels, script, key) holds.

### Result (2026-12-12, FireSim 8ccd2e2; map 7524c01; key sha 41dd944e..., labels sha 292b3f10...)
**FAIL.** The map goes back to the class rules, and no fire runs on it.
- Overall agreement passes: 0.805 by area (95 % range 0.76-0.85), 0.752 by plain count, on 246 points.
- Grass/turf passes: users 0.75, producers 0.90 (by area).
- Shrub fails: users 0.125 (3 of 24), producers 0.22 by area (3 of 7).
  11 of the 24 map-shrub points are trees in the photo. The 2009 lidar may be too old (11 years of growth); that is untested.
- Green/dry in built-up cells fails: 0.24 (3 of 12).
  8 of the 9 misses are green in the photo but not flagged green on the map. "Trees over shrubs" never carries the flag by rule (3 misses).
- Other classes, users / producers by area: roof 0.88 / 0.76, pavement 0.73 / 0.59, water 1.00 / 0.23 (2 heavily weighted misses), trees 0.96 / 0.88, orchard 0.52 / 0.68.
  9 of the 25 orchard points are grass.
- Built-up cells alone: 0.63 (70 points). With lidar 0.74, without 0.92 (mostly easy hill forest).
- Prediction check:
  - Overall 0.70-0.80: right (0.805, at the edge).
  - Roof, pavement and water at 0.85+: wrong for pavement, and for water producers.
  - Shrub worst at 0.55-0.65: right that it is worst, but far lower.
  - Yard worry of 25-40 % green: untested (only 5 built-up dry-grass points were drawn).
  - No-lidar about 0.1 lower: wrong sign (a confound).
- Limits:
  - No point fell in the 50 m Bear Creek strip.
  - Green/dry rests on 12 points and shrub producers on 7.
  - These 300 labels are now spent as a test: they may guide a rule fix, but never score it.
- Next: a dated rule amendment for shrub and green (first principles, written before new labels), then a new blind label set with fixed quotas for the Bear Creek strip and built-up yards (EXP-2026-008).
