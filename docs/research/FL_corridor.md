# Corridor lead: research notes (10 Dec 2026, fast loop step 1)

Question: why did Almeda burn along the Bear Creek / I-5 valley floor, when the model either dies at a town ignition
or runs into the hills? Sources opened this session are listed below; a source that failed to load says so.

## Almeda 2020 (Ashland to Phoenix, Oregon)
- OPB, 7 Sep 2025 (https://www.opb.org/article/2025/09/07/almeda-fire-bear-creek-plants/): the fire "started just outside
  of Ashland and spread quickly through the greenway, fueled by the endless amounts of invasive blackberry bushes", which
  "burn really hot and create high-intensity fires". On a restored section of Wagner Creek, "we saw the fire drop to the
  ground, away from the canopy, and burn much less intensely" (Freshwater Trust).
- OPB, 13 Jan 2021 (https://opb.org/article/2021/01/13/oregon-almeda-fire-destruction-lessons): more than 2,600 homes and
  businesses destroyed, "including whole subdivisions and trailer parks in Talent and Phoenix"; "propelled by
  40-mile-per-hour winds" (Ashland Fire).
- Oregon Legislature HWREC 2021 exhibit 231693 (constituent and legislator emails, not an investigation; claims
  unverified): the fire "appears to have jumped Interstate 5 at several locations"; its path "almost completely followed
  the entire length of the Greenway from Ashland to Phoenix", then "jumped from the Greenway to Coleman Creek"; start
  "around 11 am near a dog park in Ashland", "15-inch tall dry grassland".

Reading: the greenway is a continuous strip of high-intensity shrub (Himalayan blackberry), about 30-100 m wide, along the
whole fire path, under a strong down-valley wind. LANDFIRE codes much of it as developed or non-burnable. FL0 found the
same thing from the other side: burned houses sit 247 m (median) from Bear Creek, and I-5 distance alone ranks them at
AUC 0.865. FL3 (FBFM 91 within 30 m of named streams as shrub) did not help on its own, because 3 of 4 seeds never leave
the in-town start cell. FL2+FL3 tests both together.

## Structure-to-structure spread (method idea, ideas only)
- Purnomo et al. 2024, IJWF 33, WF24102 (https://publish.csiro.au/wf/Fulltext/WF24102): an urban module inside an
  ELMFIRE-style level set. It has direct flame contact (Hamada-type flame reach growing with wind and building size),
  radiation q = 0.35 HRR / (4 pi R^2) out to 100 m, lognormal embers, and ignition when the heat dose passes a flux-time
  product (10,500 kJ/m2 baseline). Wildland intensity converts to urban HRR at the interface. No spread at 30 m spacing;
  halving the combustible share cuts spread by up to 50 %. Read only partly: the equation text came out garbled.

## Not read
- NIST TN 2135 (Tubbs/Coffey Park, US-101 crossing): the fetch failed. Try again from THE-COW, or use another copy.

## What this sets for the sandbox (step 3)
Use a valley town with a continuous 50 m brush strip (SH7-like) along a creek, next to a highway verge, under a 15-18 m/s
down-valley wind, with an ignition in town 150 m from the strip. Expected answer, written first: the fire must reach the
strip and run along it at shrub head-fire pace, while the town blocks away from it stay mostly unburned. A model with the
strip coded as town (M5) should fail by dying or by spreading off-axis.
