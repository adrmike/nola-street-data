# Geodetic control (NGS marks, GULFNet)

As of 2026-10-13. Published vertical control in Orleans is thin and dated. GULFNet CORS is what a new community survey would tie to.

## NGS survey marks

| Property | Value |
|---|---|
| Publisher | NOAA National Geodetic Survey |
| Endpoint | NGS Data Explorer API: `https://geodesy.noaa.gov/api/nde/bounds?minlat=&maxlat=&minlon=&maxlon=` (500-record cap); field definitions at [`/api/nde/meta`](https://geodesy.noaa.gov/api/nde/meta) |
| License | Public domain (US federal) |
| Vertical datum | NAVD88; published heights are epoch 2009.55 |
| Records | 832 marks with `stCounty` "LA,ORLEANS" |
| Verdict | Too few published heights to validate the lidar to 0.1 ft |

| Count | n |
|---|---|
| Marks in Orleans | 832 |
| `vertSource` = NOT PUB (no published height) | 738 |
| `vertSource` blank | 82 |
| Published NAVD88 height (GPS OBS 9, LEVELING 2, ADJUSTED 1) | 12 |
| …in ground-level settings (rods, pavement, post, monument) | 7, of which 6 have lidar ground |
| Marks with an ellipsoid height (GEOID18 listed) | 63 |

### Lidar ground minus published mark height (ft)

| Mark | Setting | Mark (ft) | Lidar minus mark (ft) |
|---|---|---|---|
| AU3362 V 387 | stainless rod in sleeve | 0.72 | +0.51 |
| AU2196 DISTRICT 1 A | stainless rod, no sleeve | 10.56 | +0.51 |
| AT0760 V 375 | stainless rod in sleeve | 2.13 | +0.56 |
| BH1821 H 375 | stainless rod, no sleeve | −6.43 | +0.81 |
| BH1134 E 3146 | stone or precast post | 5.12 | −0.20 |
| BH1164 PIKE RESET | top of concrete monument | 8.07 | +0.06 |

The other six are on structures, walls, a CORS antenna and a well, or have no lidar ground. They're in [ngs/marks.csv](../../../results/ngs/marks.csv).

- **Evidence: the lidar reads 0.5–0.8 ft above the four rod marks.**
- **Inference: the comparison can't separate the causes.** Rod tops sit below grade in their sleeves. 12 years of subsidence since the 2009.55 heights would push the result the other way. Lidar bias is a third factor.
- **Inference: NGS leaves most heights unpublished because of subsidence.** Not checked against an NGS statement.

## GULFNet (LSU C4G)

| Property | Value |
|---|---|
| Publisher | LSU Center for GeoInformatics ([C4G](https://c4g.lsu.edu/?p=244287)) |
| What | Statewide CORS network; the official positioning reference in Louisiana (R.S. 50:173.1) |
| Access | Raw data hourly from all GULFNet CORS, "free of charge to the public". NGS redistributes 31 sites. Real-time network (C4GNet) by subscription |
| Geoid caveat | C4G quotes NGS: GEOID12A gives "95% confidence at ± 4 to 8 cm in Louisiana". That figure is for GEOID12A, not the current GEOID18 |
| Verdict | Use it as the control for any community survey. Not assessed further |

## Reproduce

```bash
python3 scripts/ngs_check.py --out results/ngs
```
