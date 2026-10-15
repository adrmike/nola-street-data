# New Orleans street and drainage data

As of 2026-10-13. Public data supports dimensionally honest street proposals in New Orleans, but not drainage-aware design. The published elevations describe the street surface, and nothing public describes depth.

## Findings

Each item is labelled evidence (measured here, with a committed command) or inference (interpretation).

- **Evidence: the 2021 public lidar resolves existing drainage.** Across five ~400 m patches, 84% of City inlets sit at gutter low points, against 46% of random curb stations. It's the best public surface, about 0.2 ft below surveyed manhole castings. [Lidar](datasets/lidar-2021.md)
- **Evidence: catch basin "InvertElevation" holds the street surface,** not inverts. In 120 random tiles, only 1 of 2,799 basins sat at an invert-like depth below the lidar. The values match the Cyclomedia-linked `Z` in the Iris layer to 0.1 ft. Inference: they were captured during Cyclomedia's 2023 drive. [Catch basins](datasets/catch-basins.md)
- **Evidence: most catch-basin elevations above 20 ft are elevated roadways.** 741 of those 803 inlets match bridge-deck lidar within 1 ft. They aren't bad data or depths. [Catch basins](datasets/catch-basins.md)
- **Evidence: City elevations shift by area against the lidar, and rims and basins shift together.** Rims run −0.31 ft and basins +0.24 ft citywide, with r = 0.76 between per-tile medians. Read Blvd reads +1.2 ft on both. [Manholes](datasets/manholes.md)
- **Inference: the shift lives in a shared reference,** the lidar surface or common vertical control, not in either layer. Subsidence would push the two layers apart.
- **Evidence: depth data exists but isn't published.** City H&H studies describe surveyed inverts, a 2014 drainage GIS with inverts, and the City's SWMM models. One report publishes its 189-structure survey table. [H&H studies](datasets/hh-studies.md)
- **Evidence: ownership is public.** DOTD's road inventory tags 291 route-miles in Orleans as state-owned, including I-10, US 90 and US 90 BUS on the Claiborne corridor. [DOTD roads](datasets/dotd-roads.md)

**Tool rule:** use the lidar as the vertical reference. Treat City elevations as relative information, corrected per area. Flag `on_deck` and `possible_depth` explicitly, and never let a derived value replace the original.

## Inventory

| Dataset | Publisher | Holds | Measured quality | License | Verdict |
|---|---|---|---|---|---|
| [Catch basins](datasets/catch-basins.md) | City GIS | 81,602 inlets: location, type, surface elevation | Surface elevation within ~0.3 ft of lidar; 1,009 deck inlets; one CBD pocket of invert-like values | CC0 (data.nola.gov copy) | Locations and relative grade, not depth |
| [Manholes](datasets/manholes.md) | City GIS | 48,317 rims | Rims −0.31 ft vs lidar citywide, varying by area; −0.03 ft vs survey in Lakeview; positions ~13 ft off there | not stated | Surface control after per-area correction |
| [Drain lines](datasets/drain-lines.md) | City GIS | 72,959 straight node-to-node links: size, shape code | Not pipe alignments; 57% of box culverts lack a height; no inverts | not stated | Connectivity and pipe size only |
| [Edge of Pavement](datasets/edge-of-pavement.md) | City GIS | Curb-line polygons, 2013 imagery | 66–97% of inlets within 3 ft; wrong under I-10 | not stated | Base map; verify on site |
| [Pavement segments](datasets/pavement-segments.md) | City GIS | 25,129 blocks: width, right-of-way | Widths on 76%; lanes, speed, jurisdiction, condition empty | not stated | Starting widths only |
| [2021 lidar](datasets/lidar-2021.md) | USGS / LaDOTD | Point cloud, DEM | NVA 7.86 cm stated; −0.18 ft vs 186 surveyed castings | Public domain | Vertical reference for existing conditions |
| [DOTD road inventory](datasets/dotd-roads.md) | LA DOTD | Ownership, lanes, widths, parking, curbs, sidewalks, AADT | Ownership summarized; the rest not yet checked | "free to use" + disclaimer | Jurisdiction per segment |
| [Geodetic control](datasets/geodetic-control.md) | NGS, LSU C4G | Survey marks, CORS | 12 of 832 Orleans marks have published heights | Public domain / free raw data | Control for new surveys |
| [H&H studies](datasets/hh-studies.md) | City OR&S / DPW | Model reports, one survey table | Lakeview survey vs City rims: −0.03 ft | not stated | Best public depth source; pointer to more |

## Other sources checked, not yet assessed

| Source | What's there | License | Notes |
|---|---|---|---|
| [City traffic signals](https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Signals/MapServer) | 461 signalized intersections with names and `Owner` (Local 296, State 165); 10,302 signal heads | not stated; City disclaimer | Equipment type, install and inspection fields are empty. The service says it's "fed from a live asset management system and is updated on a nightly basis" |
| [City "State Roads"](https://maps.nola.gov/server/rest/services/Basemap/Vector_Basemap/FeatureServer/7) | 1,633 statewide route lines (19 touch Orleans) | not stated | Cartographic labels, no ownership. Use [DOTD](datasets/dotd-roads.md) instead |
| [RPC on-street bike facilities](https://services2.arcgis.com/rojlIZfHqM460MaC/arcgis/rest/services/Bicycle_On_Street_Facilities_(RPC_2023)_view/FeatureServer/0) | 406 segments (317 in Orleans), 2023 snapshot | RPC terms: citation and disclaimer required, no resale; the metadata PDF says "no access and use limitations" | Public, but completed facilities only (405 COMPLETED, 1 CONVERTED). The ENVISIONED / PROPOSED / FUNDED statuses in RPC's schema aren't public |
| Mapillary detections (`object--catch-basin`, `object--manhole`) | Third location check for inlets | Imagery CC BY-SA 4.0. Detections fall under Mapillary's Terms of Use (attribution; no mere redistribution) | Every API and tile request needs a token, so New Orleans coverage is not checked |
| Cyclomedia 2023 capture | Imagery, mobile lidar, asset layers | City contract; terms unknown | Public only through the Iris catch-basin fields. [Records request](gaps.md) |

Licensing note: the City's ArcGIS services carry either no license text or a disclaimer, such as "not a survey-quality product" or "provided for general informational purposes only". Those are warranty disclaimers, not grants. Only Catch Basins has an open license (CC0), on its data.nola.gov copy.

## Pages

- [Errata](errata.md): possible defects we found, with what we measured kept separate from what we infer. These are our findings, not the publishers'
- [Gaps and records requests](gaps.md)
- [Methods](methods.md): every command behind every number
