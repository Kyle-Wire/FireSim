# Urban step 1: building attributes filled on the seven fires

Share of buildings with a value (not empty, not 'Unknown'). Shares and counts only; no address, parcel, value or coordinate.

## Overture buildings (post-fire release, the only file with heights)

| Fire | Buildings | Height | Floors | Roof material | Roof shape | Facade material | Class | Height filled, by first source |
|---|---|---|---|---|---|---|---|---|
| marshall_2021 | 164,478 | 61 % | 2 % | 0 % | 0 % | 0 % | 62 % | Esri Community Maps 24 %, Microsoft ML Buildings 71 %, OpenStreetMap 70 % |
| east_troublesome_2020 | 23,651 | 53 % | 2 % | 0 % | 2 % | 0 % | 7 % | Esri Community Maps 26 %, Microsoft ML Buildings 51 %, OpenStreetMap 56 % |
| almeda_2020 | 104,622 | 58 % | 1 % | 0 % | 0 % | 0 % | 19 % | Esri Community Maps 26 %, Microsoft ML Buildings 63 %, OpenStreetMap 74 % |
| tubbs_2017 | 151,130 | 63 % | 1 % | 0 % | 0 % | 0 % | 42 % | Esri Community Maps 61 %, Microsoft ML Buildings 68 %, OpenStreetMap 63 % |
| camp_2018 | 72,209 | 93 % | 1 % | 0 % | 0 % | 0 % | 5 % | Microsoft ML Buildings 99 %, OpenStreetMap 81 % |
| eaton_2025 | 438,383 | 96 % | 0 % | 0 % | 0 % | 0 % | 90 % | Esri Community Maps 15 %, Microsoft ML Buildings 100 %, OpenStreetMap 97 % |
| palisades_2025 | 398,266 | 99 % | 1 % | 0 % | 0 % | 0 % | 93 % | Microsoft ML Buildings 97 %, OpenStreetMap 99 % |

## Pre-fire outlines

| Fire | File | Buildings | Fields besides geometry | Height |
|---|---|---|---|---|
| marshall_2021 | ms_buildings_prefire.gpkg | 129,506 | (none) | - |
| east_troublesome_2020 | ms_buildings_prefire.gpkg | 17,496 | (none) | - |
| almeda_2020 | ms_buildings_prefire.gpkg | 64,937 | (none) | - |
| tubbs_2017 | none on disk | - | - | - |
| camp_2018 | none on disk | - | - | - |
| eaton_2025 | overture_buildings_2024-12-18.0.parquet | 445,338 | id, bbox, version, sources | - |
| palisades_2025 | overture_buildings_2024-12-18.0.parquet | 413,314 | id, bbox, version, sources | - |

## CAL FIRE DINS inspections (California fires only)

| Field | tubbs_2017 | camp_2018 | eaton_2025 | palisades_2025 |
|---|---|---|---|---|
| inspected structures | 6,023 | 23,624 | 18,428 | 12,137 |
| DAMAGE | 100 % | 100 % | 100 % | 100 % |
| STRUCTURETYPE | 100 % | 100 % | 100 % | 100 % |
| ROOFCONSTRUCTION | 99 % | 82 % | 91 % | 94 % |
| EAVES | 33 % | 58 % | 63 % | 61 % |
| VENTSCREEN | 57 % | 71 % | 72 % | 77 % |
| EXTERIORSIDING | 97 % | 82 % | 97 % | 98 % |
| WINDOWPANE | 67 % | 77 % | 70 % | 84 % |
| DECKPORCHONGRADE | 0 % | 82 % | 95 % | 96 % |
| DECKPORCHELEVATED | 0 % | 82 % | 89 % | 87 % |
| FENCEATTACHEDTOSTRUCTURE | 0 % | 82 % | 93 % | 95 % |
| PROPANETANKDISTANCE | 0 % | 57 % | 42 % | 29 % |
| UTILITYMISCSTRUCTUREDISTANCE | 0 % | 42 % | 46 % | 25 % |
| YEARBUILT | 0 % | 100 % | 97 % | 96 % |

## Reading

- Roof and facade materials are empty on every fire in Overture (and so in OpenStreetMap and Microsoft): material terms cannot come from them.
- Heights exist only in the post-fire Overture release. Joined to pre-fire outlines they would miss destroyed buildings that were never re-mapped, and the miss is tied to the outcome. So height terms from that file would leak; a pre-fire height source is needed.
- Materials exist only in DINS, on the four California fires, and only for inspected structures (mostly the damaged and nearby ones). That is the step-3 California-only pass, with its own lead rule written first.
- So step 2's all-fire terms use outlines only: spacing, density, clusters, ember and radiant kernels, building roughness from plan area. Height enters only through a fixed assumed height (stated), until a pre-fire height source is approved.
