# EXP-2026-028: Where does the model put its Jones Road day-2 overrun?  (5-line proposal, T0)

Model / component: FireSim day-2 spread   Owner: FireSim owner (Pinelands cycle 5)   Date: 2026-12-16   Status: Proposed
Champion: M5 (no model change)   Candidate: C1 + CS1 (EXP-026)   Bucket: DEV (Jones Road 2025, spent).

**Seen before this proposal (disclosed).** EXP-027 (all of it): the real fire stopped on mostly open edges with unchanged wind speed,
a sea breeze turned the wind from 267 to 112 deg on the day-2 afternoon, and distance to water/streams is a single-fire gate lead.
EXP-026 run summaries and score files (areas, ratios, 794-924 building points lit, 3,800-4,400 spot fires). The C1 + CS1 arrival grids
have not been opened since EXP-026 scored them; no road, water, fuel or hour split of the model's day-2 area has been made.

1. **Question.** Of C1 + CS1's day-2 growth (07:47Z 23 Apr to 40 h, outside the final Sentinel-2 scar), how much is (a) reached only by
   crossing a major road or Overture water line from the model's 07:47Z fire (a barrier/ember fault physics can fix), (b) connected open
   fuel that the real fire simply did not take (suppression or fuel, EXP-027's S), and when does it burn (morning NW-N wind, sea-breeze
   afternoon, south-wind night 2, after the H3 hold at 35 h)? It also reads LF 2024 fuel codes on the model-only and real day-2 ground (F).
2. **Prediction.** Crossed share 0.30-0.60 of the model-only day-2 area; connected open share 0.40-0.70. More than half of the model-only
   day-2 area burns before the sea breeze (hours 15.5-23, wind from NW-N). Growth after hour 35 (H3 on) is under half the hour 20-35 rate.
   The fuel mix of the model-only ground is within 15 points of the real day-2 ground on SH8 share (F not a lead). Confidence 45.
3. **Test.** T0. On THE-COW: copy `arrival_seed{0,1,2}.npz` and `buildings.npz` of run FIRE-NJC-20261216-0006 into
   `results/pinelands/exp026_runs/FIRE-NJC-20261216-0006/` and write LF 2024 FBFM40 and CBD on the same 30 m grid
   (`exp028_fuels.npz`) with `scripts/pine_day2_model.py export`. Then on any host `scripts/pine_day2_model.py score`: barrier mask =
   Overture major roads + water (EXP-027 layers) rasterised at 30 m; connected components of the non-barrier grid; model-only day-2 cells
   outside the component(s) of the model's 07:47Z fire = crossed. Hourly model-only growth from the arrivals. Seeds 0-2, median.
4. **Pass line (fixed now).** "Barrier lever" if the crossed share is >= 0.40 (median of seeds). "Suppression residual" if the connected
   open share is >= 0.60: then no physics change is proposed for day 2 and the next step is a scoring amendment (day 2 report-only
   where containment was reported) plus a containment-line read. Between the two: mixed, report both and pick by the water gate lead.
5. **Cost.** THE-COW under 5 CPU min (copy, one raster read); cloud scoring under 0.1 core-hours. No model run, no GPU, no TEST/SEALED.
