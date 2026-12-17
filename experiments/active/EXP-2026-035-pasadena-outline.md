# EXP-2026-035: Is the third DEV fire (P14 Pasadena Road, 26 Jun 2022) usable? Observed outline from open satellites  (short proposal, T0)

Model / component: FireSim test data (no model change)   Owner: Improve Pinelands fire, cycle 7   Date: 2026-12-17   Status: Proposed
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
