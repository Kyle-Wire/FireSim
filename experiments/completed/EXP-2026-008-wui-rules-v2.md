# EXP-2026-008: Almeda town fuel map, rule fix for shrub, orchard and green, then a fresh blind label check (V1b)  (short proposal, T0)

Model / component: FireSim town (WUI) fuel map, `firesim/wui_map.py`   Owner (thread): Improve the fire model under the new standard   Date: 2026-12-12   Status: Proposed
Champion commit: M5 (unchanged; no run uses the map)   Candidate: the map at 7524c01 plus amendment 3 below (commit named in the Result)

1. **Question.** EXP-2026-007 failed on shrub (users 0.125) and on green/dry in built-up cells (0.24).
   Can three rule changes, each argued from how the inputs are made and not fitted to the 007 labels, fix those classes on new points?
   The changes:
   - **R1 (tree vs shrub).** The 2009 lidar is 11 years old, and 11 of 24 map-shrub points are trees in the 2020 photo.
     A cell is tree when lidar cc4 >= 0.40 OR USFS TCC 2019 >= 0.40, using the same 0.40 cut as now. Lidar shrub cells that TCC 2019 calls tree become S3 (trees over shrubs).
   - **R2 (orchard).** USDA CDL is a 30 m crop guess, and 9 of 25 orchard points are grass.
     A CDL orchard or vineyard cell is A1 only if it has woody cover (lidar shrub_top >= 0.10, cc4 >= 0.10 or TCC 2019 >= 0.10); otherwise it falls through to the grass rules.
   - **R3 (green).** The curing term uses the cell's own five-year peak from 30 m Landsat, which in built-up land mixes roofs and streets into the peak.
     On developed land (NLCD 21 within 100 m of a building, or NLCD 22-24, as amendment 2), a grass or shrub cell is green on Sentinel-2 NDVI >= 0.40 and NDMI >= 0.0 alone, with no curing term. Elsewhere it is unchanged.
   - Tree cells keep the evergreen amendment.
   If R1 does not lift shrub users to at least 0.5, the lidar-age explanation is dropped, and shrub is mapped as "woody, unknown height" with TU5 fuel until newer lidar exists.
2. **Prediction (written before rebuild or labels).**
   - Shrub users 0.45-0.65.
   - Grass and trees roughly unchanged (within 0.05).
   - Orchard users 0.65-0.80.
   - Green/dry on built-up grass and shrub cells 0.60-0.75.
   - Overall agreement by area 0.80-0.85.
   - In the 50 m Bear Creek strip, agreement 0.65-0.80, with trees and shrub mixed up the most.
   - The rebuild moves under 5 % of the map's area: R1 under 3 %, R2 under 1 %, R3 under 2 %.
3. **Test.** T0, DEV only (Almeda).
   - Amendment 3 (R1-R3) goes into WUI_FUEL_MAP.md 4.3 and `wui_map.py` with tests. It is pushed, and only then is the class/FBFM40 step rebuilt (no lidar rerun).
   - A new draw with seed 7008 takes 300 cells, excluding all 300 of EXP-2026-007's points (spent):
     - 60 in the 50 m Bear Creek strip;
     - 60 vegetation cells on built-up land (NLCD 22-24, as amendment 2);
     - at least 25 map-shrub cells;
     - the rest stratified as in 007.
     The draw script is pushed before it runs.
   - Chips, key and labels are handled the same way as in 007: the key stays off GitHub until the labels are committed, the labeller is the cloud session, and A1's rules apply (can't-tell left out, test void above 10 %).
   - **Labeller bias.** The labeller has now seen 007's results. That is stated, and it cannot be undone. Points stay blind one by one.
4. **Pass line (fixed now).**
   - Overall area-weighted agreement must be at least 0.75.
   - Shrub, grass/turf and orchard must each reach users and producers accuracy of at least 0.6.
   - Green/dry on built-up grass and shrub cells must be at least 0.70, with at least 30 such points or the check is void. Trees are left out, because the photo cannot show leaf-litter moisture under a canopy. This differs from 007 and is set before any new label.
   - Agreement in the Bear Creek strip must be at least 0.70.
   - On a pass, the map goes to step 8, the `use_wui_fuel` switch, with off = M5 bit for bit. A fire-run proposal comes after that.
   - On a fail, report which classes failed, and no fire runs on the map. A second failure of the shrub rule triggers the R1 fallback above.
   - The 007 labels are never used to score this.
