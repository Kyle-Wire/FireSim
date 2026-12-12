# Our own WUI fuel map: research and design spec (11 Dec 2026)

Status: research and design only. No fire model was run. A small prototype tile was built over the Bear Creek Greenway at
Talent, Oregon (section 6). Every source below was opened in this session unless it is marked **[not opened]**. A source
that failed to load says so.

## 1. Problem

FireSim reads LANDFIRE FBFM40 on its 30 m grid (`firesim/real.py`). `fields()` in `firesim/landscape.py` is evaluated on
that 30 m grid (`RealFire.coarse`), and `RealFire.slice` repeats each 30 m value 3 x 3 to make the 10 m solver grid. So
today the solver sees 30 m fuel blocks, even though it runs at 10 m.

In and around towns the LANDFIRE map is wrong in ways that decide the fire:

- The Bear Creek Greenway (a 30-100 m strip of Himalayan blackberry that carried Almeda) is mostly FBFM 91 (NB1 urban,
  not burnable).
- Irrigated pasture and orchards are coded as dry grass (GR2).
- Almeda's reported ignition sits in a non-burnable cell (FL0, FL2, FL10).

Sandbox tests say only the fuel can fix this. COR-S1 needs the strip to be fuel. COR-S2 holds the fire to the corridor
only when the fields beside it are green. LB-S1 and EM-S1 show that the fire's shape and the ember fan width each remove
only 10-25 % of the sideways escape (`sandbox/REPORT.md`).

**Goal.** Build a 10 m fuel map for WUI areas. Each cell gets an FBFM40 code plus a few overrides (green or not, canopy,
structure flags). The map replaces LANDFIRE only inside a town mask. LANDFIRE stays as it is everywhere else.

## 2. Hard rules this design follows

- Inputs are free, open data that allow commercial use: public domain, CC0 or CC BY. NC and ND are out.
- Share-alike licences (ODbL) are allowed but flagged. Section 3.3 explains why.
- No City of Philadelphia data.
- No third-party AI models or pretrained weights. Any classifier is our own, trained by us from scratch on our own labels.
- Downloads are untrusted data: own folder per download, scripts kept apart, Python run with `-I`.
- Ideas travel, code does not.

## 3. Candidate inputs

### 3.1 Table

Licence wording is quoted from the page named in the last column, which was opened this session. "Reached" says whether
this cloud container could download it today (section 6.1).

