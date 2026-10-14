# Edge of Pavement

As of 2026-10-13. This is the only public curb-line layer. Use it as a base map and check it in the field, because it's wrong under elevated roadways.

| Property | Value |
|---|---|
| Publisher | City of New Orleans GIS |
| Endpoint | [Basemap/Vector_Basemap/FeatureServer/2](https://maps.nola.gov/server/rest/services/Basemap/Vector_Basemap/FeatureServer/2); the service names it "Edge of payment" |
| Catalog record | [data.nola.gov: Edge of Pavement (Line and Polygon)](https://data.nola.gov/d/igww-2uzd), also on [data.gov](https://catalog.data.gov/dataset/edge-of-pavement-line-and-polygon). Issued 2016-12-28, modified 2021-04-01 |
| License | Not stated: `license` is null on the data.nola.gov record. The ArcGIS Online copy carries only the City disclaimer |
| Horizontal CRS | NAD83 Louisiana South, US ft |
| Vertical | none |
| Records | 14 polygons covering the city |
| Source last modified | The service doesn't expose an edit date. The catalog says: "compiled using 2013 aerial imagery. This layer is meant to represent curbs." |
| Verdict | Good enough to snap inlets to in most of the city. Not current, and not the street curb under I-10 |

Layer description, verbatim: "Polygon dataset created using curb lines. Can be a strain on map documents, this is a very large file. Helpful in seeing street network in the city."

## Measured quality

The test is check E: how far each City inlet sits from the nearest mapped curb line. Curb inlets belong on the curb, so a large distance means one of the two layers is wrong.

| Area | Inlets | Within 3 ft | Over 10 ft | Median (ft) | Results |
|---|---|---|---|---|---|
| Mid-City | 107 | 94% | 0 | 1.1 | [mid_city](../../../results/mid_city) |
| Esplanade | 119 | 97% | 1 | 1.1 | [esplanade](../../../results/esplanade) |
| Poydras / Camp, CBD | 137 | 88% | 6 | 0.9 | [poydras](../../../results/poydras) |
| Read Blvd, NOLA East | 25 | 80% | 1 | 2.1 | [nola_east](../../../results/nola_east) |
| S Claiborne under I-10 | 222 | 66% | 54 | 1.7 | [claiborne](../../../results/claiborne) |

On Claiborne, 50 of the 54 inlets more than 10 ft from a curb line have 2021 bridge-deck points within 10 ft. 30 of the 54 are Vertical (DOTD) curb inlets. 23 are DOTD drop inlets.

- **Evidence: off-curb inlets on Claiborne sit under or beside the I-10 deck,** and none of the 54 has a deck-height elevation.
- **Inference: under the deck, the polygon doesn't trace the street-level curbs.** It was digitized from aerial imagery, which sees the deck, not the street beneath. The inlet positions could also be off; this check can't tell which layer is wrong.
- **Hypothesis, unconfirmed: some are neutral-ground drop inlets under the deck.** It can cover at most the 23 drop inlets.

## Defects

| Defect | Basis | Records affected | Raised with data holder |
|---|---|---|---|
| Inlets under the I-10 deck sit far from the mapped curb lines; which layer is off is unknown | [claiborne](../../../results/claiborne) check E | one corridor measured | not yet |
| 2013 imagery; no edit date on the service | catalog record | whole layer | not yet |
| Layer name typo, "Edge of payment" | service metadata | n/a | not yet |

## Gaps

| Missing | Probably lives in | How to get it |
|---|---|---|
| Current curb and pavement edge | "Pavement Edge (Cyclomedia)" and "Sidewalks (Cyclomedia)" shapefiles, listed in the Lakeview H&H study's data log; JIRR design surveys | [records request](../gaps.md) |

## Reproduce

```bash
python3 scripts/block_lidar_check.py --center 29.953447,-90.083105 --out results/claiborne
```

The other patches are on the [methods page](../methods.md).