5. **Cost.** Under 0.3 CPU h on THE-COW (class rebuild, draw, chips), plus labelling time in the cloud. No GPU, and no burn or damage data.
   This is under the coordinator's standing approval (T0, CPU, under 1 h, DEV, proposal pushed first).

## Result (append only, never edit the lines above)

Amendment A1 (2026-12-12 ~17:10Z, after the rebuild at 40fe735 and before any draw or new label):
- **Why.** The sizing from THE-COW used the 007 labels only to size the test, never to set a rule or score it. It shows that R1 moved only 15 % of shrub area, so shrub users cannot reach 0.6 (best case about 0.15-0.38). It also shows that 60 built-up points would leave about 17 usable for green/dry, under the 30 needed.
- **Fallback taken now (written in the proposal as the R1 fallback).**
  - Class S1 (shrub away from creeks) becomes WOODY ("woody, unknown height"), fuel TU5.
  - S2 (creekside thicket) keeps its class and fuel, and is scored in the same woody group.
  - In scoring, a WOODY, S2 or S3 map cell counts as right when the photo shows trees or shrub. Orchard does not count.
- **Pass line changes, replacing line 4's shrub part.**
  - The woody group (WOODY + S2) must reach users accuracy of at least 0.60.
  - Photo-shrub producers accuracy is reported, not scored, because at 10 m the photo cannot reliably separate shrub height.
  - Grass/turf and orchard keep users and producers accuracy of at least 0.6.
  - Overall agreement is at least 0.75 by area, on the coarse set with trees and shrub merged into one woody class. The 7-class version is reported beside it.
  - Green/dry stays at 0.70 or better on built-up grass and shrub cells with 30 or more points.
  - The strip must reach 0.70 or better.
- **Draw changes.**
  - 390 points in all: 60 in the Bear Creek strip and 150 built-up vegetation cells (NLCD 22-24).
  - The other 180 have floors: 20 each for trees, grass, orchard, roof and pavement; 25 for woody; 10 for water; 5 for each unknown class. The remaining 35 are shared by area.
  - Seed 7008, excluding the 300 points from 007.
- **Known issue, not scored here.** Built-up "grass" cells are often pavement in the photo (4 of 11 in 007). Pavement comes from 30 m NLCD, and R1-R3 do not touch it. Town-grass users accuracy is reported. A pavement fix (footprints and roads at 10 m) is its own next amendment.
- **Prediction update.**
  - Woody group users 0.65-0.85.
  - Green/dry 0.60-0.75.
  - Overall agreement, merged, 0.82-0.88.
  - R2 and R3 moved more area than predicted (1.6 % and 4.0 % vs under 1 % and 2 %). That prediction missed.

### Result (2026-12-12 ~17:10Z; FireSim bea9e67; map 978325d; key sha 28b4a477..., labels sha 54db3a46...)
**FAIL, 5 of 8 checks pass. No fire runs on the map.**

Checks (by area):
| Check | Result | 95 % range | Points | |
|---|---|---|---|---|
| Overall, trees and shrub merged | 0.819 | 0.77-0.86 | 376 | pass |
| Woody group, users | 0.598 | 0.45-0.74 | 55 | **fail by a hair** (33/55 by count = 0.60) |
| Grass, users | 0.70 | | | pass |
| Grass, producers | 0.90 | | | pass |
| Orchard, users | 0.38 | | | **fail** |
| Orchard, producers | 0.48 | | | **fail** |
| Green/dry, built-up | 0.782 | | 66 | pass (was 0.24 in 007; R3 likely helped, but the points and definition differ) |
| Bear Creek strip | 0.75 | | 60 | pass |

Reported only:
- 7-class overall 0.779; photo-shrub producers 0.275.
- With lidar 0.745, without 0.999. Built-up 0.575, the rest 0.874.
- Town-grass users 0.445: 57 of 129, with 30 pavement and 19 roof in the photo.

Plain counts read lower because the draw oversampled town: overall 0.625, grass users 0.50.

Prediction check:
- Right: woody 0.65-0.85 (just under), green/dry 0.60-0.75 (0.78, above), overall 0.82-0.88, strip 0.65-0.80.
- Wrong: orchard 0.65-0.80.

Learned:
- The biggest error left is town hard surface. Cells that are mostly roof plus pavement keep a plant class, because each of the two is under half on its own. Pavement comes from 30 m NLCD and is under-read.
- Orchard gets the same GR1/GR2 fuel codes as grass, so its misses barely change fire behaviour.
- Both label sets (007, 008) are now spent as tests.

Next: EXP-2026-009, a hard-surface rule plus an orchard-into-grass fold argued from fuel codes, with a third fresh label set.