| Input | What it gives the fuel map | Resolution | Vintage / revisit | Coverage | Licence | Access route | Reached |
|---|---|---|---|---|---|---|---|
| **NAIP** aerial imagery | Shrub vs lawn vs bare at sub-metre scale; NDVI from the NIR band; hand labels | 0.6 m standard since 2018 (0.3 m optional); 1-2 m before | Leaf-on, growing season; "no more than 3 years" between flights, usually every other year | CONUS by state | Public domain (usa.gov label 1.0) [N1] | USDA/USGS EarthExplorer; cloud copies (Planetary Computer, AWS) | No (Planetary Computer blocked) |
| **USGS 3DEP lidar** (point clouds) | Canopy height, cover, shrub layer 0.5-4 m, canopy base height; roof detection | Point clouds, typically >= 2 pts/m2 (QL2) | One acquisition per project, years apart | Patchy; not Talent, OR (checked, section 6) | US Government public domain [N2] | `s3://usgs-lidar-public` (EPT, no account); `usgs-lidar` raw LAZ (requester pays) | Yes (bucket), but no tile over Talent |
| **State lidar via NOAA Digital Coast** (DOGAMI for Oregon) | Same as 3DEP | 2009 Medford: >= 8 pts/m2 design (7.7 measured); 2022-23 Jackson County: 17.8 measured | 29 Apr - 12 May 2009 (pre-fire); 14 Nov 2022 - 30 Jun 2023 (post-fire) | Rogue Valley | 2022-23: CC0 1.0, access constraints none [N3]. 2009: "Access Constraints: None", no licence named [N4]; confirm with DOGAMI before product use | `noaa-nos-coastal-lidar-pds` S3 (EPT ids 1171 and 14002) | Yes |
| **NLCD Tree Canopy Cover** (USFS TCC) | Tree canopy % where no lidar | 30 m | 2011, 2013, 2016, 2019, 2021 | CONUS | "can be used without additional permissions or fees" [N5] | MRLC, USFS raster gateway | No (both hosts blocked) |
| **Annual NLCD** (land cover, impervious) | Developed classes for the town mask; fractional impervious for pavement | 30 m | Annual, 1985-2023 | CONUS | Public domain (usa.gov label 1.0) [N6] | USGS, MRLC | No (MRLC blocked) |
| **USDA CDL** | Orchards (each tree crop), vineyards (grapes), pasture/grass (62), hay | 10 m from 2024; 30 m for 1997-2023 | Annual | CONUS | "public domain and free to redistribute" [N7] | NASS CropScape | No (blocked) |
| **Irrigation**: IrrMapper | Irrigated vs not, per year | 30 m | Annual, 1986 on | 11 western states | CC BY 4.0 [N8] | Earth Engine asset (needs an export route we own) | Not tried |
| **Irrigation**: LANID | Irrigated land | 30 m map (the page I opened is its HUC12 water-use product) | 2018-20 (that release) | CONUS | Public domain (usa.gov label 1.0) [N9] | ScienceBase / Zenodo | Not tried |
| **LANDFIRE EVT, FBFM40, FCCS** | Kept outside towns; EVT for riparian/shrub/ag hints inside | 30 m | LF2016 Remap, LF2020, LF2022-2025 | CONUS | FCCS 2023: public domain (usa.gov label 1.0) [N10]. LANDFIRE is a USGS/USFS product; FireSim already uses it | landfire.gov / LFPS | No (blocked); FireSim already has LF2016 on THE-COW |
| **Overture buildings** | Footprints, some heights, OSM `class` (incl. `static_caravan`) | Vector | Monthly releases (2026-11-18.0 used) | Global | Theme licence ODbL; "© OpenStreetMap contributors" [N11] | `s3://overturemaps-us-west-2` | Yes |
| **Overture base (land_use, water) and transportation** | Parks, managed grass, pitches, golf, cemetery, orchard; streams; roads by class | Vector | Monthly | Global | ODbL (theme level) [N11] | Same bucket | Yes |
| **Microsoft building footprints** | Footprints (ML-derived from imagery) | Vector | US 2017 release used 2014-15 imagery; later releases mixed | US and global | ODbL [N12] | Microsoft blob / GitHub | No (blocked); FireSim already has a pre-fire copy for Almeda, Marshall, ET |
| **USA Structures** (FEMA/ORNL) | Footprints of structures > 450 ft2 | Vector | Updated 1 Apr 2025 | US | US government works [N13] | FEMA GIS hub | No (blocked) |
| **OpenStreetMap** direct | Same tags as Overture base, plus tags Overture may drop (e.g. trailer parks) | Vector | Live | Global | ODbL, attribution and share-alike [N14] | Overpass / Geofabrik | No (Overpass blocked) |
| **Sentinel-2 L2A** | NDVI, NDMI and relative greenness through the dry season (irrigation, curing) | 10 m (B2-4, B8), 20 m (B11-12) | About 5 days (two satellites) | Global | Copernicus Sentinel data licence: reproduce, distribute, adapt; attribution "Contains modified Copernicus Sentinel data [Year]" [N15]. The page does not name commercial use; the linked PDF was not read | Copernicus Data Space; AWS / Element84 | No (Element84 blocked) |
| **Landsat 8/9 (and 5/7)** | Same indices at 30 m; long history (A47 already uses it) | 30 m | 16 days per satellite | Global | "no restrictions ... it can be used or redistributed as desired" [N16] | USGS, AWS | No (LandsatLook blocked) |
| **NHD / NHDPlus HR** | Stream lines for the riparian rule (FL3 used named NHD flowlines) | 1:24k-class vector | Updated irregularly | US | No licence named on the catalogue page I opened [N17]; USGS federal product | USGS TNM | No (blocked); FireSim already has it for Almeda |
| **Meta/WRI canopy height** | 1 m canopy height from satellite imagery | 1 m (Maxar) | Mixed; this tile 11 Oct 2019 and 23 Feb 2020 | Global | CC BY 4.0 [N18] | `s3://dataforgood-fb-data/forests/v1/` | Yes |

Notes on two inputs:

- **Meta/WRI canopy height is the output of Meta's own AI model** (a vision transformer trained on aerial imagery and GEDI
  lidar; the registry lists the model weights beside the data [N18]). The licence is fine. But using its pixels means
  leaning on a third-party model even if we never run it. I keep it as a cross-check only, never a rule input, until Kyle
  rules on it. Section 6 also shows that it misses shrubs.
- Microsoft footprints, USA Structures and NLCD TCC are made by other people's models too. I treat them as data products,
  the same way FireSim already treats LANDFIRE and the Microsoft pre-fire footprints. This reading is Kyle's call.

### 3.2 Recommended core set

- **Lidar** (3DEP or state lidar through NOAA): the only input that sees a blackberry strip under or beside trees. Public
  domain or CC0.
- **NAIP**: fine texture and NIR. Public domain.
- **Sentinel-2** (Landsat before mid-2015): dry-season greenness, which separates irrigated from dry fuel. Copernicus
  licence, attribution required.
- **CDL**: crop type. Public domain.
- **Annual NLCD** (impervious and developed classes): the town mask. Public domain.
- **Footprints**: USA Structures (US government works) or pre-fire Microsoft footprints (ODbL), plus lidar roof detection.
- **NHD**: streams.
- **LANDFIRE**: everything outside towns.

Overture/OSM is the best source of park, golf, cemetery and mobile-home tags. It comes with the ODbL caveat below.

### 3.3 The ODbL caveat

OSM, Overture's ODbL themes and Microsoft footprints are all ODbL. ODbL allows commercial use, but anything we "alter or
build on" may be distributed "only under the same license" [N14]. A fuel raster rasterized partly from OSM roads,
buildings or parks is plausibly a derivative database.

- Using it inside FireSim to make a report is one thing.
- Publishing or selling the fuel map itself may require releasing it under ODbL.

