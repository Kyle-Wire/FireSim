# A36 step (3): how the blind fires are scored (written before any blind outcome is read)

PROTOCOL-FIRE sections 4 and 5, with A1-A3, A19, A34, A36-A38 (gridzip-lab 139a17e). The score is computed once per
fire by `scripts/blind_score.py`, which writes `results/a38/score/<fire>.json` and skips a fire that already has one.
`scripts/blind_table.py` then writes `TABLE.md`, `score.json` and `gates.png`.

## Seal

The scoring script refuses a fire if any of its runs has a `commit` whose model code (firesim/, scripts/run_fire.py,
scripts/wind_event.py) differs from FREEZE `code_commit` 52a2c69. The scoring files pinned in FREEZE (rescore.py,
seed_spread.py, merge_seeds.py, baselines.py, ...) are unchanged, last touched at 72ef21a. The new code for the
blind scores (house join, populations, B1/B2, Lahaina union, gates) is in `blind_score.py` and is committed with
this file, before it reads anything.

## Fires and what is scored

| Fire | Area (G3, overlap) | Houses (G1, G2, G4, G5) | Damage record |
|---|---|---|---|
| Almeda 2020 | yes | yes | USGS CC0 release, Fire_ID for Almeda; bldg_cond "B" = destroyed; Direct = population A, Direct + Indirect = population B (A3) |
| Lahaina 2023 | yes (union of the AM and PM runs) | no: no open damage record (A1) | - |
| Smokehouse Creek 2024 | yes | no: outside the USGS release, no other open record | - |
| Eaton 2025 | yes | yes | CAL FIRE DINS; destroyed = damage class above 50 % ("Destroyed (>50%)"); population A = DINS points; population B = A + Overture points within 2 km outside the final perimeter with no DINS point within 15 m, counted as survived |
| Palisades 2025 | yes | yes | as Eaton |
| Chimney Tops 2 2016 | not run (no pre-fire fuels) | not scored | - |

Gate status, fixed by A1/A3: the house gates G1, G2, G4 and G5 need at least four blind fires with damage records,
one outside California. Three fires have them (Almeda, Eaton, Palisades), so **G1, G2, G4 and G5 read "not scored"**.
Their numbers are still computed and reported. G3 is scored on the five fires that ran.

## The model's probability for a recorded building

A37: the model ran on Overture points. A1: for population A, the damage record's point is the building; it takes the
model probability of the nearest Overture point within 15 m (`p_model` of the merged 8-seed run, M5's S1 included).
A record with no Overture point within 15 m gets p = 0.7121 × (the share of seeds whose arrival at the record's 30 m
cell is within the run), the S1 loss share applied to the model reaching that place. That fallback is flagged, its
share is reported per fire, and every house score is also given on the joined records only.

Lahaina (area only): a cell is burned at time t (hours after the AM ignition, 2023-08-08T16:35Z) if the AM run
reaches it by t, or the PM run (ignited 8.33 h later) reaches it by t - 8.33 h, seed by seed (seed k of AM with seed k of
PM). The PM grid is put on the AM grid by nearest cell centre. Had Lahaina houses been scored, the loss would be
1 - (1 - p_AM)(1 - p_PM) seed by seed (A38).

## Outlines and the window (A38)

- Outlines: every dated outline in the fire's progression files (`perimeters/progression_*.geojson`), with the time
  the outline describes. FEDS outlines use the A19 VIIRS-pass time; an outline with no usable time is not scored.
  Each source's time field is named in the output.
- Window: outlines inside the first 24 h after ignition. Overlap (Jaccard and Sørensen, 30 m, mean over the 8 seeds)
  at every one of them. G3 is read at the last outline inside 24 h. If a fire has none inside 24 h, it is read at its
  first outline, up to 72 h.
- The final perimeter (`final.geojson`) is reported too: overlap with the model's state at 72 h, and the observed
  final area used by the circle baseline.
- Area ratio = modelled / mapped area at each scored outline.

## Scores per fire

1. Bits per building, populations A and B, probabilities clipped to [0.005, 0.995]: M5, B0, B1 (only 2021+ fires:
   Eaton, Palisades), B2, and the A34 baselines (a) no spread (p = 0.005) and (b) the fire's own observed loss share.
2. AUC, populations A and B, the same candidates.
3. Overlap and area ratio at every window outline: M5, (a) no spread (ignition cell only), (c) a circle of the
   observed final area centred on the ignition, its area growing linearly from 0 at ignition to the final area at
   72 h (the run window, as A34's baselines.py does with the run window).
4. Arrival time: not computed. Section 4 needs a calibration-fit sd, and none was fitted in A1-A38. Said in the table.
5. Count: modelled destroyed (sum of M5 p over population A) / observed destroyed. A3's USGS per-fire totals are
   printed beside G4 for Almeda.
- E0: not run on the blind fires; written as "E0 not run".

## Gate (section 5), on the scored blind fires

- G1: pooled bits per building (population B), M5 below each of B0, B1 and B2, and below each of them on at least
  two-thirds of the scored fires. B1 enters only where it is scored (2021+).
- G2: median AUC (population A) at least 0.05 above B1's and at least 0.70.
- G3: median Jaccard at least 0.51.
- G4: count ratio within a factor of 1.5 (0.667 to 1.5) on at least two-thirds of the scored fires.
- G5: pooled over buildings with M5 p in 20-80 % (population A): |observed destroyed fraction - mean p| at most 0.15.
- G1, G2, G4, G5 print "not scored (A1/A3: three blind fires with damage records)" next to their numbers.

## Disclosures printed with the result

Station re-pick from the ignition point (A38), with the 23 Nov centroid lists kept unused; the lost reproduction
check of Almeda seeds 1 and 2 (RUNLOG.md); Smokehouse Creek reached the box edge in all 8 seeds at 23.5-24.5 h;
F1 cells with no rule (Almeda 23,787, 21.4 km²; Eaton 3,453, 3.1 km²); A3's known destroyed totals beside G4;
records with no Overture point within 15 m; Overture 2026-11-18.0 postdates the fires; B1 on 2021+ fires only;
Chimney Tops 2 not run. No DINS address, parcel or value goes into any output: buildings appear only as counts and
scores.

## Fix after the first pass (2026-12-01)

The first pass timed the NIFC Operational Data Archive outlines by `DateCurrent`, a record-edit time, because the
field list had only the WFIGS spelling `poly_PolygonDateTime`. That breaks the rule above ("the time the outline
describes"). The list is now `t_pass_utc` (FEDS, A19), `poly_PolygonDateTime` and `PolygonDateTime` only. Outlines
with none of these are not scored. The first pass is kept unchanged in `pass1_superseded/`. No other rule changed.
