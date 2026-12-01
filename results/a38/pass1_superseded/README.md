# First scoring pass, superseded by an implementation bug (kept as run)

Run 2026-12-01 01:18Z (`score.log`). `scripts/blind_score.py` took an outline's time from the first field of its
list present in the file. The NIFC Operational Data Archive files have `PolygonDateTime` (the time the outline
describes), but the list only had the WFIGS spelling `poly_PolygonDateTime`. So ODA outlines (Eaton, Palisades,
Smokehouse Creek, Lahaina) were timed by `DateCurrent`, a record-edit time. SCORING.md, written before the score,
says outlines carry "the time the outline describes". Example: a Palisades ODA outline of 11.8 km² was stamped at
the same 20.03 h as WFIGS's 96.1 km², and it became the G3 outline.

The fix uses only `PolygonDateTime` / `poly_PolygonDateTime` (FEDS: A19 pass time). An outline with neither is not
scored, as SCORING.md says. The corrected score is in `results/a38/` (TABLE.md, score.json, gates.png, score/).
This pass is kept unchanged. Its gate result was: G3 fail (median Jaccard 0.208); house gates not scored
(would-fail G1, G2, G4; would-pass G5).