Options:

1. Build the core map from public-domain inputs only: lidar roofs and USA Structures for buildings, NLCD impervious for
   pavement, NHD for streams.
2. Keep ODbL tags as a separate, optional override layer.

Kyle or counsel should rule before any fuel map leaves the building.

## 4. Method: 10 m cell to fuel model

### 4.1 Where it applies

**Town mask (fixed rule, no perimeter or damage record read).** Cells inside it are:

- Annual NLCD developed (classes 21-24) in the year before the fire, or
- cells with at least 4 buildings per hectare within 100 m,

plus a 300 m buffer around either. Inside the mask, the WUI map replaces LANDFIRE. Outside it, LANDFIRE FBFM40, CC, CH, CBH
and CBD are used unchanged.

- Where the WUI map's class is "unknown", the LANDFIRE code is kept unless it is 91.
- A cell that is 91 and unknown takes the yard rule (class Y below).

**Grid.** Use the fire's 30 m LANDFIRE grid split 3 x 3, so the 10 m map aligns with the solver cells.

### 4.2 Measurements per 10 m cell

| Name | Definition (own rule unless sourced) | From |
|---|---|---|
| `roof` | Share of the cell under a roof. A roof is a footprint, or a 1 m lidar cell whose returns above 2 m are >= 90 % single returns (a hard surface), opened and closed, patch >= 20 m2 | Footprints (pre-fire vintage) + lidar |
| `paved` | Share under pavement: road lines buffered by class half-width (own table; in the prototype, motorway 12 m down to service 3 m), checked against NLCD fractional impervious | Roads + NLCD |
| `water` | Share under water polygons or buffered stream lines | NHD (Overture in the prototype) |
| `cc4` | Share of first returns more than 4 m above ground | Lidar |
| `shrub` | Share of returns 0.5-4 m above ground among all returns at or below 4 m (sees shrubs under trees) | Lidar |
| `herb` | Share of first returns 0.15-0.5 m above ground (tall grass) | Lidar (weak at 8 pts/m2) |
| `h95` | 95th percentile height of non-roof returns | Lidar |
| `green` | Dry-season greenness flag: median NDVI and NDMI over the 6 weeks before ignition (or 1 Aug - 15 Sep for a season map) above thresholds fixed on our own labels, and relative greenness against the pixel's own record as in A47 | Sentinel-2 / Landsat |
| `crop` | CDL class of the fire year (or the year before) | CDL |
| `tag` | Park, managed grass, pitch, golf, cemetery, orchard, vineyard, farmland, mobile-home | Overture/OSM (optional layer, section 3.3) |
| `d_stream` | Distance to a named NHD flowline, or one draining >= 30 km2 (the FL3 rule) | NHD |

**Where there is no lidar,** `cc4` comes from NLCD TCC, and `shrub` comes from our own NAIP classifier. That classifier is
trained by us on our own labels: no pretrained weights; a gradient-boosted tree or small CNN initialised at random. The
class then carries a "no lidar" flag and a lower confidence.

### 4.3 Classes, fuel models and overrides

The rules run in this order, and later rules win.

FBFM40 numbers are Scott and Burgan (2005) as transcribed in `firesim/data/fbfm40.csv`. The parameters quoted (depth,
loads) come from that file. GTR-153 itself was not reopened this session.

