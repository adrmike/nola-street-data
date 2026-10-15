# Manholes

As of 2026-10-13. These are the storm drain manholes: 48,317 points with rim elevations. They work as network nodes and approximate rim heights. Positions and rims are approximate, and they don't record depth.

| Property | Value |
|---|---|
| Publisher | City of New Orleans GIS (S&WB / DPW drainage) |
| Endpoints | [OpenGov_Drainage/MapServer/1](https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Drainage/MapServer/1)<br>[OpenGovAssets_Iris/MapServer/1](https://maps.nola.gov/server/rest/services/OpenGov/OpenGovAssets_Iris/MapServer/1): same count, same `RimEl_Ft` sum and same OBJECTID range, so the same table |
| License | Not stated. Not listed on data.nola.gov or data.gov. The City's ArcGIS Online item "SWB_Manholes" carries only a disclaimer |
| Horizontal CRS | NAD83 Louisiana South, US ft |
| Vertical datum, units | Not stated. The field name says feet |
| Records | 48,317 |
| Source last modified | `last_edited_date` is null on 48,315 records; the other 2 fall in Sep–Dec 2025 |
| Verdict | Good surface control after a per-area correction. Positions are about 13 ft off in one surveyed area. No inverts |

## Fields

| Field | Populated (%) | Holds |
|---|---|---|
| `RimEl_Ft` | 99.98 (48,307 non-zero) | Rim elevation (ft). 93 records hold `-100`, a placeholder |
| `BASIN`, `DPWZONE`, `SYSTEM` | not measured | Drainage basin, DPW zone, system |
| `Northing`, `Easting` | not measured | Coordinates as attributes |
| `created_user`, `created_date` | 0 | |

## Measured quality

Offsets are lidar ground minus `RimEl_Ft`, in feet. Negative means the record sits above the lidar surface.

| Check | Area | n | Median (ft) | Robust SD (ft) | Results |
|---|---|---|---|---|---|
| 2021 point cloud at the rim | 120 random 250 m tiles | 1,937 | −0.31 | 0.37 | [rim_map](../../../results/rim_map) |
| same | Mid-City | 57 | −0.52 | 0.23 | [mid_city](../../../results/mid_city) |
| same | S Claiborne | 42 | −0.37 | 0.22 | [claiborne](../../../results/claiborne) |
| same | Esplanade | 60 | −0.40 | 0.18 | [esplanade](../../../results/esplanade) |
| same | Read Blvd, NOLA East | 4 | +1.20 | 0.30 | [nola_east](../../../results/nola_east) |
| same | Poydras / Camp, CBD | 70 | −0.24 | 0.22 | [poydras](../../../results/poydras) |
| USGS EPQS point query | 40 random records | 40 | −0.24 | SD 0.47 | [epqs/sample.txt](../../../results/epqs/sample.txt) |
| Field survey top of casting minus `RimEl_Ft` | Lakeview, Batture LLC survey | 66 | −0.03 | 0.33 | [survey_lakeview](../../../results/survey_lakeview) |
| Lidar minus survey top of casting | same | 186 | −0.18 | 0.18 | same |
| Survey position to nearest City manhole | same | 189 | median 13.1 ft; 66 within 10 ft | | same |
| Field check of positions, by eye | One residential block (location withheld) | one block | Manhole positions match the GIS closely | | Michael McCoy, October 2026; visual, not measured |

### By area

These are per-tile medians across 118 random tiles holding at least 3 rims and 3 basins ([rim_map/summary.txt](../../../results/rim_map/summary.txt)).

| Statistic | Rim (ft) | Basin (ft) | Rim minus basin (ft) |
|---|---|---|---|
| Median of tile medians | −0.30 | +0.22 | −0.54 |
| 10th–90th percentile | −0.78 to +0.12 | −0.18 to +0.56 | −0.86 to −0.25 |
| Tiles east of lon −90.03 (42) | −0.12 | +0.33 | −0.47 |
| Tiles west of lon −90.03 (76) | −0.35 | +0.21 | −0.57 |

Per-tile rim and basin medians correlate at r = 0.76.

What this shows:

- **Evidence: in Lakeview, the City rims agree with an independent survey.** The median difference is −0.03 ft. The surveyed castings themselves sit 0.18 ft above the lidar surface. So most of the "rims read high against lidar" gap there is geometry, not bad records.
- **Evidence: the rim and basin layers shift together from area to area,** while the gap between them stays near 0.5 ft.
- **Inference: the area-to-area variation is in something both layers share,** either the lidar surface or a common vertical control. Subsidence fits poorly. Basins carry 2023 capture dates, after the 2021 lidar. If rims were set before 2021 (their dates are unknown), subsidence would push the two offsets in opposite directions.
- **Evidence: Read Blvd's +1.2 ft is a local extreme.** NOLA East neighborhood medians for rims run from −0.94 (Pines Village) to +0.34 (Read Blvd West), with Little Woods at +0.06 over 9 tiles.
- **Evidence: positions are approximate in Lakeview.** Surveyed manholes sit a median 13 ft from the nearest City manhole; only 66 of 189 are within 10 ft. That fits the Lakeview study's description of the 2014 drainage layer as "rubber-sheeted" with approximate locations. It assumes the nearest City manhole is the same structure.

## Defects

| Defect | Basis | Records affected | Raised with data holder |
|---|---|---|---|
| `RimEl_Ft = -100` on 93 records, probably a placeholder | [layer_stats.txt](../../../results/layer_stats.txt) | 93 | not yet |
| No datum, epoch or units stated | layer metadata | 48,317 | not yet |
| Positions a median 13 ft from surveyed positions (Lakeview) | [survey_lakeview](../../../results/survey_lakeview) | one area; extent unknown | not yet |
| No provenance: created and edit fields are empty | [layer_stats.txt](../../../results/layer_stats.txt) | 48,317 | not yet |

## Gaps

| Missing | Probably lives in | How to get it |
|---|---|---|
| Inverts, depths | 2014 "adjusted drainage system" GIS; Batture LLC H&H surveys; City PCSWMM models | [records requests](../gaps.md) |
| Cyclomedia-derived manhole layer | listed as a City shapefile in the Lakeview study's data log | [records request](../gaps.md) |

## Reproduce

```bash
python3 scripts/layer_stats.py > results/layer_stats.txt
python3 scripts/rim_map.py --tiles 120 --seed 1 --out results/rim_map
curl -o /tmp/lakeview.pdf https://nola.gov/nola/media/Resilience/CNO_HHLV_Report_FINAL_20250401.pdf
python3 scripts/survey_rim_check.py --pdf /tmp/lakeview.pdf --out results/survey_lakeview
```
