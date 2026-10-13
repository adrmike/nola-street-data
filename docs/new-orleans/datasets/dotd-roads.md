# LA DOTD road inventory (LRS)

As of 2026-10-13. This is DOTD's linear-referenced road inventory: ownership, lanes, lane width, medians, parking, curbs, sidewalks, speed limits, AADT and drainage, keyed by route and milepoint. It's the public answer to "who owns this street", and it holds the cross-section fields the City's pavement layer leaves empty.

| Property | Value |
|---|---|
| Publisher | Louisiana DOTD |
| Endpoint | [Roads_and_Highways_OpenData/MapServer](https://maps.dotd.la.gov/road/rest/services/Roads_and_Highways_OpenData/MapServer); 100+ event layers |
| License | DOTD's portal item for this service says: "There are no use limitations of this data … The data is provided free to use in any product or publication, however no warranty, expressed or implied is made …" ([portal item](https://maps.dotd.la.gov/portal/sharing/rest/content/items/2e2421ef4f3b4b29b9d5f4714403bf1d)). The REST `iteminfo` itself is empty. It's a permissive statement plus a disclaimer, not a standard open license |
| CRS | NAD83 UTM 15N, metres (WKID 26915); measures in miles (checked: measure span × 1,609.344 = shape length) |
| Route IDs | Local: parish FIPS prefix, so `071_` is Orleans (e.g. `071_N CLAIBORNE AVE_1_1_030`). State system: `999_` (e.g. `999_I-10`, `999_US 90`, `999_US 90 BUS`) |
| Records | 7,447 current Ownership events on Orleans local routes; 342 state-system route parts in Orleans |
| Source year | `DataYear` 2020 on 6,705 of 7,447 Orleans local events; 2022–2023 on 277; null on 465 |
| Verdict | Use it to tag state vs City jurisdiction per segment. Cross-section fields not yet checked |

Note: the DOTD server returns HTTP 403 to the default Python user agent, so the scripts send their own. DOTD also publishes a second copy at `https://gis.dotd.la.gov/road/rest/services/Roads_and_Highways_OpenData/FeatureServer/91`. It has a coded domain for `Ownership`, but its statewide count differs (162,861 vs 266,600). Which copy is canonical is an open question. The numbers here come from `maps.dotd.la.gov`.

Ownership codes are HPMS ownership codes: [HPMS Field Manual](https://www.fhwa.dot.gov/policyinformation/hpms/fieldmanual/), December 2016 with November 2020 errata, Item 6. The gis.dotd domain uses the same codes. HPMS defines the owner "irrespective of whether agreements exist for maintenance".

## Layers relevant here

| Layer | ID | Key fields |
|---|---|---|
| Ownership | 91 | `Ownership` (HPMS ownership code) |
| Number Of Lanes | 90 | `NumberOfLanes`, `ThroughLanes` |
| Lane Width | 86 | `LaneWidth` |
| Medians | 89 | `MedianType`, `MedianWidthFeet` |
| Parking | 92 | `PeakParking`, `ParkingWidthInside/Outside` |
| Curb Inside / Outside | 80 / 81 | `CurbTypeInside`, `CurbDeficiencyInside` |
| Sidewalk Inside / Outside | 97 / 98 | `SidewalkInsidePresent`, `SidewalkInsideWidth`, ramps, obstructions |
| Speed Limit Zone | 39 | `SpeedLimit` |
| AADT | 52 | `AADT`, `CollectionYear` |
| Drainage | 30 | `DrainageEnclosed`, `DrainageCondition` |
| Route Identification | 20 | `RouteNumber`, `RouteAlternateName` (e.g. "US 90 BUS") |
| Parish | 19 | `ParishFIPS` |

## Measured: ownership in Orleans

Route miles sum every route part: both directions, ramps and connectors. They aren't centerline miles.

| Routes | Ownership code | HPMS meaning | Miles |
|---|---|---|---|
| Local (`071_`) | 4 | City or Municipal Highway Agency | 1,558.6 |
| Local | 26 | Private (other than Railroad) | 291.1 |
| Local | 2 | County Highway Agency | 1.4 |
| Local | 1 | State Highway Agency | 0.6 |
| State system (`999_`, clipped to Orleans) | 1 | State Highway Agency | 291.2 |
| State system | 4 | City or Municipal Highway Agency | 0.6 |

Code 26 at 291 miles is large. HPMS only reports private roads open to public travel, so this layer probably includes roads outside HPMS reporting (inference).

By state route: I-10 104.5 mi, US 90 64.2, I-510 18.6, I-610 18.1, US 90 BUS 14.9, LA 47 14.4, LA 428 10.4, US 11 8.3, LA 39 7.8, LA 46 7.0, US 61 4.8, plus 9 shorter routes ([dotd_ownership.txt](../../../results/dotd_ownership.txt)).

### State-owned routes in each lidar patch

| Patch | Routes intersecting | State-owned |
|---|---|---|
| Mid-City | 11 | US 61 |
| S Claiborne | 18 | I-10, US 90, US 90 BUS |
| Esplanade | 12 | none |
| Read Blvd, NOLA East | 3 | I-10 |
| Poydras / Camp | 19 | none |

- **Evidence: a street name can change owner along its length.** In the Mid-City patch, Tulane Ave appears only as `999_US 61` (code 1). Elsewhere in the central city, `071_TULANE AVE` segments are coded 4. Jurisdiction has to be looked up per segment, not per street name.
- **Inference: Claiborne proposals go through DOTD.** The Claiborne corridor carries state routes (I-10 overhead, US 90 / US 90 BUS), which changes who reviews a proposal and which standards apply.

## Gaps

| Missing | Notes |
|---|---|
| A join of DOTD segments to City pavement segments | not done |
| Quality checks on lane width, lanes and parking | not done |

## Reproduce

```bash
python3 scripts/dotd_ownership.py > results/dotd_ownership.txt
```
