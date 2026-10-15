# Drain lines

As of 2026-10-14. These are storm drain links: 72,959 straight lines between manholes and inlets, with pipe size and shape codes. They give network connectivity and pipe size. They don't give pipe location, depth or slope.

| Property | Value |
|---|---|
| Publisher | City of New Orleans GIS (S&WB / DPW drainage) |
| Endpoints | [OpenGov_Drainage/MapServer/2](https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Drainage/MapServer/2), 72,959 records<br>[OpenGovAssets_Iris/MapServer/4](https://maps.nola.gov/server/rest/services/OpenGov/OpenGovAssets_Iris/MapServer/4), 72,960 records, with the `HEIGHT` sum 10 higher, so one extra segment |
| License | Not stated. Not listed on data.nola.gov or data.gov |
| Horizontal CRS | NAD83 Louisiana South, US ft |
| Vertical datum, units | No elevation fields |
| Records | 72,959 |
| Source last modified | Created and edit dates are null on every record |
| Verdict | Schematic connectivity and pipe size only. Not pipe alignments, and not usable for profiles or capacity without inverts |

## Fields

The layer publishes no coded domains, so these `PROFILE` meanings are inferred from the dimensions each code carries.

| Field | Populated (%) | Holds |
|---|---|---|
| `PROFILE` | 100 | C 68,615, B 2,739, O 789, E 467, W 150, D 143, U 56. Inferred: C circular, B box, O open channel, E elliptical. W, D and U are unknown |
| `HEIGHT` | 96.4 | On C lines, the diameter. The most common values are 10, 15, 18, 12, 21, 24, 30, 36, 27 and 42, standard pipe sizes in inches (inference: units aren't stated). On B, O and E lines, the section height |
| `WIDTH` | 4.6 | Only on B, O and E lines (0 on every C line), so presumably section width |
| `LENGTH` | 100 | Equals the drawn length of the line (below), so it isn't an independent pipe length |
| `FROM_NODE`, `TO_NODE`, `UPSTREAM` | not measured | Topology |
| invert or elevation fields | none exist | |

### Missing dimensions, by `PROFILE`

| PROFILE | Lines | `HEIGHT` range | `WIDTH` range | `HEIGHT` missing | Both missing |
|---|---|---|---|---|---|
| C | 68,615 | 0–116 | 0 | 1 | 1 |
| B | 2,739 | 0–192 | 0–341 | 1,558 (57%) | 1 |
| O | 789 | 0–84 | 0–1,164 | 741 | 566 |
| E | 467 | 10–78 | 12–122 | 0 | 0 |
| W | 150 | 0 | 0 | 150 | 150 |
| D | 143 | 0–48 | 0 | 142 | 142 |
| U | 56 | 0–10 | 0 | 52 | 52 |

"Missing" means null or 0. In total, 2,644 lines have no `HEIGHT` ([layer_stats.txt](../../../results/layer_stats.txt)).

## Measured quality

Geometry checks count only lines that sit fully inside each area, so no line is cut at an edge ([drain_lines](../../../results/drain_lines)).

| Check | Mid-City, 3,000 ft box | 40 random 250 m tiles |
|---|---|---|
| Lines checked | 544 | 812 |
| Straight two-vertex lines | 544 | 811 |
| Line ends within 1 ft of a manhole or inlet | 78% (median 0.00 ft) | 76% (median 0.00 ft) |
| Line ends more than 3 ft from any node, but on another drain line | 97 of 232 | 192 of 388 |
| Line ends with neither: median distance to nearest node | 12.8 ft | 12.9 ft |
| `LENGTH` within 1% of drawn length | 90% (median ratio 1.000) | 82% (median ratio 1.000) |

What this shows:

- **Evidence: the lines are node-to-node links, not drawn pipe routes.** Nearly every line is one straight segment, and most end exactly on a manhole or inlet point.
- **Inference: `LENGTH` was computed from the drawing,** not measured in the field, since it matches the straight-line length.
- **Hypothesis: lines were snapped to older node positions.** 12% of line ends sit a median 13 ft from the nearest node (middle half 9–23 ft) with no other line there. Inlets may have moved in a later update, such as the 2023 Cyclomedia capture, while the lines kept their old ends. Unconfirmed.

From the Lakeview H&H study, not measured here: its survey found many pipes recorded with the wrong shape or size, with 59 rectangular-to-circular corrections and 58 size changes. Surveyed manhole inverts averaged 0.74 ft lower than the previous model ([H&H studies](hh-studies.md)).

## Defects

Our findings, not the publisher's. Details on the [errata page](../errata.md).

| Defect | Basis | Records affected | Raised with data holder |
|---|---|---|---|
| No units on `HEIGHT` / `WIDTH`; no coded domain for `PROFILE` | layer metadata | 72,959 | not yet |
| No provenance dates | [layer_stats.txt](../../../results/layer_stats.txt) | 72,959 | not yet |
| Box and other non-circular sections missing dimensions | [layer_stats.txt](../../../results/layer_stats.txt) | 2,643 non-circular lines without `HEIGHT` | not yet |
| Schematic geometry isn't documented as schematic | [drain_lines](../../../results/drain_lines) | whole layer | not yet |

## Gaps

| Missing | Probably lives in | How to get it |
|---|---|---|
| Pipe inverts and slopes | City PCSWMM models (13 pump-station areas); 2014 "adjusted drainage system"; H&H survey CADD files; JIRR as-builts | [records requests](../gaps.md) |
| Actual pipe alignments | as-built drawings; S&WB records | [records requests](../gaps.md) |
| `PROFILE` code definitions | S&WB / City GIS | ask |

## Reproduce

```bash
python3 scripts/layer_stats.py > results/layer_stats.txt
python3 scripts/drain_lines_check.py --center 29.96375,-90.0965 --size 914 --out results/drain_lines/mid_city
python3 scripts/drain_lines_check.py --tiles 40 --seed 1 --out results/drain_lines/tiles
```
