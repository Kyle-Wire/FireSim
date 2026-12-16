# EXP-2026-019: M5, C1 and C1 + H2 rows on Berkeley 2014 and Wharton 2022 (the other DEV Pinelands fires)  (short proposal, T0 + T3)

Model / component: FireSim spread (M5; switches C1, H2)   Owner (thread): FireSim owner (Pinelands cycle)   Date: 2026-12-16   Status: Done: no verdict (Wharton 2022 outlines fail the A1 usability line; Berkeley 2014 withdrawn in A1)
Champion commit: M5   Candidates: C1, C1 + H2 (existing switches). Region coastal-nj / burlington-nj, hazard fire, bucket DEV.

1. **Question.** On Jones Road, R91 is about 8x short and C1 + H2 gets the size right but not the shape (EXP-014, 017, 018). Does the same
   order hold on the other two DEV fires, so that a crown-rate proposal (blend or calibrated) can rest on three fires, not one?
2. **Prediction.** On both fires: M5 area ratio under 0.4 at the first night pass; C1 over 1.5 by the end; C1 + H2 between 0.6 and 2.0.
   If either fire breaks that order, the Jones Road reading is that fire's weather, not the crown rate.
3. **Test.** T0 first (standing approval): observed outlines for Berkeley 2014 and Wharton 2022 by EXP-012's method (Sentinel-2 or
   Landsat dNBR scar plus VIIRS 375 m passes; Landsat 8 for 2014 if Sentinel-2 is missing), with their own pass lines (scar 0.7-1.3 of the
   reported acres; 90 % of detections on or within 400 m of it), fixed in an amendment before any scar is read. Then inputs by
   `scripts/pine_inputs.py` (LANDFIRE version before each fire), then T3: three rows each, seeds 0-2, run ids from `tools/os`, scored as EXP-014.
4. **Pass line.** "C1 + H2 is the Pinelands lead" if on at least 2 of the 3 DEV fires the scored night outline has Jaccard >= 0.45 and area
   ratio 0.6-1.6, and the final ratio is <= 2.0. Otherwise no crown-rate change is proposed from the Pinelands until the pool grows (EXP-011 A1).
5. **Cost.** T0 outlines about 1 h CPU (scene search and scar); T3 runs about 40 CPU min for both fires. No GPU, no TEST/SEALED fire.

## Amendment A1 (16 Dec 2026, before any Wharton 2022 or Berkeley 2014 detection, scene or scar is read)
Seen: only file listings (which archives exist), no data values.
- **Approval.** `exp.py approve FireSim/EXP-2026-019 --by coordinator --ref "coordinator approval 16 Dec 03:49Z, CPU"`.
- **Berkeley 2014 is withdrawn from this experiment (inputs fail the rule "fuels before the fire").** The LANDFIRE services offer LF 2016
  as the earliest version (LF 2014 / LF 1.4.0 is not distributed); LF 2016 Remap maps circa-2016 ground, after the April 2014 fires. HRRR starts
  30 Jul 2014, and the pool notes Berkeley as several fires. It stays DEV for a later case with a pre-fire fuel source.
- **Wharton 2022 (P06, 19 Jun 2022) inputs.** LANDFIRE **LF 2020** (LF 2.2.0, disturbance 2017-2020; LF 2022 is not distributed and
  LF 2023/2024 include the fire itself) from ScienceBase national zips, streamed and clipped as FireSim `data/_scripts/fetch_landfire_sb.py`;
  LF 2020 Elev; HRRR f00; IEM ASOS stations within 40 km (nearest 4 with data); Microsoft building centroids. Live moisture: Scott and Burgan
  scenario **L3** (herbaceous 90 %, woody 120 %), an assumption for a leafed-out June; not measured. Run length 40 h, seeds 0-2.
