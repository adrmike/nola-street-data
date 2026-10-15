# New Orleans street and drainage data

I want residents to be able to propose real changes to their own streets, with drawings an engineer can check instead of redraw. That has to start from public data, so this repo audits it: what New Orleans publishes about its streets and drainage, how good it actually is (measured, not stated), what's broken, what's missing, and where the missing stuff probably lives.

It's a catalog, not a mirror. Pages link to the live City and USGS services, and every number on them comes from a script and a command in this repo. The [errata](docs/new-orleans/errata.md) are our findings, not official ones. We'd like to raise them with the data holders where we can find a contact.

The write-up lives in [docs/](docs/). The [New Orleans catalog](docs/new-orleans/) has one page per dataset, all built from [the dataset template](docs/_dataset-template.md). The folder-per-place layout leaves room for Jefferson Parish or anywhere else later.

## Layout

| Path | What |
|---|---|
| [docs/](docs/) | The catalog, one folder per place |
| [scripts/](scripts/) | The checks |
| [results/](results/) | Committed output of every run. The lidar extracts (`ground.csv`, 10–20 MB a patch) are not committed |

## Reproduce

Every command, its output folder and the conventions are on the [methods page](docs/new-orleans/methods.md). The short version:

| Script | Needs | What it does |
|---|---|---|
| `check_drainage.py` | stdlib | Random City records vs the USGS point query service (`--seed` for a repeatable sample) |
| `layer_stats.py` | stdlib | Whole-layer counts, field population, the +20 ft tail, Iris parity, pavement, Edge of Pavement |
| `compare_iris.py` | stdlib | The two public catch basin layers, record by record |
| `dotd_ownership.py` | stdlib | Road ownership in Orleans from LA DOTD's road inventory |
| `pool_patches.py` | stdlib | Pools the committed patch results |
| `block_lidar_check.py` | numpy, [PDAL](https://pdal.io) CLI | One ~400 m patch against the 2021 point cloud: rims, basins, gutter profiles, inlets at low points, inlet locations |
| `deck_check.py` | numpy, PDAL | High catch-basin elevations vs bridge-deck lidar |
| `rim_map.py` | numpy, PDAL | Random tiles citywide: how rim and basin offsets vary by area |
| `survey_rim_check.py` | numpy, PDAL, pdftotext | City rims and the lidar vs the survey table in a City H&H report |
| `ngs_check.py` | numpy, PDAL | Lidar vs NGS survey marks with published heights |
| `drain_lines_check.py` | stdlib | Are drain lines drawn routes or straight node-to-node links? |
| `errata_layers.py` | stdlib; PDAL for `--rasters` | GIS layers and lidar rasters for checking the errata by eye ([how to view](results/gis/README.md)) |

```bash
python3 scripts/layer_stats.py > results/layer_stats.txt
python3 scripts/block_lidar_check.py --center 29.953447,-90.083105 --out results/claiborne
```

The City services are live, so City-side numbers drift as records get edited. The committed results are as of 2026-10-13.

## Licenses

- Code in [scripts/](scripts/) is [MIT](LICENSE).
- Text in [docs/](docs/) is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Data belongs to its publishers, and the terms vary:

| Source | License | How it's used here |
|---|---|---|
| City catch basins | [CC0](https://data.nola.gov/d/se4p-ierc), on the data.nola.gov copy. The ArcGIS services that the scripts query state no license | Linked. Record IDs, types, locations and elevations appear in `results/` |
| Other City GIS layers (manholes, drain lines, Edge of Pavement, pavement segments) | None stated. The City's ArcGIS items carry only disclaimers ("not a survey-quality product", "general informational purposes only") | Linked, not redistributed. Heads up: `results/*/checks.csv`, `rim_map/records.csv` and `survey_lakeview/manholes.csv` carry manhole rim values per record, and `profiles.csv` carries coordinates sampled along Edge of Pavement. Decide before going public |
| City H&H study reports | None stated | Linked. `survey_lakeview/manholes.csv` holds TOC values parsed from the Lakeview report's Appendix C.2 |
| USGS 3DEP lidar, NGS marks | Public domain | Extracts regenerated on demand, not committed. NGS mark heights appear in `results/ngs/` |
| LA DOTD road inventory | "Free to use in any product or publication", plus a disclaimer, on DOTD's portal item | Summaries in `results/dotd_ownership.txt` |
