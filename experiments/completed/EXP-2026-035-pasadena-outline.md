# EXP-2026-035: Is the third DEV fire (P14 Pasadena Road, 26 Jun 2022) usable? Observed outline from open satellites  (short proposal, T0)

Model / component: FireSim test data (no model change)   Owner: Improve Pinelands fire, cycle 7   Date: 2026-12-17   Status: Done: NOT USABLE (two patches 600 m apart; one-fire rule)
Champion: M5   Bucket: DEV (P14, drawn in EXP-034).

**Seen before (disclosed).** News only: 315 ac on 27 Jun 2022 near Pasadena Road, Woodland and Manchester townships, Brendan T. Byrne
State Forest (CBS Philadelphia); "fully contained" 27 Jun (News12). No scene, detection or fuel value read. From the cloud FIRMS VIIRS and the
element84 STAC are blocked; Sentinel-2 COGs (sentinel-cogs on S3) and GOES-16 FDC are reachable.

1. **Question.** Does P14 have an observed scar and a time tie good enough to score a model row (final area and shape), before any
   LANDFIRE or model step is spent on it?
2. **Prediction.** A clean S2 scar of 100-160 ha (0.8-1.25 of 127 ha); GOES-16 (2 km) sees 0-3 scans (small fire): ignition time from
   GOES likely missing, so the time tie comes from VIIRS on THE-COW or from the news afternoon start. Confidence 55 that it is usable.
3. **Test.** T0, cloud. Search box 39.82-40.02 N, 74.65-74.30 W. Sentinel-2 L2A (MGRS tiles covering the box) read straight from the
   sentinel-cogs bucket: the clearest scene 6-25 Jun 2022 and the clearest 28 Jun-27 Jul 2022 (box valid > 98 %, least cloud), dNBR
   >= 0.10 (B8A, B12, 20 m), cloud/shadow/water masked by SCL, as EXP-019 A1. GOES-16 ABI FDC CONUS fire pixels in the box 26 Jun 12Z
   to 28 Jun 00Z. Scar = burned components (8-connected) touched within 3 km by a GOES fire pixel; if GOES sees none, the largest
   component >= 20 ha within the box, flagged "no satellite time tie".
4. **Pass line (fixed now).** Usable for a final-scar score if the scar is 0.7-1.3 of 315 ac (127.5 ha) and is one fire (one component,
   or components within 500 m). Timed outlines are not scored unless VIIRS passes (THE-COW, FIRMS) later tie them. If not usable, P14 stays
   DEV but no model row is run on it, and C1 + CS1 stays at two fires.
5. **Cost.** Under 0.2 core-h, ~0.3 GB streamed. Standing approval (T0, CPU < 1 h, DEV).

## Result (append only, never edit the lines above)
2026-12-17 ~03:30Z, `scripts/p14_outlines.py s2|goes|score`, cloud T0 (no run id minted: no model job). Cost 0.03 core-h, ~0.3 GB streamed.
Files `results/pinelands/p14_outlines.json`, `p14_s2_scenes.json`, `p14_goes16.json`, `p14_scar_20m.npz`, chart `81_p14_pasadena_outline.png`.
- **Scenes:** pre 6 Jun 2022 (cloud 0.002 %), post 4 Jul 2022 (0 %), tile 18TWK covers the whole box (valid 100 %).
- **GOES-16:** first fire pixel 22:26Z 26 Jun at 39.903 N, 74.448 W (afternoon start, as the news says); 5 scans with fire, last 00:46Z 27 Jun.
- **Scar:** 163 ha tied by GOES (ratio **1.28**, inside 0.7-1.3) but in **two patches about 600 m apart** (north 106 ha in two pieces,
  south-east 63 ha), so the "one fire" test (components within 500 m) **fails**. Two larger untied burned patches lie 3-5 km south
  (138 and 90 ha; not GOES-tied, cause unknown).
- **Pass line: NOT USABLE.** No model row is run on P14 and C1 + CS1 stays at two fires. P14 stays DEV (now seen: spent for
  scoring). Changing the 500 m rule after this look would be post hoc, so it is not done here.
- **Prediction.** Scar size right (1.28 inside 0.8-1.25? no: just above the predicted band, inside the pass band); GOES sees it (predicted
  0-3 scans: 5). Usable at 55: wrong.
- **Learned.** A 300-ac Pinelands fire breaks into pieces at 20 m (roads, firebreaks, burnouts): the "one fire" test needs to be set for
  small fires before the next DEV draw, not after. The pool's other DEV fires are big ones; a small-fire DEV case is only worth it with VIIRS
  (THE-COW, FIRMS) to tie the pieces in time.
- **Next.** A pool amendment A2 (written before any other DEV fire is opened): the one-fire rule for small fires (pieces tied by
  VIIRS or GOES within 1 km), and a second DEV draw from the A1 TEST list is NOT allowed (they are held out). So no third scored DEV fire
  this cycle.
