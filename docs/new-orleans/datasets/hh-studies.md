# City H&H drainage studies

As of 2026-10-13. These are the City's hydrologic and hydraulic study reports. Two of them describe field surveys of manholes with inverts and top of casting, and one publishes its survey table. They're the best public source of depth data, and a pointer to much more.

| Property | Value |
|---|---|
| Publisher | City of New Orleans Office of Resilience and Sustainability / DPW |
| Index page | [Hydrologic and Hydraulic (H&H) Studies](https://nola.gov/next/sustainability/urban-water/hydrologic-and-hydraulic-(h-h)-studies/) |
| License | Not stated |
| Vertical datum | NAVD88 in both reports' models and DEMs. The survey appendix doesn't state its datum |
| Verdict | Lakeview Appendix C.2 is usable now. Everything else is a records request |

## Reports checked

| Report | File | Pages | Survey content published |
|---|---|---|---|
| DPW 724 Lakeview N&S, Task 4 final (Jacobs, 2025-03-31) | [CNO_HHLV_Report_FINAL_20250401.pdf](https://nola.gov/nola/media/Resilience/CNO_HHLV_Report_FINAL_20250401.pdf) (232 MB) | 370 | Yes. Appendix C.2 "Engineering Survey", PDF pages 216–220: 189 structures with X, Y, TOC, inverts, pipe sizes |
| DPW 723 Mid-City / City Park / Navarre, final draft (CDM Smith, 2025-08-12) | [DPW723-...-Draft-20250812.pdf](https://nola.gov/nola/media/Resilience/DPW723-H-H-Mid-City-City-Park-Navarre-Final-Report-Draft-20250812.pdf) | 120 | No. The text cites Appendix B "Survey Data", but the PDF ends at chapter 6 |
| West End H&H final report | [2-0-West-End-H-H-Study-Final-Report.pdf](https://nola.gov/nola/media/Resilience/Projects/2-0-West-End-H-H-Study-Final-Report.pdf) | 105 | No survey content found |

## What the reports state

These are quotes and figures from the reports, not measured here.

| Claim | Source |
|---|---|
| Batture LLC surveyed 180 manholes (about 170 locations selected), with "inverts, top of casting elevations, and GPS coordinates … in an AutoCAD format" | DPW 723 §2.6–2.7 |
| City GIS "Adjusted drainage system (2014)": "about 200-300 inlets and manhole within the project area. The data included depths with rims and invert information" | DPW 723 §2.3.3 |
| City GIS "Catch basins (2024)": "depth, rim, and invert elevation for only one manhole within the project area" | DPW 723 §2.3.3 |
| City SWMM models: 13 project areas aligned with S&WB pump station service areas, NAVD88, LA South NAD83 | DPW 723 §2.2 |
| City models used lidar to approximate inverts where survey was missing | DPW 723 §2.4.1 |
| 189 manholes surveyed: 143 with pipe inverts, 4 unopened, 22 outside the area, 32 on the minor system | DPW 724 Task 2 technical memo |
| Surveyed inverts averaged about 0.74 ft lower than the previous model; 78% were lower | DPW 724 Task 2 technical memo |
| Data log lists City shapefiles "Catch Basins (Cyclomedia/DPW)", "Manholes (Cyclomedia)", "Pavement Edge (Cyclomedia)", "Sidewalks (Cyclomedia)" | DPW 724 Appendix A data log, items 41–44 |
| Comment on data-log item 6 (2020 Drainage Map, West End): "2014 Adjusted Drainage System (Rubber-sheeted Drainage Lines and Drainage Structures). Approximate location/work as schematic diagram of system—not to same accuracy as the Cyclomedia-derived base data sets." | DPW 724 Appendix A data log |
| Data log item 11: "Assessment of Land Subsidence in New Orleans", CNO and Deltares, dated May 2023 | DPW 724 Appendix A data log |

## Measured quality (Lakeview Appendix C.2)

| Check | n | Median (ft) | Robust SD (ft) |
|---|---|---|---|
| Rows parsed with TOC | 189 | | |
| Lidar minus survey TOC | 186 | −0.18 | 0.18 |
| Survey TOC minus City `RimEl_Ft` (nearest within 10 ft) | 66 | −0.03 | 0.33 |
| Distance to nearest City manhole | 189 | median 13.1 ft | |

Coordinates: the table's `X` column holds northing and `Y` holds easting. The values only make sense as LA South US ft read that way, and survey #1 lands on lidar ground within 0.11 ft. That's inference from fit; the appendix doesn't say.

## Gaps

| Missing | How to get it |
|---|---|
| DPW 723 Appendix B (survey data) and the Batture CADD files | [records request](../gaps.md) |
| 2014 "adjusted drainage system" GIS | [records request](../gaps.md) |
| City PCSWMM models (13 areas) | [records request](../gaps.md) |
| Cyclomedia-derived shapefiles (manholes, pavement edge, sidewalks) | [records request](../gaps.md) |

## Reproduce

```bash
curl -o /tmp/lakeview.pdf https://nola.gov/nola/media/Resilience/CNO_HHLV_Report_FINAL_20250401.pdf
python3 scripts/survey_rim_check.py --pdf /tmp/lakeview.pdf --out results/survey_lakeview
```
