# GIS layers for checking the errata

As of 2026-10-14. These layers put each [errata](../../docs/new-orleans/errata.md) item on a map so it can be checked by eye against imagery, the lidar and the live City layers. They're our findings, not official data.

Regenerate with:

```bash
python3 scripts/errata_layers.py --out results/gis --rasters claiborne
```

## Layers

Vectors are GeoJSON in EPSG:3452 (NAD83 Louisiana South, US ft). `rim_map_tiles.geojson` is EPSG:3857. Point layers have a `streetview` field linking to Google Street View at that spot. Street View imagery dates vary, so check the date shown in the viewer.

| File | Errata | What to look for | Useful fields |
|---|---|---|---|
| `e3_basins_over_10ft.geojson` | E3 | Are inlets labeled `deck` actually on an elevated roadway? | `label` (deck / ground / neither), `recorded_ft`, `deck_ft`, `ground_ft` |
| `e4_poydras_basins.geojson` | E4 | Anything different about the `invert_like` inlets on Camp, Poydras and Magazine? | `invert_like`, `lidar_minus_recorded_ft` |
| `e5_basins_missing_from_iris.geojson` | E5 | Do these inlets exist? Are they duplicates of nearby ones? | `gisid`, `type`, `street` |
| `e7_rims_minus100.geojson` | E7 | Real manholes with a placeholder rim? | `rim_ft`, `basin` |
| `e8_lakeview_survey.geojson`, `e8_lakeview_survey_to_city.geojson` | E8 | Surveyed manholes, with a line to the nearest City manhole | `dist_ft`, `toc_ft`, `nearest_city_rim_ft` |
| `e10_claiborne_inlets.geojson` | E10 | Inlets far from the mapped curb line: under the deck, in the neutral ground, or misplaced? | `off_curb_10ft`, `deck_within_10ft`, `type`, `dist_to_curb_ft` |
| `dotd_ownership_patches.geojson` | context | Which segments DOTD codes state-owned, in each lidar patch | `state_owned`, `route`, `ownership_meaning` |
| `rim_map_tiles.geojson` | open question | How rim and basin offsets vary by area | `rim_median_ft`, `basin_median_ft`, `rim_minus_basin_ft` |
| `claiborne/ground_ft.tif` | E3, E10 | Bare ground from the 2021 lidar; render as hillshade to see curbs and medians | elevation, ft NAVD88 |
| `claiborne/deck_ft.tif` | E3, E10 | Bridge-deck surface: the I-10 footprint and height | elevation, ft NAVD88 |
| `claiborne/intensity.tif` | E10 | Lidar return intensity: lane striping, crosswalks, paint | |

The `.tif` files are 4 MB each and not committed. Generate them with the command above. Any patch folder that has a `ground.csv.pipeline.json` works, e.g. `--rasters claiborne poydras`.

## Setting up QGIS

QGIS is free; get it from [qgis.org](https://qgis.org). Remote point clouds need 3.20 or later.

1. **Project CRS:** Project → Properties → CRS → EPSG:3452. Our layers and the City's then line up with no reprojection.
2. **Our layers:** drag the `.geojson` and `.tif` files in. For `ground_ft.tif`, set Symbology → Hillshade. For `deck_ft.tif`, use Singleband pseudocolor at about 60% opacity.
3. **Live City layers:** in the Browser panel, ArcGIS REST Servers → New Connection → `https://maps.nola.gov/server/rest/services`. The useful ones:
   - `OpenGov/OpenGov_Drainage`: catch basins, manholes, drain lines
   - `Basemap/Vector_Basemap`: layer 2 "Edge of payment" (curb polygons)
   - `Basemap/Basemap` (MapServer): layer 5 Road Centerline
4. **Imagery:** in the Browser panel, XYZ Tiles → New Connection. URL `https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}`, max zoom 16. This is USDA/USGS imagery, public domain. Tiles stop at zoom 16 here, about 2 m per pixel. That's enough to see the I-10 deck, but too coarse for curbs. Use the lidar hillshade and intensity for those.
5. **Point cloud (optional, 3D):** Layer → Add Layer → Add Point Cloud Layer → protocol HTTP(S), URL `https://s3-us-west-2.amazonaws.com/usgs-lidar-public/LA_2021GNO_1_C22/ept.json`. Then View → 3D Map View. Classification 17 is bridge deck. If remote loading fails, the rasters above cover the same ground.
6. **Street View:** with the Identify tool, click a point and open its `streetview` link. To make it one click, add an Action of type Open URL with `[% "streetview" %]`.

## Example: Claiborne under I-10

- **Physical:** `deck_ft.tif` over the `ground_ft.tif` hillshade shows exactly where the I-10 deck is.
- **Jurisdiction:** `dotd_ownership_patches.geojson`, filtered to `state_owned`, shows which segments DOTD codes as state-owned (I-10, US 90, US 90 BUS here). The City-owned Claiborne segments carry code 4.
- **Inlets:** style `e10_claiborne_inlets.geojson` by `off_curb_10ft`, then compare against the live Edge of Pavement outline and the intensity raster's curb and lane paint. That shows whether each off-curb inlet sits at a street-level curb the polygon missed, in the neutral ground, or somewhere it shouldn't be.

## Caveats

- **Alignment:** our layers, the City layers and the lidar rasters agree in EPSG:3452. Imagery comes in through Web Mercator, so expect about a metre of shift against it.
- **E3 labels** come from matching elevations within 1 ft. They're our inference, which is what this map is for checking.