"Green" means the cell gets A47/AG1's live moisture (`green_moist` 1.2/1.2) through `fields(green=...)` and takes no ember
ignitions (AG1's `p_ign_green 0`). It is a label, not a switch: the cell still burns if its fuel can carry fire at that
moisture.

| # | Class | Rule | FBFM40 | Overrides | Why this fuel model |
|---|---|---|---|---|---|
| R | Roof | `roof` >= 0.5 | 91 (NB1) | `structure`: the house model (`firesim/structures.py`) owns it | A house is not a surface fuel; it burns through the house model |
| P | Pavement | `paved` >= 0.5 | 91 | The thin-road rule A8 still applies | Non-burnable surface |
| W | Water | `water` >= 0.5 | 98 (NB8) | | |
| M | Mixed lot | `roof` + `paved` > 0.3 and none of the above | Fuel of the vegetated part (below) | `veg_frac` = 1 - built, stored for a later load scaling | Rothermel has no partial cell; keep the vegetated part's model and record the fraction |
| T1 | Irrigated lawn / park / sports turf | Herbaceous (`shrub` < 0.25, `cc4` < 0.4) and `green` | 101 (GR1) | green | GR1 is the lightest grass (0.4 ft deep). With green live herb the dynamic transfer moves no herb to dead (A47 section 0), so it barely spreads. Same treatment as COR-S2 (b) |
| T2 | Dry lawn, vacant lot, roadside grass | Herbaceous and not `green`, `herb` < 0.25 | 101 (GR1) if mown (managed tag or lidar height < 0.15 m), else 102 (GR2) | `curing` from A52 F2 | GR2 is what LANDFIRE already uses for dry grass. GR1 for short mown dry turf is our own split |
| T3 | Tall dry grass / weedy lot | Herbaceous, not `green`, `herb` >= 0.25 | 104 (GR4, 2 ft deep) | `curing` | The lidar sees grass above mowing height; GR4 is the dry-climate model with that depth |
| S1 | Ornamental shrub / hedge | `shrub` >= 0.25 (or first-return shrub share >= 0.3), `cc4` < 0.4, `d_stream` > 60 m | 142 (SH2) if `h95` < 1.5 m, else 145 (SH5) | green if `green` | Own split by height. Sandbox it before any real-fire use |
| S2 | Riparian shrub thicket (blackberry type) | Same shrub test, `d_stream` <= 60 m | 147 (SH7), with SH5 and SH9 as sandbox arms | green only if NDMI says the interior is wet | FEIS: Himalayan blackberry forms "a continuous horizontal fuelbed", canes 1-7 m long, up to 525 canes/m2, "large amounts of litter and standing dead canes"; foliage "explosively flammable"; but wet riparian interiors "failed to carry fire" [N19]. SH7 (6 ft deep, 5.3 t/ac 10-h, 2.2 t/ac 100-h) is the high dead-load dry shrub; COR-S1 already used an SH7-like strip. The model is chosen in the sandbox (WUI-S1) before Almeda is run |
| S3 | Trees over shrub understory | `cc4` >= 0.4 and shrub test | 165 (TU5) | Canopy from lidar (`cc` = `cc4`, `ch` = `h95`, `cbh` = lowest height with return density above half its peak, own rule) | FL3 used TU5 for riparian tree cells; keep that |
| S4 | Yard / park trees over lawn | `cc4` >= 0.4, no shrub | 161 (TU1) | Canopy from lidar; green if `green` | Low-load timber-grass-shrub; the lawn under the trees is the surface fuel |
| A1 | Orchard / vineyard | CDL tree crop or grapes, or orchard/vineyard tag | 101 (GR1) if `green`, else 102 (GR2) | green; no crown (orchard canopy is not a conifer crown) | The row floor is mown grass. Irrigated orchards are the AG1 case |
| A2 | Pasture / hay | CDL 37 (hay), 62 (pasture/grass), 176 (grassland/pasture), or farmland tag | 101 if `green`, else 102 | green; `curing` | The case LANDFIRE codes as GR2 everywhere; greenness decides |
| H | Mobile home park | >= 6 `static_caravan` (or trailer-park tagged) units within 70 m | Surface fuel by the rules above | `mh_park` flag for the house model: denser spacing; ignition parameters looked up separately (no source opened here) | OPB reported whole "trailer parks in Talent and Phoenix" destroyed (FL_corridor.md). The prototype found the 2009 lidar roofs of parks that are gone in 2023 |
| Y | Yard rule (unknown inside town) | None of the above; LANDFIRE says 91 | 102 (GR2) if `herb` or NDVI says vegetated, else 91 | | Same intent as U1 (FM9 for developed EVT) but by what is there, not by EVT name |

**Amendment 12 Dec 2026, before any scoring:** evergreen hillside forest reads green all year in NDVI, which says nothing about
litter moisture; the green-tree rule (S4's "green if `green`") is limited to developed land. Developed land is NLCD 2019
classes 21-24, or cells with at least 1 FEMA building within 100 m. Elsewhere, tree cells without shrubs keep LANDFIRE's timber
fuel model (161-189, as in M5) and are never green. Where LANDFIRE has no timber code under trees the lidar sees, they take TU1 (161),
not green. S3 is unchanged. No burn or damage record had been read for this map when this was written. Seen before writing it: 86 %
of the map area's CDL evergreen-forest cells read green in July-August 2020. The build table gives both versions' areas.

**Amendment 2, 12 Dec 2026, before any scoring:** NLCD class 21 (developed open space) counts as developed only if a FEMA building is
within 100 m; classes 22-24 stay as they are. Reason, seen in the first build (1fbda2d): 4.1 km2 of green trees lay over 100 m from
any building, many along forest roads that NLCD maps as class 21. No fire had been run and no burn or damage record read.

**Amendment 3, 12 Dec 2026 (EXP-2026-008), written after EXP-2026-007 failed on shrub and green/dry, and before the rebuild and any new
label.** Each rule is argued from how the inputs are made and is not fitted to the 007 labels, which are spent.
- **R1, tree.** A cell is tree when lidar cc4 >= 0.40 or USFS TCC 2019 >= 0.40: the lidar is 11 years older than the fire. Lidar shrub
  cells that TCC calls tree become S3.
- **R2, orchard.** A CDL orchard or vineyard cell is A1 only with woody cover (lidar shrub_top, lidar cc4 or TCC 2019 >= 0.10). Otherwise
  the rules go on as if CDL named no crop. Without lidar that leads to the unknown rules.
- **R3, green.** On developed land (amendment 2), a grass or shrub cell (T1-T3, A2, S1, S2) is green on Sentinel-2 NDVI >= 0.40 and NDMI >= 0
  alone. The curing term's peak comes from 30 m Landsat, which mixes roofs and streets in there. S2 keeps its wet-interior test. Elsewhere,
  and for trees and orchards, green is unchanged.
- **WOODY, the fallback of R1** (EXP-2026-008 A1; after the first rebuild, before any new label). R1 moved only 15 % of the shrub area, so
  shrub could not reach its pass line. S1 is now "woody, unknown height" with fuel TU5 (165) until newer lidar exists, because the 2009
  lidar cannot tell a shrub from a tree that has grown since. It keeps R3's green test. S2 keeps its class and fuel.

**Amendment 4, 12 Dec 2026 (EXP-2026-009), written after EXP-2026-008 failed and before the rebuild and any new label.** Of 129 town-grass
points in 008, 49 were roof or pavement in the photo. The rules follow from how the inputs are made; the 008 labels set no number here.
- **H1, hard cell.** A cell is hard (FBFM 91) when `roof` + `paved` >= 0.5. Its class is the larger of the two; a tie is roof. This replaces
  the two separate >= 0.5 tests of rows R and P. Row M (mixed lot) is now 0.3 to 0.5.
- **H2, where the pavement lies.** Per 30 m cell the paved area is still NLCD impervious 2019 minus the roof area. It now fills the nine 10 m
  cells whole, lowest July 2020 NAIP NDVI first, instead of being spread over them. Roads of US Census TIGER/Line 2020 go in before that and
  always stay. Where a road is larger than what NLCD leaves, the road wins, and only there does the 30 m total rise above NLCD's. The build
  reports that area.
- **Road widths** (our own round figures, fixed before the rebuild): S1100 12 m per carriageway, S1200 14 m, S1400 9 m, ramps and service
  drives (S1630, S1640) 8 m, parking-lot roads (S1780) 6 m, alleys (S1730) 5 m. 4WD tracks, private and internal roads, walks and paths are
  left out, because TIGER does not say they are paved. Some rural S1400 roads are gravel; they count as hard too, since gravel does not burn.
- **H3, orchard.** A1 is grass with a crop note. It already had grass's fuel codes (GR1 or GR2 by its own green test), so no fuel changes. It
  keeps its class number as the note and is counted and scored as grass.

**Amendment 5, 12 Dec 2026 (EXP-2026-009, withdrawn before its draw), written before the rebuild.** H1 and H2 are undone; H3 stays. Read on
008's 390 spent points, amendment 4 left built-up land at 0.573 right (0.577 before) and town-grass users at 0.459 (0.454 before). The amount
of hard surface in town is right (51 % against 49 % in the photo labels); its place at 10 m is not. Numbers and scripts:
`results/wui/v1c_sizing/`.
- **The map is 978325d's again, cell for cell.** Rows R, P and M hold as first written. The TIGER roads are not used.
- **New flag, "hard share uncertain"** (`HARD_UNSURE`, bit 16 of the flags raster): every built-up cell, meaning NLCD 2019 class 22-24, or
  class 21 within 100 m of a FEMA building. There the split between plants, pavement and roof in a 10 m cell is not reliable. It is a label,
  not a switch: no class, fuel or green flag changes. V2 (burned vs unburned) uses roofs only there.

Where a cell's vegetated part is mixed, the class with the largest vegetated share wins. Ties go to the more flammable
class.

### 4.4 Into FireSim

**New switch:** `RealFire.use_wui_fuel(path)`. With it off, the run is M5 bit for bit. With it on:

- It reads a 10 m GeoTIFF stack: `fbfm40`, `green`, `cc`, `ch`, `cbh`, `cbd`, `class` and `flags`, aligned to the fire's 30 m
  grid split 3 x 3.
- `fields()` is evaluated at 10 m inside the town mask only. That is one extra `fields()` call per hour on the mask cells.
- The result is pasted into the arrays `slice()` builds.
- `coarse()` (embers, houses) takes, for each 30 m cell, the area-weighted `fli`/`hpa` and the most flammable `kind` of its
  nine 10 m cells.
- The ember receptivity flag carries `green` (AG1 semantics).

Cost: the Almeda town mask is a few hundred km2 at most, so this is about +30 % per hour, not 9x the whole box.

**Order of switches:** `use_fuel_disturbance` → `use_wui_fuel` (replaces `use_urban_fuel` and `use_creek_fuel` inside the
mask) → `use_roads` → `use_ign_snap`.

## 5. Validation plan (written before any WUI map is scored)

The fire is the independent unit. Every score sits beside its baselines:

- LANDFIRE FBFM40 recoded to the same classes;
- LANDFIRE with U1 and FL3 (today's best switches);
- "all vegetation burnable at GR2".

**V1, class accuracy (no fire data needed).**

- On each fire's town mask, draw 300 stratified random 10 m points.
- Label them by hand from pre-fire NAIP (our own photo-interpretation, written to a labels file with date and labeller).
- Report a confusion matrix per class and fire, with leave-one-fire-out for any thresholds or classifier.
- The pass rule is fixed before labelling. Suggested: overall agreement >= 0.75, and the riparian-shrub and green-turf
  classes each with user's and producer's accuracy >= 0.6, on every held-out fire.

**V2, burned vs unburned vegetation inside town footprints (the question that matters).**

- Population: vegetation cells (classes T, S, A) inside the town mask and inside the fire's final perimeter.
- Label each cell burned/unburned from pre- and post-fire Sentinel-2 dNBR at 10 m.
  - The threshold is fixed beforehand and checked by hand on 100 cells against post-fire NAIP.
  - Cells within 10 m of a destroyed building are reported apart, because a burning house scorches what is next to it.
- Score: AUC of a fuel-only rank against the burned label. The rank is the Rothermel head-fire rate from `fields()` at the
  fire's own first-6-hour mean wind and moisture, with no spread run.
- Also report the burned share per class.
- The confound: vegetation near burned houses burns more for reasons other than its fuel. Control for it by stratifying on
  distance to the nearest destroyed building (0-10, 10-30, 30-100, > 100 m) and reporting AUC within each band.

**V3, fire runs.** These go through the fast loop (section 7) with the one-line rule.

**Hold-out.**

- Almeda, Tubbs, Marshall, East Troublesome, Camp, Eaton, Palisades, Lahaina, Smokehouse Creek and Chimney Tops 2 are
  calibration fires or spent blind fires (Chimney Tops 2 is unrun). Use them for building and for leave-one-fire-out.
- The A42 TEST and SEALED fires are not touched by this work. Opening their post-fire imagery would spend them.
- For a clean fuel-map check, draw a separate FUEL-HOLDOUT set of 5 WUI fires by a committed rule from fires outside every
  PROTOCOL-FIRE bucket, before any of their data is downloaded. Examples: the USGS release's fires under 50 destroyed
  buildings, or fires before 2016 with NAIP and lidar.
- Score V1 and V2 on it once.

## 6. Prototype tile: Bear Creek Greenway at Talent, OR

### 6.1 What this cloud container could reach (11 Dec 2026)

**Reached:**

- `usgs-lidar-public` S3 (3DEP EPT);
- `noaa-nos-coastal-lidar-pds` S3 (NOAA Digital Coast lidar);
- `overturemaps-us-west-2` S3;
- `dataforgood-fb-data` S3 (Meta/WRI CHM);
- PyPI.

**Blocked by the network policy (HTTP 403 at the proxy, or no connection):** landfire.gov and LFPS, mrlc.gov (NLCD, TCC),
Planetary Computer (NAIP), Element84 Earth Search (Sentinel-2), LandsatLook, tnmaccess and hydro.nationalmap.gov (3DEP
index, NHD), nassgeodata (CDL), the USFS raster gateway and its ArcGIS services, Overpass (OSM), Microsoft's building blob,
services.arcgis.com and gis.fema.gov (USA Structures).

So the prototype has no NAIP, no Sentinel-2, no CDL and no LANDFIRE. That means:

- no greenness (`green`): every herbaceous cell defaults to dry;
- no crop type;
- no side-by-side LANDFIRE comparison.

3DEP has no EPT tile over Talent. All 2,301 EPT projects were checked, and the only bounding box that contains the point is
a sparse 2016 West Coast El Niño coastal survey. The Rogue Valley lidar is Oregon's DOGAMI lidar on NOAA Digital Coast.

### 6.2 What was built

**Code and outputs.**

- `scripts/wui_proto/ept_fetch.py`: streams EPT points in a box.
- `scripts/wui_proto/overture_fetch.py`: Overture features in a box.
- `scripts/wui_proto/proto.py`: the rules of section 4.3, without `green` and `crop`.
- Outputs in `results/wui_fuel_proto/`: `proto_tile.png`, `proto_stats.json`, `wui_class_2009.tif`, `wui_fbfm40_2009.tif`.

**Tile.** 1.5 km x 1.5 km in UTM 10N (517400-518900 E, 4676030-4677530 N), centred near 42.243 N, -122.780 W, with 10 m
cells. It holds Talent's east side, Bear Creek and I-5.

**Inputs.**

- DOGAMI 2009 Medford lidar: pre-fire, 17.2 M points, 7.7 pts/m2, ground and unclassified only (no building class).
- DOGAMI/OLC 2022-23 Jackson County lidar: post-fire, 40.1 M points, 17.8 pts/m2.
- Overture 2026-11-18.0: 2,025 buildings, of which 101 are `static_caravan`; 898 road segments; Bear Creek and Wagner Creek
  as named lines; 117 land-use features.
- One Meta/WRI CHM window.

### 6.3 Results (from `proto_stats.json`)

**The greenway is mapped as fuel.**

- Within 50 m of Bear Creek, the 2009 lidar gives 14 % riparian shrub thicket (SH7) and 30 % trees over shrub understory
  (TU5).
- Only 7 % is roof and 6 % pavement.
- The rest is mostly grass and lawns, 21 % of it unmapped greenness, so dry by default.
- In LANDFIRE much of this strip is FBFM 91 (FL0, FL3). That could not be re-checked here.

**Post-fire change shows the method sees the fire.**

| Measure, within 50 m of the creek | 2009 | 2022-23 |
|---|---|---|
| Mean tree canopy cover (`cc4`) | 0.36 | 0.16 |
| Riparian shrub class | 14 % | 39 % |

Shrub density stays about the same (0.28 and 0.27). This fits the burned canopy and the resprouting blackberry that FEIS
describes [N19]. It is a reading, not a test.

**Footprint vintage matters.**

- 8.4 % of the tile is lidar-detected roof in 2009 that is missing from the 2026 Overture footprints. In 2023 that is 2 %.
- These are mainly the mobile-home parks and houses that burned and were not rebuilt.
- Without the lidar roof rule, those roofs were classed as shrub and tree.
- So every fire needs pre-fire footprints (Microsoft pre-fire copies exist on THE-COW for Almeda, Marshall and ET) plus
  lidar roofs.

**Meta/WRI CHM misses the shrub layer.**

- In cells the 2009 lidar calls shrub, the CHM's median 95th-percentile height is 1.0 m, against 4.4 m from the lidar.
- 43 % of those cells read below 0.5 m.
- In riparian tree cells it reads 7.6 m against 16.8 m.
- Its tree cover agrees moderately with the lidar's in open cells (r = 0.67).
- Its imagery over this tile is from 11 Oct 2019 and 23 Feb 2020 (leaf-off).
- It cannot stand in for lidar in the riparian-shrub rule.

**Not checked here.**

- 29 % of the tile falls in the dry grass / vacant class only because greenness is missing. Most of it is yards that
  NAIP/Sentinel-2 would likely call green in August. This is the next thing to add.
- The lidar `herb` band is weak at 7.7 pts/m2.
- Road half-widths are our own guesses.

## 7. Build plan and first tests

Kyle's order holds for every step: research → compressor terms → sandbox with the answer fixed first → real fires. The
effort figures are rough.

| Step | Work | Effort |
|---|---|---|
| 0 | Protocol note in gridzip-lab `physics/` (PROTOCOL-FIRE amendment): town mask rule, class rules, the pass rules of V1-V3, the FUEL-HOLDOUT draw rule. Written and committed before any map is scored | 0.5 day |
| 1 | Data on THE-COW per fire (Almeda, Tubbs, Marshall, ET first): lidar (state or 3DEP; check Sonoma and Boulder County coverage and vintage), pre-fire NAIP, Sentinel-2 (Landsat for Tubbs's earlier years if needed), CDL, Annual NLCD, TCC, NHD, pre-fire footprints, USA Structures. Licence line per file in a manifest | 2 days |
| 2 | Lidar metrics at 10 m on each fire's 30 m grid (from `proto.py`), with lidar roofs | 1-2 days |
| 3 | Greenness: dry-season NDVI/NDMI and relative greenness from Sentinel-2, reusing A47's Landsat method; thresholds fixed on step 5 labels, leave-one-fire-out | 2 days |
| 4 | Class and FBFM40 raster with overrides (section 4.3); NAIP-only fallback classifier of our own where there is no lidar | 2-3 days |
| 5 | Hand labels: 300 points per fire on 4 DEV fires; V1 | 3 days |
| 6 | V2 burned vs unburned vegetation inside towns on the DEV fires (leave-one-fire-out); baselines | 2 days |
| 7 | Compressor: add terms (riparian shrub share, green share, roof share, `veg_frac` within 100 m of each house) to gridzip-lab `physlib/terms.py`; run against M5's Almeda and Tubbs house and cell residuals under the residual gate | 1 day |
| 8 | `use_wui_fuel` switch in `firesim/real.py` (off = M5 bit for bit), with tests | 2-3 days |
| 9 | Sandbox WUI-S1, then fast-loop rows (below) | 1 day + runs |

### First tests, in order

**1. Sandbox WUI-S1 (cloud, minutes).** Use the COR-S1 valley scene, with the strip and fields painted by the section 4.3
rules at 10 m. The arms are SH5, SH7 and SH9 for the strip, plus a 30 m blocky version of the same map.

Expected answers, written first:

- the SH7 strip burns 4 km within 10 % of COR-S1 (a)'s 29 min;
- green turf and green pasture give far burn = 0 as in COR-S2 (b);
- the 30 m blocky map of a 40 m strip loses continuity in at least one place where the 10 m map does not.

The strip fuel model for Almeda is picked here, before Almeda is run.

**2. Fast-loop row FL-WUI on Almeda.** Setup:

- WUI map inside the Ashland-Talent-Phoenix-Medford town mask, plus FL2's `--ign-snap 500` (the ignition still sits in a
  non-burnable cell);
- 4 seeds paired with M5;
- the one-line rule, as amended 10 Dec for Almeda's area.

Compare against FL2 (snap only) and FL2+3 (snap + creek fuel), so the effect of the map is isolated.

What to look for:

- the fire stays on the greenway and I-5 corridor;
- the green fields stop the sideways runaway that FL2+3 showed (area x4.5).

**3. Tubbs (Coffey Park).** Same switch, 4 seeds. The question is whether the 10 m map changes the crossing of US-101 into
Coffey Park: freeway-verge vegetation, commercial landscaping, and the Journey's End trailer park. NIST's preliminary
reconnaissance slides note "Large embers bouncing on pavement (Journey's End Trailer Park)" and "structure to vehicle to
vehicle across street to structure" spread [N20]. NIST TN 2135 failed to load again this session.

**4. Controls: Marshall and East Troublesome.** The switch must not move their house bits by more than 0.005, or their
area by more than x1.25. Marshall is a grass-into-town fire, so it is also a test that dry in-town grass is not
over-greened.

## 8. Open questions for Kyle

1. Is Meta/WRI canopy height (CC BY 4.0, but made by Meta's AI model) allowed as an input, or as a cross-check only? It is
   cross-check only in this plan.
2. ODbL: may the fuel map be built from OSM/Overture/Microsoft layers if it is only ever used inside our reports, or should
   the core be public-domain only (section 3.3)?
3. The DOGAMI 2009 lidar names no licence on NOAA's metadata, though access constraints are "None". DOGAMI's 2022-23 data
   is CC0. Ask DOGAMI before product use.
4. Network: allowing landfire.gov, mrlc.gov, Planetary Computer or Element84 (NAIP, Sentinel-2), nassgeodata.gmu.edu and
   tnmaccess/hydro.nationalmap.gov would let the cloud build the full map. THE-COW can do it all today.

## Sources opened this session

- [N1] NAIP, data.gov catalogue: https://catalog.data.gov/dataset/national-agriculture-imagery-program-naip-imagery
- [N2] USGS 3DEP lidar on AWS: https://registry.opendata.aws/usgs-lidar/
- [N3] 2022-2023 DOGAMI/OLC Lidar, Jackson County (NOAA InPort 79359): https://www.fisheries.noaa.gov/inport/item/79359
- [N4] 2009 DOGAMI Lidar: Medford, NOAA metadata:
  https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/laz/geoid18/1171/metadata_2009_OR_DOGAMI_MedfordforHumans.html
  (also opened: NOAA InPort 49406, the 2012 OLC Rogue River DEM, whose box lies west of Talent)
- [N5] NLCD 2019 Tree Canopy Cover metadata:
  https://www.mrlc.gov/downloads/sciweb1/shared/mrlc/metadata/nlcd_tcc_conus_2019_v2021-4.tif.html, and the TCC products
  catalogue page https://catalog.data.gov/dataset/national-land-cover-database-nlcd-tree-canopy-cover-products
- [N6] Annual NLCD Collection 1: https://data.usgs.gov/datacatalog/data/USGS:66f5b26fd34e791ae5dfd2f7 and
  https://catalog.data.gov/dataset/annual-national-land-cover-database-nlcd-collection-1-land-cover
- [N7] 2024 CDL metadata: https://www.nass.usda.gov/Research_and_Science/Cropland/metadata/metadata_CDL24_FGDC-STD-001-1998.htm
- [N8] IrrMapper v1.2: https://developers.google.com/earth-engine/datasets/catalog/UMT_Climate_IrrMapper_RF_v1_2
- [N9] LANID-based water use 2018-20: https://data.usgs.gov/datacatalog/data/USGS:63b5dbd9d34e92aad3caa517
- [N10] LANDFIRE 2023 FCCS: https://data.usgs.gov/datacatalog/data/USGS:673fb3aed34e565ca5dd0bdc; LF2016 FCCS:
  https://catalog.data.gov/dataset/landfire-remap-2016-fuel-characteristic-classification-system-fccs-conus;
  https://landfire.gov/fuel/fbfm40; USGS OFR 2023-1045 https://pubs.usgs.gov/of/2023/1045/ofr20231045.pdf (only its
  front part loaded: it lists sections D.2.12.2.3.3 "Developed/Urban Burnable Classes" and D.2.7.3 "Wildland Urban
  Interface Adjusted Classes", whose text I could not read)
- [N11] Overture attribution and licensing: https://docs.overturemaps.org/attribution; https://registry.opendata.aws/overture/
- [N12] Microsoft Building Footprints, OSM wiki: https://wiki.openstreetmap.org/wiki/Microsoft_Building_Footprints
- [N13] USA Structures: https://catalog.data.gov/dataset/usa-structures
- [N14] OSM copyright: https://www.openstreetmap.org/copyright
- [N15] Copernicus Sentinel data licence (rev. 1): https://ads.atmosphere.copernicus.eu/licences/ec-sentinel
- [N16] USGS FAQ, Landsat restrictions:
  https://www.usgs.gov/faqs/are-there-any-restrictions-use-or-redistribution-landsat-data
- [N17] NHDPlus HR catalogue:
  https://catalog.data.gov/dataset/national-hydrography-dataset-plus-high-resolution-nhdplus-hr-usgs-national-map-downloadabl
- [N18] Meta/WRI canopy height on AWS: https://registry.opendata.aws/dataforgood-fb-forests/; bucket readme
  `forests/v1/readme.txt`; tile metadata `metadata/021232203.geojson` (acquisition dates)
- [N19] FEIS, Rubus armeniacus (Himalayan blackberry): https://www.fs.usda.gov/database/feis/plants/shrub/rubspp/all.html
  (first 100,000 of 120,000 characters read)
- [N20] Maranghides, NIST, Tubbs Fire WUI reconnaissance slides:
  https://www.nist.gov/document/01maranghidestubbsfirewuincstfinalpdf
- Not read: NIST TN 2135 (https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2135.pdf), whose fetch failed. The
  Colorado State Forest Service note on surface fuels in the 2022 CO-WRA could not be read because of a redirect loop.
