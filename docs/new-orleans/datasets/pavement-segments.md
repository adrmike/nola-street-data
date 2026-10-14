# Pavement segments

As of 2026-10-13. These are the City's street segments: 25,129 block-level lines with pavement width and right-of-way width. Only the widths and functional class are populated. Every lane, speed and condition field is empty.

| Property | Value |
|---|---|
| Publisher | City of New Orleans GIS (DPW) |
| Endpoint | [OpenGov_Pavement/MapServer/2](https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Pavement/MapServer/2) |
| License | Not stated. Not listed on data.nola.gov or data.gov. The City's ArcGIS Online pavement items carry only a disclaimer |
| Horizontal CRS | NAD83 Louisiana South, US ft |
| Records | 25,129 |
| Source last modified | `last_edited_date` from 2026-07-06 to 2026-10-13 on every record |
| Verdict | Width and right-of-way width are useful starting values on 76% of blocks. Not measured against anything yet |

## Fields

| Field | Populated (%) | Holds |
|---|---|---|
| `Width` | 75.9 | 8–76 ft; `Width_unit` is "ft" on every record. Undefined whether it's curb to curb |
| `RightOfWayWidth` | 75.9 | 12–160 ft |
| `FunctionalClassification` | 31.0 real values | The literal string `'None'` on 68.2%, blank on 186, `X` on 8. Otherwise Minor Arterial, Major Collector, Principal Arterial, Interstate, Minor Collector |
| `NumberofLanes` | 0 | |
| `SpeedZone` | 0 | |
| `Jurisdiction` | 0 | |
| `CurrentInspectionOCI`, `EstimatedOCI` | 0 | |
| `TRUCKRT`, `RTAROUTE` | not measured | truck route, transit route |

## Measured quality

| Check | Area | n | Result | Results |
|---|---|---|---|---|
| Field population | whole layer | 25,129 | as above | [layer_stats.txt](../../../results/layer_stats.txt) |
| `Width` vs curb-to-curb from Edge of Pavement or lidar | | | not measured yet | |

## Defects

| Defect | Basis | Records affected | Raised with data holder |
|---|---|---|---|
| Lanes, speed, jurisdiction and condition fields are published empty | [layer_stats.txt](../../../results/layer_stats.txt) | 25,129 | not yet |
| `FunctionalClassification` uses the string `'None'` instead of null | same | 17,148 | not yet |

## Gaps

| Missing | Probably lives in | How to get it |
|---|---|---|
| Lanes, lane width, parking, medians, speed limits | [LA DOTD road inventory](dotd-roads.md), for routes it covers | public; not yet joined |
| Pavement condition (OCI) | City pavement management system; JIRR pavement assessment | records request |

## Reproduce

```bash
python3 scripts/layer_stats.py > results/layer_stats.txt
```