- **Observed outlines (method fixed now, as EXP-012/014).** VIIRS 375 m from the FIRMS yearly US files (S-NPP and NOAA-20, 2022; the NOAA
  EFIRE archive on AWS starts in 2024). Search box 39.45-39.90 N, 74.95-74.35 W, 18-26 Jun 2022. Sentinel-2 L2A dNBR >= 0.10 from the clearest
  scene before 19 Jun and the clearest after 22 Jun (both within 30 days, cloud < 30 % on the fire box), the scar = burned components touched by
  detections within 400 m. Usability: scar 0.7-1.3 of the 15,000 ac in the pool, and >= 90 % of detections on or within 400 m of it.
  Scored outlines: the first night VIIRS pass after ignition (D 375 m) and the final scar at 40 h, as EXP-014. If the scar fails usability,
  Wharton is scored on nothing and the experiment ends without a verdict.
- **Ignition.** Time: the first GOES-16 FDC CONUS fire pixel in the box on 19 Jun, minus 1 min (Jones Road's rule). Place: the centroid of
  the first VIIRS pass's detections on the scar, radius 150 m.
- **Rows.** M5, M5 + C1, M5 + C1 + H2 (H2 = `--hold-flame 2.44` without `--hold-after-event`), as EXP-014/017/018.
- **Pass line, amended for two fires.** "C1 + H2 is the Pinelands lead" if on **both** Jones Road and Wharton 2022 the scored night outline
  has Jaccard >= 0.45 and area ratio 0.6-1.6 and the final ratio <= 2.0. Jones Road already fails it (EXP-018, Jaccard 0.38), so the lead
  cannot pass in this experiment; Wharton's rows decide whether the order (R91 short, C1 over, C1 + H2 near size) holds on a second fire.

## Result (append only, never edit the lines above)

### Result, 16 Dec 2026 (outline step only; no model was run)
Script `scripts/wharton22_outlines.py` (viirs, goes, s2, score), outputs `results/pinelands/wharton22_*` and chart
`65_wharton22_outlines.png`. Observed data only.
- Sentinel-2 pair chosen by the A1 rule: **6 Jun 2022 -> 11 Jul 2022** (clouds 0.0 % and 0.2 % of the box).
- Scar (dNBR >= 0.10, components touched by detections within 400 m): **4,148 ha = 10,250 ac**, 86 components.
- **Usability line 1 FAILS: 0.68 of the 15,000 ac fixed in A1** (line 0.7-1.3). Line 2 passes: 402 of 402 VIIRS
  detections lie within 400 m of the scar.
- Ignition rule also fails as written: GOES-16 first sees a fire pixel at 19:56Z on 19 Jun, but VIIRS already had
  detections at 17:35Z and 18:26Z (2 and 3 pixels). The GOES rule would put ignition after the fire was already seen.
- VIIRS passes with detections: 19 Jun 17:35Z, 18:26Z (day); **20 Jun 05:54Z, 06:45Z, 07:35Z (night, 53/122/24)**; 20 Jun
  17:17-18:57Z (day); 21 Jun 06:26Z, 07:16Z.
- **By A1, Wharton 2022 is scored on nothing and EXP-019 ends without a verdict.** M5, C1 and C1 + H2 were not run on it.
- Not used for the verdict, recorded for the next proposal: news reports give **13,500 ac** at 95 % containment from the
  NJ Forest Fire Service (the 15,000 ac in the pool is a peak figure from one report). Against 13,500 the scar is 0.76.
  The A1 line stays as written; any second try fixes its reference acreage and ignition source before reading again.
- Reading: the scar is clean and the detections all sit on it, so the observed fire is fine as a second DEV fire;
  what failed is my reference number and the GOES ignition rule copied from Jones Road. That is a follow-up
  (EXP-020: fix the reference acreage to the NJFFS figure and the ignition to "first VIIRS or GOES pixel on the scar,
  minus 1 min", then fetch LF 2020 fuels and run the three rows), needing new approval.
