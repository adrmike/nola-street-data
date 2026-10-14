# Drain lines

As of 2026-10-13. These are storm drain pipe segments: 72,959 lines with from/to nodes, size and basin. They give network topology and pipe size, but no depth.

| Property | Value |
|---|---|
| Publisher | City of New Orleans GIS (S&WB / DPW drainage) |
| Endpoints | [OpenGov_Drainage/MapServer/2](https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Drainage/MapServer/2), 72,959 records<br>[OpenGovAssets_Iris/MapServer/4](https://maps.nola.gov/server/rest/services/OpenGov/OpenGovAssets_Iris/MapServer/4), 72,960 records, with the `HEIGHT` sum 10 higher, so one extra segment |
| License | Not stated. Not listed on data.nola.gov or data.gov |
| Horizontal CRS | NAD83 Louisiana South, US ft |
| Vertical datum, units | No elevation fields |
| Records | 72,959 |
| Source last modified | Created and edit dates are null on every record |
| Verdict | Network and pipe size only. Not usable for profiles or capacity without inverts |

## Fields

| Field | Populated (%) | Holds |
|---|---|---|
| `HEIGHT` | 96.4 | Pipe size. The most common values are 10, 15, 18, 12, 21, 24, 30, 36, 27 and 42, which are standard pipe diameters in inches (inference: units aren't stated) |
| `WIDTH` | 4.6 | Second dimension for box and arch sections, presumably |
| `FROM_NODE`, `TO_NODE`, `UPSTREAM` | not measured | Topology |
| `TYPE`, `PROFILE`, `BASIN`, `DPWZONE` | not measured | |
| invert or elevation fields | none exist | |

## Measured quality

| Check | Area | n | Result | Results |
|---|---|---|---|---|
| Field population | whole layer | 72,959 | `HEIGHT` 96.4%, `WIDTH` 4.6% | [layer_stats.txt](../../../results/layer_stats.txt) |
| Topology, sizes against survey | | | not measured yet | |

The Lakeview study reports that its survey found many pipes recorded with the wrong shape or size: 59 rectangular-to-circular corrections and 58 size changes. Surveyed manhole inverts averaged 0.74 ft lower than the previous model. Those are figures from that report, not measured here ([H&H studies](hh-studies.md)).

## Defects

| Defect | Basis | Records affected | Raised with data holder |
|---|---|---|---|
| No units on `HEIGHT` / `WIDTH` | layer metadata | 72,959 | not yet |
| No provenance dates | [layer_stats.txt](../../../results/layer_stats.txt) | 72,959 | not yet |

## Gaps

| Missing | Probably lives in | How to get it |
|---|---|---|
| Pipe inverts and slopes | City PCSWMM models (13 pump-station areas); 2014 "adjusted drainage system"; H&H survey CADD files; JIRR as-builts | [records requests](../gaps.md) |

## Reproduce

```bash
python3 scripts/layer_stats.py > results/layer_stats.txt
```
