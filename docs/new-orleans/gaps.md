# Gaps and records requests

As of 2026-10-13. Most of the missing data was collected for public projects and sits in contracts, models and plan sets, so records requests can close most of it. Private utilities are the exception.

| Gap | Probably lives in | Evidence it exists | How to get it | Status |
|---|---|---|---|---|
| Pipe and basin inverts, city streets | City PCSWMM models (13 pump-station areas); 2014 "adjusted drainage system" GIS; Batture LLC survey CADD files; DPW 723 Appendix B | [H&H studies](datasets/hh-studies.md): the reports describe and use all four | Records request to the City (DPW / Office of Resilience and Sustainability) | not sent |
| Actual pipe alignments | as-built drawings; S&WB records | the public drain lines are straight node-to-node links ([drain lines](datasets/drain-lines.md)) | Same request | not sent |
| Design-grade street surface: gutter profiles, cross slope, curb height | Cyclomedia 2023 mobile capture | Iris `CMssurl` links to Cyclomedia Street Smart; the City's [Cyclomedia release](https://www.cyclomedia.com/it/node/786) describes ~2,000 miles | Records request: contract, license terms, deliverables list | not sent |
| Current curb and sidewalk geometry | "Pavement Edge (Cyclomedia)" and "Sidewalks (Cyclomedia)" shapefiles; JIRR design surveys | Lakeview H&H data log, items 43–44 | Same request as above | not sent |
| Cyclomedia-derived manholes | "Manholes (Cyclomedia)" shapefile | Lakeview H&H data log, item 42 | Same request | not sent |
| Inverts on state routes | DOTD plan and as-built sheets | standard DOTD practice (inference) | Records request to DOTD, by corridor and limits | not sent; pilot corridor not chosen |
| Subsidence rates | "Assessment of Land Subsidence in New Orleans", CNO and Deltares, May 2023 | Lakeview H&H data log, item 11 | Find it, or request it from the City | not checked |
| Road ownership per segment | [DOTD road inventory](datasets/dotd-roads.md) | public | Done for the patches; not joined to City segments | partial |
| Lanes, lane width, parking, medians, speed | DOTD road inventory layers 86, 89, 90, 92, 39 | public | Not yet joined | open |
| Pavement condition | City pavement management (OCI fields exist but are empty); JIRR pavement assessment | empty fields on [pavement segments](datasets/pavement-segments.md) | Records request | not sent |
| An independent vertical check better than 0.2 ft | New survey tied to GULFNet; H&H survey files | [geodetic control](datasets/geodetic-control.md) | Survey, or the CADD files above | open |
| Planned and funded bike facilities | RPC (ENVISIONED / PROPOSED / FUNDED statuses exist in its schema) | RPC metadata PDF; the public layer has completed facilities only | Ask RPC; contacts are in the metadata PDF | not contacted |
| Private utilities | Utility companies | | Not obtainable; a tool can only flag conflicts | n/a |

## Requests to draft

These are drafts for Michael to send; nothing has been sent.

1. **City GIS (gis@nola.gov): errata and the datum question.** Cover rows E1–E13 on the [errata page](errata.md). Ask for the vertical datum, epoch and source of `RimEl_Ft` and catch basin `Elevation`, and why `Elevation` is aliased InvertElevation.
2. **City records request: Cyclomedia.** Ask for the contract, license terms, deliverables and accuracy specification, plus the derived shapefiles named in the Lakeview data log.
3. **City records request: drainage models and surveys.** Ask for the PCSWMM models, the 2014 adjusted drainage system GIS, DPW 723 Appendix B and the Batture CADD files.
4. **DOTD records request: one pilot corridor.** Ask for drainage plan and as-built sheets.
