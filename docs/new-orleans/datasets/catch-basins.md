# Catch basins

As of 2026-10-13. These are the City's inlet records: 81,602 points with location and type, and a surface elevation on 87% of them. They're good for inlet locations and relative grade, not for depth.

| Property | Value |
|---|---|
| Publisher | City of New Orleans GIS (DPW and S&WB assets) |
| Endpoints | [OpenGov_Drainage/MapServer/0](https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Drainage/MapServer/0), 81,602 records<br>[OpenGovAssets_Iris/MapServer/0](https://maps.nola.gov/server/rest/services/OpenGov/OpenGovAssets_Iris/MapServer/0), 80,553 of the same records plus Cyclomedia fields |
| License | CC0, but only on the [data.nola.gov copy](https://data.nola.gov/d/se4p-ierc) ([data.gov record](https://catalog.data.gov/dataset/catch-basins-a7164)). The ArcGIS services state no license; the Iris service's ArcGIS Online item carries only the City's "general informational purposes" disclaimer |
| Horizontal CRS | NAD83 Louisiana South, US ft (WKID 102682 / EPSG:3452) |
| Vertical datum, units | Not stated, and `Elevation_unit` is null on every record. Values track NAVD88 lidar in feet (inference) |
| Records | 81,602 |
| Source last modified | `last_edited_date` falls between 2026-09-04 23:09 and 2026-09-05 07:08 UTC on every record, which looks like a bulk load |
| Verdict | Locations: good. `Elevation`: street surface at the grate, not invert, within about 0.3 ft of the 2021 lidar. Probably captured in the 2023 Cyclomedia drive (inference). About 1,000 inlets on elevated roadways carry deck elevations |

## Fields

| Field | Alias | Populated (%) | Holds |
|---|---|---|---|
| `Elevation` | InvertElevation | 87.1 (10,466 are 0, 83 null) | Surface elevation at the grate (ft). Equals Iris `Z` rounded to 0.1 ft |
| `Elevation_unit` | InvertElevation_unit | 0 | nothing |
| `CatchBasinType` | Catch Basin Type | 98.4 | 10 values; DOTD inlet types are 7.3% of records |
| `Installed` | Installed | 0.1 | |
| `created_user` | created_user | 0.1 | |
| Iris `Z` | Z | 88.6 | Same value as `Elevation` within ±0.05 ft |
| Iris `CMID`, `CMssurl` | | 88.6 | Cyclomedia record ID and a Street Smart viewer link |
| Iris `CMrecordedat` | | 88.6 real dates | Jan–Apr 2023 on every record with a `CMID`; `18991230` on the rest |

## Measured quality

Offsets are lidar ground minus `Elevation`, in feet. Positive means the value sits below the surface, which is expected for a grate in a gutter.

| Check | Area | n | Median (ft) | Robust SD (ft) | Results |
|---|---|---|---|---|---|
| 2021 point cloud at the grate | 120 random 250 m tiles, citywide | 2,799 | +0.24 | 0.37 | [rim_map](../../../results/rim_map) |
| same | Mid-City patch | 79 | +0.09 | 0.22 | [mid_city](../../../results/mid_city) |
| same | S Claiborne, Tulane-Gravier | 35 | +0.24 | 0.29 | [claiborne](../../../results/claiborne) |
| same | Esplanade | 76 | +0.08 | 0.22 | [esplanade](../../../results/esplanade) |
| same | Read Blvd, NOLA East | 20 | +1.21 | 0.34 | [nola_east](../../../results/nola_east) |
| same | Poydras / Camp, CBD | 57 | +0.94 | 1.00 | [poydras](../../../results/poydras) |
| USGS EPQS point query, 1 m DEM | 40 random records | 40 | +0.22 | SD 0.87 | [epqs/sample.txt](../../../results/epqs/sample.txt) |
| `Elevation` = Iris `Z` within 0.1 ft | all matched records | 71,020 | 71,019 match | | [iris_vs_drainage.txt](../../../results/iris_vs_drainage.txt) |
| Inlets at a gutter low point (check D) | 5 patches | 158 | 133 (84%) vs 46% of control stations | | [patches_pooled.txt](../../../results/patches_pooled.txt) |
| `Elevation` > 20 ft within 1 ft of bridge-deck lidar | citywide | 803 | 741 (92%); recorded minus deck median −0.09 ft | | [deck_check](../../../results/deck_check) |
| `Elevation` 10–20 ft within 1 ft of bridge deck | citywide | 448 | 268 | | same |
| Invert-like offset, +2.5 to +7 ft | 120 random tiles | 2,828 | 1 | | [rim_map/summary.txt](../../../results/rim_map/summary.txt) |
| Field check of positions, by eye | One residential block (location withheld) | one block | Inlet positions match the GIS closely | | Michael McCoy, October 2026; visual, not measured |

What this shows:

- **Evidence: the field holds surface elevation, not invert.** Real inverts would sit 3–6 ft below the surface. Only 1 of 2,828 basins in the random tiles did.
- **Evidence: elevations and Cyclomedia records go together.** Every record with an elevation also carries a Cyclomedia `CMID` and a 2023 `CMrecordedat`, and no record without a `CMID` has an elevation.
- **Inference: the elevations were captured in Cyclomedia's 2023 drive,** probably sampled from its mobile lidar rather than surveyed. That would explain why they track the 2021 lidar so closely, and why they aren't independent of it. The CBD pocket below is a counterexample: those records also carry Cyclomedia IDs, yet sit 2.5–7 ft below the street.
- **Evidence: most elevations above 20 ft are elevated roadways.** 741 of the 803 values above 20 ft match bridge-deck lidar within 1 ft. They're deck elevations of inlets on I-10, US 90 and their ramps, not errors and not depths. 1,009 inlets in all sit within 1 ft of 2021 bridge-deck points.
- **Evidence: there's a local pocket of invert-like values in the CBD.** In the Poydras patch, 17 of 60 basins sit 2.5–7 ft below the surface. They concentrate on Camp St (7 of 10), Poydras St (6 of 10) and Magazine St (3 of 8). Manhole rims in the same patch read normally (−0.24 ft).
- **Hypothesis: that pocket came from a project's as-built inverts.** Unconfirmed.

## Defects

| Defect | Basis | Records affected | Raised with data holder |
|---|---|---|---|
| `Elevation` is aliased InvertElevation but holds surface elevation | lidar comparisons above | 71,053 | not yet |
| No units: `Elevation_unit` is null | [layer_stats.txt](../../../results/layer_stats.txt) | 81,602 | not yet |
| Elevated-roadway inlets are unflagged, so deck elevations look like bad data | [deck_check](../../../results/deck_check) | at least 1,009 | not yet |
| Invert-like values on Camp, Poydras and Magazine in the CBD | [poydras](../../../results/poydras) | 17 in one patch; extent unknown | not yet |
| 1,049 Drainage/0 records are missing from the Iris layer | [iris_vs_drainage.txt](../../../results/iris_vs_drainage.txt) | 1,049 | not yet |
| No provenance: `created_user` and `Installed` are empty, and every edit date falls in one 8-hour window | [layer_stats.txt](../../../results/layer_stats.txt) | 81,559 | not yet |

These are our findings, not the publisher's. What we measured and what we infer are separated on the [errata page](../errata.md).

## Gaps

| Missing | Probably lives in | How to get it |
|---|---|---|
| Basin depth and invert | S&WB records; JIRR as-builts; H&H study surveys | [records requests](../gaps.md) |
| Cyclomedia's full extraction and its accuracy spec | the City's Cyclomedia contract | [records request](../gaps.md) |

## Reproduce

```bash
python3 scripts/layer_stats.py > results/layer_stats.txt
python3 scripts/compare_iris.py > results/iris_vs_drainage.txt
python3 scripts/check_drainage.py 40 --seed 1 > results/epqs/sample.txt
python3 scripts/deck_check.py --out results/deck_check
python3 scripts/rim_map.py --tiles 120 --seed 1 --out results/rim_map
```

Patch commands are on the [methods page](../methods.md).
