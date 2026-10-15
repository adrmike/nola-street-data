# Methods

As of 2026-10-13. Every number on these pages comes from one of the commands below. Outputs are committed under [results/](../../results). Run from the repo root.

## Environment

| Tool | Version used | Needed by |
|---|---|---|
| Python | 3.14.8 | everything; stdlib-only scripts run on 3.9+ |
| numpy | 2.5.4 | lidar scripts |
| PDAL CLI | 2.10.2 | lidar scripts |
| pdftotext (poppler) | 26.02.0 | `survey_rim_check.py` only |

## Commands

City services are live, so City-side counts drift as records get edited. Lidar results don't.

| Output | Command | Reads |
|---|---|---|
| [layer_stats.txt](../../results/layer_stats.txt) | `python3 scripts/layer_stats.py > results/layer_stats.txt` | City GIS |
| [iris_vs_drainage.txt](../../results/iris_vs_drainage.txt), [iris_drainage_only.csv](../../results/iris_drainage_only.csv) | `python3 scripts/compare_iris.py > results/iris_vs_drainage.txt` | City GIS |
| [epqs/sample.txt](../../results/epqs/sample.txt) | `python3 scripts/check_drainage.py 40 --seed 1 > results/epqs/sample.txt` | City GIS, USGS EPQS |
| [epqs/tail.txt](../../results/epqs/tail.txt) | `python3 scripts/check_drainage.py 40 --tail --seed 1 > results/epqs/tail.txt` | City GIS, USGS EPQS |
| [mid_city/](../../results/mid_city) | `python3 scripts/block_lidar_check.py --out results/mid_city` | City GIS, 2021 lidar |
| [claiborne/](../../results/claiborne) | `python3 scripts/block_lidar_check.py --center 29.953447,-90.083105 --out results/claiborne` | same |
| [esplanade/](../../results/esplanade) | `python3 scripts/block_lidar_check.py --center 29.972007,-90.072059 --out results/esplanade` | same |
| [nola_east/](../../results/nola_east) | `python3 scripts/block_lidar_check.py --center 30.035906,-89.975136 --out results/nola_east` | same |
| [poydras/](../../results/poydras) | `python3 scripts/block_lidar_check.py --center 29.949195,-90.069572 --out results/poydras` | same |
| [selftest/](../../results/selftest) | `python3 scripts/block_lidar_check.py --selftest --out results/selftest` | nothing |
| [patches_pooled.txt](../../results/patches_pooled.txt) | `python3 scripts/pool_patches.py > results/patches_pooled.txt` | the five patch folders |
| [deck_check/](../../results/deck_check) | `python3 scripts/deck_check.py --out results/deck_check` | City GIS, 2021 lidar |
| [rim_map/](../../results/rim_map) | `python3 scripts/rim_map.py --tiles 120 --seed 1 --out results/rim_map` | City GIS, 2021 lidar |
| [survey_lakeview/](../../results/survey_lakeview) | `curl -o /tmp/lakeview.pdf https://nola.gov/nola/media/Resilience/CNO_HHLV_Report_FINAL_20250401.pdf`<br>`python3 scripts/survey_rim_check.py --pdf /tmp/lakeview.pdf --out results/survey_lakeview` | City report (232 MB), City GIS, 2021 lidar |
| [ngs/](../../results/ngs) | `python3 scripts/ngs_check.py --out results/ngs` | NGS API, 2021 lidar |
| [dotd_ownership.txt](../../results/dotd_ownership.txt) | `python3 scripts/dotd_ownership.py > results/dotd_ownership.txt` | LA DOTD |
| [drain_lines/mid_city/](../../results/drain_lines/mid_city) | `python3 scripts/drain_lines_check.py --center 29.96375,-90.0965 --size 914 --out results/drain_lines/mid_city` | City GIS |
| [drain_lines/tiles/](../../results/drain_lines/tiles) | `python3 scripts/drain_lines_check.py --tiles 40 --seed 1 --out results/drain_lines/tiles` | City GIS |
| [gis/](../../results/gis) | `python3 scripts/errata_layers.py --out results/gis --rasters claiborne` | committed results, City GIS, LA DOTD, 2021 lidar (rasters) |

Lidar patches stream 10–20 MB of points into `<out>/ground.csv`. That file is not committed. `--reuse` reruns the analysis on it without streaming again. The exact PDAL bounds are in each folder's `ground.csv.pipeline.json`.

## Conventions

- **Offsets** are lidar minus recorded, in feet. Positive means the record sits below the lidar surface.
- **Lidar ground at a point** is the median of class-2 points within 2.5 ft. `block_lidar_check.py` needs at least 5 points. The other scripts need 3 and widen to 5 ft if sparse.
- **Robust SD** is 1.4826 × median absolute deviation.
- **Units and coordinates.** Feet are US survey feet. State plane is NAD83 Louisiana South, EPSG:3452 (the City's WKID 102682).
- **Lidar vertical.** Z is NAVD88 (GEOID18) metres per [NOAA InPort 70255](https://www.fisheries.noaa.gov/inport/item/70255), converted with 3.280833333. The EPT `ept.json` itself declares no vertical SRS.
- **Bridge deck** is LAS class 17 in the 2021 cloud.

### Patch checks (`block_lidar_check.py`)

| Check | What | Reading |
|---|---|---|
| A | Manhole `RimEl_Ft` vs lidar at the rim | datum and record accuracy |
| B | Catch basin `Elevation` vs lidar at the grate; over 5 ft off is counted separately | same, for inlets |
| C | Gutter profiles every 3 ft along mapped curb lines, 25th percentile of points within 2 ft | noise vs grade |
| D | Median of the profile 15–40 ft either side minus at the inlet; over 0 means the inlet is low. Control: random curb stations at least 50 ft from any inlet | can lidar resolve drainage |
| E | Inlet distance to the 2013 curb line, pairs under 3 ft apart, type breakdown, bridge deck within 10 ft | location plausibility |

On a synthetic street where every inlet truly sits at a low point, check D scores 7 of 8 (88%). Treat that as the method's ceiling.

## Caveats

- **Seeded EPQS sample.** `check_drainage.py --seed 1` picks the same records only while the layer counts stay the same.
- **Mixed EPQS sources.** EPQS returns the source raster's acquisition date. 12 of the 80 sampled points came from a 2017 raster, not 2021.
- **Horizontal alignment.** Lidar goes EPSG:3857 → 3452 through PDAL, and City geometry is reprojected by the ArcGIS server. Inlets land a median 0.9–2.1 ft from the mapped curb lines in every patch, so the two paths agree to about a foot. That's inference, not a geodetic test.
