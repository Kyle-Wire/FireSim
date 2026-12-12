# EXP-2026-009: Almeda town fuel map, hard-surface rule and orchard fold, then a third blind label check (V1c)  (short proposal, T0)

Model / component: FireSim town (WUI) fuel map, `firesim/wui_map.py`   Owner (thread): Improve the fire model under the new standard   Date: 2026-12-12   Status: Proposed
Champion commit: M5 (unchanged; no run uses the map)   Candidate: map 978325d plus amendment 4 below (commit named in the Result)

1. **Question.** In EXP-2026-008 the main error left is town hard surface. Of 129 town-grass map cells, 49 are roof or pavement in the photo.
   Two causes, both from how the inputs are made:
   - the class rule never calls a cell built when roof and pavement are each under half;
   - pavement comes from 30 m NLCD spread evenly over its 10 m cells, so driveways and lots are smeared out.
   Can amendment 4 lift town accuracy without hurting the rest?
   - **H1 (built when the two add up).** A cell is hard when roof share + pavement share >= 0.5. Its class is whichever of the two is larger, with fuel NB.
   - **H2 (put NLCD's pavement where NAIP shows no plants).** Within each 30 m NLCD cell, the impervious fraction (minus the lidar roof share) is placed on the 10 m sub-cells with the lowest July 2020 NAIP NDVI first, keeping the 30 m total. Public-domain US Census TIGER/Line 2020 road lines, buffered by road-class width, are forced to pavement first. No ODbL data.
   - **H3 (orchard into grass).** Orchard and grass already get the same fuel codes (GR1/GR2 by greenness). Orchard is folded into grass for fuel and for scoring, and the CDL crop label is kept as a note. This changes no fuel code; it only stops scoring a split that fire never sees.
   If H1+H2 do not lift town-grass users to at least 0.6, 10 m pavement from these open inputs is not good enough. The map then flags town cells as "hard share uncertain", and V2 (burned vs unburned) uses roofs only.
2. **Prediction (written before rebuild or labels).**
   - Town-grass users rises from 0.445 to 0.60-0.75.
   - Built-up overall rises from 0.575 to 0.68-0.78.
   - Overall merged, by area, stays at 0.80-0.86.
   - Woody users stays at 0.55-0.70, since the rule doesn't touch it.
   - Green/dry stays at 0.70 or above.
   - The rebuild moves 5-9 km2 of town cells from plant to hard: about 1-1.6 % of the map, but 15-25 % of built-up vegetation.
3. **Test.** T0, DEV only (Almeda).
   - Amendment 4 goes into WUI_FUEL_MAP.md 4.3 and `wui_map.py`, with tests: mass conservation per 30 m cell, and TIGER roads always paved. It is pushed before the rebuild of the class/FBFM40 steps only.
   - TIGER/Line 2020 roads for Jackson County OR are fetched with a licence line in the MANIFEST.
   - A new draw with seed 7009 takes 390 points, excluding all 690 earlier points (spent):
     - 150 built-up cells (NLCD 22-24, any map class, because this test is about hard surface);
     - 60 in the Bear Creek strip;
     - the rest with floors of 20 for trees, grass (incl. orchard), roof and pavement, 25 for woody, 10 for water and 5 per unknown class, and the remainder by area.
     The draw script is pushed first.
   - Chips, key, labels and scoring are the same as 008 A1: area-weighted, can't-tell excluded, void above 10 %.
   - Labeller bias: the cloud labeller has seen both earlier results. Points stay blind one by one.
4. **Pass line (fixed now).**
   - Overall merged by area >= 0.75.
   - Built-up overall by area >= 0.70 (new).
   - Town-grass users >= 0.60 (new).
   - Woody users >= 0.60.
   - Grass (with orchard) users and producers >= 0.60.
   - Green/dry on built-up grass/woody >= 0.70 (with >= 30 points).
   - Strip >= 0.70.
   On a pass, the map goes to step 8 (the `use_wui_fuel` switch, off = M5 bit for bit) and a fire-run proposal comes next. On a fail, no fire runs; see the fallback in part 1.
5. **Cost.** Under 0.5 CPU h on THE-COW (TIGER fetch, rebuild, draw, chips), plus labelling in the cloud. No GPU, and no burn or damage data.
   This is under the coordinator's standing approval (T0, CPU, under 1 h, DEV, proposal pushed first).

## Result (append only, never edit the lines above)
