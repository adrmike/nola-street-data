# 2021 lidar (USGS 3DEP / LaDOTD, Greater New Orleans)

As of 2026-10-13. This is the best public surface. It resolves existing curb-line drainage at the block scale, but it describes existing conditions, not a design surface.

| Property | Value |
|---|---|
| Publisher | USGS 3DEP; collected for LaDOTD by Sanborn Map Company |
| Project | `LA_2021GreaterNewOrleans_C22`; EPT `LA_2021GNO_1_C22` |
| Endpoints | EPT point cloud: `https://s3-us-west-2.amazonaws.com/usgs-lidar-public/LA_2021GNO_1_C22/ept.json`<br>[NOAA InPort 70255](https://www.fisheries.noaa.gov/inport/item/70255) (point cloud) and [76330](https://www.fisheries.noaa.gov/inport/item/76330) (DEM)<br>USGS EPQS point query: `https://epqs.nationalmap.gov/v1/json` |
| License | Public domain (USGS). InPort: "Access Constraints: None" |
| Horizontal CRS | Delivered in NAD83(2011) UTM 15N, metres. The EPT is reprojected to EPSG:3857 |
| Vertical datum, units | NAVD88 (GEOID18), metres, per InPort 70255. The `ept.json` declares no vertical SRS |
| Collected | 2021-11-12 to 2021-11-20 |
| Stated accuracy | Built to the ASPRS 10 cm RMSEz class at 0.35 m nominal pulse spacing, which matches the USGS QL1 spec. Tested NVA is 7.86 cm RMSE on 85 check points; VVA is 17.60 cm at the 95th percentile on 65 |
| Classes used here | 2 (ground), 17 (bridge decks) |
| Verdict | Use as the vertical reference for existing conditions, but re-measure if site work happens. About 0.2 ft of bias against surveyed castings |

InPort use constraint, verbatim (first sentence): "Users should be aware that temporal changes may have occurred since this data set was collected and some parts of this data may no longer represent actual surface conditions."

## Measured quality

| Check | Area | n | Median (ft) | Robust SD (ft) | Results |
|---|---|---|---|---|---|
| Lidar ground minus surveyed top of casting (Batture LLC, ~2023–24) | Lakeview | 186 | −0.18 | 0.18 | [survey_lakeview](../../../results/survey_lakeview) |
| Lidar ground minus NGS published NAVD88 (epoch 2009.55), rod marks | citywide | 4 | +0.51 to +0.81 | | [ngs](../../../results/ngs) |
| same, post and concrete monument | citywide | 2 | −0.20, +0.06 | | same |
| Gutter-profile station noise | 5 patches | per patch | 0.036–0.046 | | patch summaries |
| Along-curb grade over 30 ft | 5 patches | | 0.34–0.48% | | same |
| Inlets at a gutter low point vs random curb stations | 5 patches | 158 / 190 | 84% vs 46% | | [patches_pooled.txt](../../../results/patches_pooled.txt) |
| Self-test ceiling (synthetic street, every inlet low) | | 8 | 88% | | [selftest](../../../results/selftest) |
| Bridge-deck class matches City deck-inlet elevations | citywide | 1,009 | recorded minus deck −0.09 ft | | [deck_check](../../../results/deck_check) |

What this shows:

- **Evidence: the lidar resolves existing drainage geometry.** Pooled over five patches, 84% of inlets sit at gutter low points, against 46% of control stations. Station noise of about 0.04 ft is well under the typical 0.4% grade, which is 0.12 ft of fall per 30 ft.
- **Evidence: against 186 surveyed manhole castings,** the lidar reads 0.18 ft lower, with a robust SD of 0.18.
- **Inference: castings standing slightly proud of the pavement explain part of that bias.** The lidar point is a 2.5 ft median of the surrounding surface. Subsidence can't explain it, since it would make the older lidar read higher than the newer survey.
- **Evidence: published NGS heights can't validate the lidar at this level.** Only 12 of 832 marks in Orleans carry a published NAVD88 height, all at epoch 2009.55, and only 6 are in ground-level settings. See [geodetic control](geodetic-control.md).
- **Evidence: the EPQS point query mixes rasters.** In the seeded sample, 12 of 80 points came from a 2017 raster, not the 2021 collection. The point cloud is the cleaner reference.

## Defects

None found in the lidar itself. The ground class sometimes runs sparse under decks and in the CBD: n_pts drops to 5–9 at some grates.

## Gaps

| Missing | Probably lives in | How to get it |
|---|---|---|
| A post-2021 surface | Cyclomedia 2023 mobile lidar | [records request](../gaps.md) |
| An independent check better than ~0.2 ft | new survey on GULFNet / NGS control; H&H survey CADD files | [records request](../gaps.md) |

## Reproduce

```bash
python3 scripts/block_lidar_check.py --selftest --out results/selftest
curl -o /tmp/lakeview.pdf https://nola.gov/nola/media/Resilience/CNO_HHLV_Report_FINAL_20250401.pdf
python3 scripts/survey_rim_check.py --pdf /tmp/lakeview.pdf --out results/survey_lakeview
python3 scripts/ngs_check.py --out results/ngs
python3 scripts/pool_patches.py > results/patches_pooled.txt
```
