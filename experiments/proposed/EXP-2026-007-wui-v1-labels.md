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
