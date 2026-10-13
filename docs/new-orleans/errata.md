# Errata

As of 2026-10-13. **Status: draft, not yet reported upstream.** The project rule is that defects go to City GIS first, so this page shouldn't be published until each row's status says it was reported.

## Defects in City data

| ID | Dataset | Defect | Evidence | Records | Reported |
|---|---|---|---|---|---|
| E1 | [Catch basins](datasets/catch-basins.md) | `Elevation` is aliased InvertElevation but holds street-surface elevation at the grate | 2,799 basins in 120 random tiles: median 0.24 ft below lidar ground; 1 of 2,828 is invert-like | 71,053 | no |
| E2 | Catch basins | `Elevation_unit` is null; no datum or epoch stated | [layer_stats.txt](../../results/layer_stats.txt) | 81,602 | no |
| E3 | Catch basins | Inlets on elevated roadways aren't flagged, so their deck elevations (12–67 ft) look like bad data | 1,009 records with `Elevation` > 10 ft sit within 1 ft of 2021 bridge-deck lidar, including 741 of the 803 over 20 ft | ≥1,009 | no |
| E4 | Catch basins | Invert-like values, 2.5–7 ft below the street, on Camp, Poydras and Magazine in the CBD | [poydras](../../results/poydras): 17 of 60 basins; rims in the same patch read normally | 17 found; extent unknown | no |
| E5 | Catch basins | The two public copies disagree: 1,049 Drainage/0 records are missing from Iris/0, and 319 Iris records have a `Z` while the Drainage copy has no `Elevation` | [iris_vs_drainage.txt](../../results/iris_vs_drainage.txt) | 1,368 | no |
| E6 | Catch basins | No provenance: `created_user` and `Installed` are null on all but 43 records, and every `last_edited_date` falls between 2026-09-04 23:09 and 09-05 07:08 UTC | [layer_stats.txt](../../results/layer_stats.txt) | 81,559 | no |
| E7 | [Manholes](datasets/manholes.md) | `RimEl_Ft = -100` placeholder | [layer_stats.txt](../../results/layer_stats.txt) | 93 | no |
| E8 | Manholes | Positions a median 13 ft from surveyed positions, with no systematic shift | 189 Batture-surveyed structures, Lakeview ([survey_lakeview](../../results/survey_lakeview)) | one area measured | no |
| E9 | Manholes, catch basins | Vertical offsets against the lidar vary by area, and both layers move together (r = 0.76 across 118 tiles). Read Blvd: both read 1.2 ft below lidar | [rim_map](../../results/rim_map), [nola_east](../../results/nola_east) | citywide | no; this is the datum question |
| E10 | [Drain lines](datasets/drain-lines.md) | No units on `HEIGHT` / `WIDTH`; no inverts; no provenance dates | [layer_stats.txt](../../results/layer_stats.txt) | 72,959 | no |
| E11 | [Edge of Pavement](datasets/edge-of-pavement.md) | Under I-10 on Claiborne the curb lines don't match street-level inlets: 50 of 54 off-curb inlets are under or beside the deck. The layer is named "Edge of payment" | [claiborne](../../results/claiborne) check E | one corridor measured | no |
| E12 | [Pavement segments](datasets/pavement-segments.md) | Lanes, speed, jurisdiction and condition fields are published empty; `FunctionalClassification` uses the string `'None'` | [layer_stats.txt](../../results/layer_stats.txt) | 25,129 | no |

## Open questions, not defects

| Question | What's known |
|---|---|
| Why does the catch basin layer hold 81,602 records when [S&WB reports about 76,000 basins](https://hoodline.com/2026/08/fed-up-new-orleanians-grab-shovels-as-s-wb-leaves-drains-choked-mid-city-on-flood-watch/)? | Near-duplicates are rare: 3 pairs under 3 ft apart among 610 inlets in 5 patches. Not explained |
| What vertical datum, epoch and source do the City rims use? | Lakeview rims match an independent survey (−0.03 ft). Elsewhere, unknown |
| What causes the Read Blvd +1.2 ft? | Both layers agree with each other there, so it's not one layer's source. Hypothesis: a shared local vertical control with a different height. Untested |

## Superseded claims from the Oct 11 draft

| Earlier claim | Now |
|---|---|
| The +20 ft tail values "are not elevations in any datum"; hypothesis: depth in the wrong field | They're deck elevations of inlets on elevated roadways: 741 of 803 within 1 ft of bridge-deck lidar ([deck_check](../../results/deck_check)) |
| Tool rule: "keep tail values as possible depth" | Flag `on_deck` instead. Use `possible_depth` only for invert-like values such as E4 |
| Lidar gives only "approximate gutter profiles … not design-grade" | It resolves existing drainage: 84% of inlets sit at gutter low points vs 46% of control stations, with 0.04 ft station noise. Still not a design surface |
| EPQS: rims −0.23 ft, basins +0.29 ft, tail −28.43 ft (unseeded) | Seeded rerun: rims −0.24, basins +0.22, tail −28.61 ([epqs](../../results/epqs)). Point-cloud results above replace these |
| "The point query does not report which 3DEP project it sampled" | It reports the acquisition date with `includeDate=true`. 12 of 80 sampled points came from a 2017 raster |
| Rims within 0.5 ft "confirm the City data is in NAVD88" | The lidar is NAVD88 (GEOID18) per NOAA metadata. The City's datum is still unstated, and offsets vary by area (E9) |
| Off-curb Claiborne inlets are probably neutral-ground drop inlets | 30 of the 54 are curb inlets; 50 of 54 sit under or beside the I-10 deck (E11) |
| OBJECTIDs 47466 and 1279 look like one basin | Not re-checked |
