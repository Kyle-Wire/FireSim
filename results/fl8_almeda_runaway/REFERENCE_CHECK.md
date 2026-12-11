# Almeda reference check (11 Dec 2026)

Script `scripts/fl8_reference.py`, numbers `reference_check.json`, map `reference_check.png`. Nothing was changed.

**Result: no fault found in the reference. The likely fault is the start point the runs use.** The fire is reported to have
started behind Almeda Drive in north Ashland. The final outline's south-east tip is about 80-130 m from there. The WFIGS
incident point that every Almeda run starts from is about 1.6 km further south-east, in town.

| Distance to the outline's edge | WFIGS final, 11.1 km2 | NASA FEDS, 4.15 h (15.5 km2) and 17.25 h (23.1 km2) |
|---|---|---|
| WFIGS point (run start) | 1,682 m outside | 1,466 m outside |
| Almeda Drive, OpenStreetMap street point | 126 m outside | 31 m outside |
| Wikipedia's fire location | 81 m outside | 16 m outside |
| Ashland Dog Park, OpenStreetMap | 213 m outside | 137 m inside |

- Which outline does what: the WFIGS final gives the house rows and FL0/FL8's "inside". The scorer's area ratio
  is the geometric mean over both NASA FEDS outlines, 4.15 h and 17.25 h (corrected 11 Dec: first written as 17.25 h only). FEDS is drawn from 375 m satellite pixels and is twice the final's area.
- Limits: no surveyed origin was found. Wikipedia gives no agency for the location; a search summary of Ashland police and
  news reports agrees (a field by Almeda Drive, near the BMX park), but those two pages could not be opened. Jackson
  County's after-action review, read later the same day, logs the first report at 11:04 AM on Almeda Dr (Appendix B, p. B-1):
  a report location, not a surveyed origin. The gap (1.6 km) is far larger than the spread between the reported places (about 200 m).
- FL2's snap does not repair this: it moves the start at most 500 m, to the nearest burnable patch.
- So FL0-FL3 and FL8 on Almeda all start from the WFIGS point. Their Almeda numbers test the model and a misplaced start
  together. Changing the start is a change to the blind fire's input and is not made here.

Sources: [Wikipedia, Almeda Drive Fire](https://en.wikipedia.org/wiki/Almeda_Drive_Fire); OpenStreetMap Nominatim,
(c) OpenStreetMap contributors; [Jackson County after-action review, 1 Jun 2021](https://cms2.revize.com/revize/jacksoncountyor/Document%20Center/Departments/Emergency%20Management/Final%20Jackson%20County%20AAR%2006012021.pdf).
