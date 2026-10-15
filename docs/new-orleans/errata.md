# Errata

As of 2026-10-13.

**These are our findings, not official ones.** We compared public datasets with each other, with the 2021 USGS lidar and with one published field survey. No data publisher has reviewed or confirmed any of it. Each row splits what we measured from what we take it to mean. The "What we take it to mean" column is our interpretation and could be wrong.

We'd like to raise these with the data holders where we can find a contact. The last column tracks that.

To check any row by eye, the [GIS layers](../../results/gis) put each item on a map. Their README has QGIS setup steps.

## Possible defects in City data

| ID | Dataset | What we measured | What we take it to mean | Records | Raised with data holder |
|---|---|---|---|---|---|
| E1 | [Catch basins](datasets/catch-basins.md) | The field is aliased "InvertElevation". In 120 random tiles, 72% of 2,799 basin values sit within 0.5 ft of 2021 lidar ground and 93% within 1 ft (median 0.24 ft below). Only 1 sits 2.5–7 ft below, where an invert would be ([rim_map](../../results/rim_map)) | For nearly all records the field holds the street surface at the grate, not an invert, so the alias is wrong | 71,053 | not yet |
| E2 | Catch basins | `Elevation_unit` is null on every record, and the layer states no vertical datum or epoch ([layer_stats.txt](../../results/layer_stats.txt)) | Units and datum have to be inferred. The values behave like NAVD88 feet | 81,602 | not yet |
| E3 | Catch basins | 1,009 records with `Elevation` above 10 ft (10.1–67.4 ft) sit within 1 ft of 2021 bridge-deck lidar, including 741 of the 803 above 20 ft. The layer has no field marking inlets on structures ([deck_check](../../results/deck_check)) | These are inlets on elevated roadways, and the values are valid deck elevations, just unflagged. By street attribute they're mostly along Claiborne (under or on I-10), Broad, Earhart and Poydras | ≥1,009 | not yet |
| E4 | Catch basins | In one CBD patch, 17 of 60 basin values sit 2.5–7 ft below the lidar street surface: Camp St 7 of 10, Poydras St 6 of 10, Magazine St 3 of 8, St Charles Ave 1 of 22. Manhole rims in the same patch read normally (−0.24 ft). All 17 carry Cyclomedia IDs and the same value in the Iris layer ([poydras](../../results/poydras)) | Cause unknown. One hypothesis is inverts or depths loaded into the elevation field. How far this extends beyond the patch is unmeasured | 17 found | not yet |
| E5 | Catch basins | 1,049 records in OpenGov_Drainage/0 have no GISID match in OpenGovAssets_Iris/0. 319 Iris records have a `Z` where the matching Drainage record has no `Elevation` ([iris_vs_drainage.txt](../../results/iris_vs_drainage.txt)) | The two public copies are out of sync. Neither says which is current | 1,368 | not yet |
| E6 | Catch basins | `created_user` and `Installed` are null on all but 43 records. Every `last_edited_date` falls between 2026-09-04 23:09 and 2026-09-05 07:08 UTC ([layer_stats.txt](../../results/layer_stats.txt)) | The dates reflect a bulk reload, not installation or survey dates, so record provenance can't be recovered from the layer | 81,559 | not yet |
| E7 | [Manholes](datasets/manholes.md) | 93 records have `RimEl_Ft` of exactly −100 ft. Every other value is above −25 ft ([layer_stats.txt](../../results/layer_stats.txt)) | −100 is a placeholder for a missing rim | 93 | not yet |
| E8 | Manholes | 189 structures surveyed by Batture LLC for the Lakeview H&H study sit a median 13.1 ft from the nearest City manhole. 11 are within 3 ft, 66 within 10 ft ([survey_lakeview](../../results/survey_lakeview)) | City manhole positions are approximate. This assumes the nearest City manhole is the same structure, and that we read the survey table's coordinate columns correctly | one area | not yet |
| E9 | [Drain lines](datasets/drain-lines.md) | `HEIGHT` and `WIDTH` carry no units. Created and edit dates are null on every record ([layer_stats.txt](../../results/layer_stats.txt)) | `HEIGHT` values (10, 15, 18, 12, 21, 24 …) look like pipe diameters in inches | 72,959 | not yet |
| E10 | [Edge of Pavement](datasets/edge-of-pavement.md) | On S Claiborne, 54 of 222 inlets sit more than 10 ft from the mapped curb line. 50 of those 54 have bridge-deck lidar within 10 ft. Other patches have 0–6 such inlets. The layer is named "Edge of payment" ([claiborne](../../results/claiborne)) | Under the I-10 deck, the curb polygon probably traces what aerial imagery saw, not the street-level curbs. Inlet positions could also be off; this check can't tell which layer is wrong | one corridor | not yet |
| E11 | [Pavement segments](datasets/pavement-segments.md) | `NumberofLanes`, `SpeedZone`, `Jurisdiction` and both OCI fields are empty on every record. `FunctionalClassification` holds the string `'None'` on 17,148 ([layer_stats.txt](../../results/layer_stats.txt)) | These fields are in the schema but carry no data | 25,129 | not yet |
| E12 | Drain lines | 2,644 lines have no `HEIGHT`, nearly all of them non-circular: 1,558 of 2,739 `PROFILE` B lines, 741 of 789 O, and all 150 W. No coded domain defines the `PROFILE` codes ([layer_stats.txt](../../results/layer_stats.txt)) | Most box culverts have no recorded height, so their capacity can't be computed. B, O and E look like box, open channel and elliptical, judged by which dimensions they carry. W, D and U are unknown | 2,644 | not yet |
| E13 | Drain lines | In a 3,000 ft box in Mid-City and in 40 random tiles, 1,355 of 1,356 lines are straight two-vertex segments. 76–78% of line ends sit within 1 ft of a manhole or inlet. `LENGTH` matches the drawn length within 1% on 82–90% of lines ([drain_lines](../../results/drain_lines)) | The lines are schematic node-to-node links, not pipe alignments, and `LENGTH` is computed from the drawing. Nothing in the layer says so | 72,959 | not yet |

## Open questions

| Question | What's known |
|---|---|
| Why do City elevations shift by area against the lidar? | Rim and basin offsets move together across 118 random tiles (r = 0.76), from −0.78 to +0.12 ft for rims (10th–90th percentile). At Read Blvd both layers read 1.2 ft below the lidar. The cause could be the City's vertical reference, the lidar, or both. Lakeview rims match an independent survey to −0.03 ft ([rim_map](../../results/rim_map), [survey_lakeview](../../results/survey_lakeview)) |
| What vertical datum, epoch and source do the City elevations use? | Not stated in any layer |
| Does the catch basin layer hold one record per physical basin? | 81,602 records. A [news report](https://hoodline.com/2026/08/fed-up-new-orleanians-grab-shovels-as-s-wb-leaves-drains-choked-mid-city-on-flood-watch/) says S&WB oversees "more than 76,000", which doesn't conflict. Near-duplicates are rare: 3 pairs under 3 ft apart among 610 inlets in 5 patches |
