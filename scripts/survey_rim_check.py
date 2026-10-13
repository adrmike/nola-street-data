#!/usr/bin/env python3
"""
Independent check of City manhole rims and the 2021 lidar against a published field survey.

Source: City of New Orleans DPW 724 Lakeview H&H study, Task 4 final report (Jacobs, 2025-03-31),
Appendix C.2 "Engineering Survey" (Batture LLC), PDF pages 216-220: 189 structures with
coordinates and top of casting (TOC). The table labels northing as X and easting as Y.
Datum is not stated in the appendix; the report uses LA South NAD83 ft and NAVD88 throughout.

For each surveyed structure: lidar ground (class 2) at the point, and the nearest City manhole
(OpenGov_Drainage/1, RimEl_Ft) within 10 ft.

Requirements: as block_lidar_check.py, plus pdftotext (poppler).
Usage:
  curl -o /tmp/lakeview.pdf https://nola.gov/nola/media/Resilience/CNO_HHLV_Report_FINAL_20250401.pdf
  python3 scripts/survey_rim_check.py --pdf /tmp/lakeview.pdf --out results/survey_lakeview
"""
import argparse
import collections
import csv
import os
import subprocess
import tempfile

import numpy as np

from block_lidar_check import DRAIN, SR, arcgis_features, robust_sd
from deck_check import read_bounds, z_at

TILE = 800.0       # ft
MATCH = 10.0       # ft


def num(s):
    try:
        return float(s)
    except ValueError:
        return None


def parse(pdf):
    txt = subprocess.run(["pdftotext", "-layout", "-f", "216", "-l", "220", pdf, "-"],
                         check=True, capture_output=True, text=True).stdout
    rows = []
    for line in txt.splitlines():
        t = line.split()
        if len(t) < 6 or not t[0].isdigit() or num(t[1]) is None or num(t[2]) is None or num(t[3]) is None:
            continue
        k = 4
        while k < len(t) and num(t[k]) is None:
            k += 1
        rows.append({"id": int(t[0]), "north": float(t[1]), "east": float(t[2]),
                     "type": " ".join(t[4:k]).lower(), "toc": num(t[k]) if k < len(t) else None})
    return rows


def stats(label, a):
    a = np.asarray([x for x in a if x is not None], float)
    if not len(a):
        return f"  {label:<38} n=0"
    return (f"  {label:<38} n={len(a):>3}  median {np.median(a):+.2f}  robust sd {robust_sd(a):.2f}  "
            f"p05 {np.percentile(a, 5):+.2f}  p95 {np.percentile(a, 95):+.2f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", default="results/survey_lakeview")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    sv = [r for r in parse(args.pdf) if r["toc"] is not None]
    e = np.array([r["east"] for r in sv]); n = np.array([r["north"] for r in sv])
    pad = 50
    mh = arcgis_features(f"{DRAIN}/1", (e.min() - pad, n.min() - pad, e.max() + pad, n.max() + pad),
                         "OBJECTID,RimEl_Ft", in_sr=SR)
    mxy = np.array([[m["geometry"]["x"], m["geometry"]["y"]] for m in mh])

    tiles = collections.defaultdict(list)
    for k, r in enumerate(sv):
        tiles[(int(r["east"] // TILE), int(r["north"] // TILE))].append(k)
    with tempfile.TemporaryDirectory() as td:
        for (tx, ty), ks in tiles.items():
            b = (f"([{tx * TILE - pad}, {(tx + 1) * TILE + pad}], "
                 f"[{ty * TILE - pad}, {(ty + 1) * TILE + pad}]) / EPSG:{SR}")
            ground, _ = read_bounds(b, os.path.join(td, f"{tx}_{ty}.csv"))
            for k in ks:
                sv[k]["lidar"], sv[k]["n_lidar"] = z_at(ground, sv[k]["east"], sv[k]["north"])

    for r in sv:
        d = np.hypot(mxy[:, 0] - r["east"], mxy[:, 1] - r["north"])
        j = int(np.argmin(d))
        rim = mh[j]["attributes"]["RimEl_Ft"]
        ok = d[j] <= MATCH and rim not in (None, 0, -100)
        r.update(city_oid=mh[j]["attributes"]["OBJECTID"] if ok else None, city_rim=rim if ok else None,
                 dist_ft=round(float(d[j]), 1))

    with open(os.path.join(args.out, "manholes.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["survey_id", "type", "east_ft", "north_ft", "toc_ft", "lidar_ft", "n_lidar",
                    "city_objectid", "city_rim_ft", "dist_to_city_ft"])
        for r in sv:
            w.writerow([r["id"], r["type"], r["east"], r["north"], r["toc"],
                        None if r["lidar"] is None else round(r["lidar"], 2), r["n_lidar"],
                        r["city_oid"], r["city_rim"], r["dist_ft"]])

    d = np.array([r["dist_ft"] for r in sv])
    m = [r for r in sv if r["city_rim"] is not None]
    lines = [
        "Lakeview H&H study (DPW 724), Appendix C.2 survey vs 2021 QL1 lidar and City manholes (OpenGov_Drainage/1)",
        f"surveyed structures with TOC: {len(sv)}  types: {dict(collections.Counter(r['type'] for r in sv))}",
        f"nearest City manhole: within 3 ft {np.sum(d <= 3)}, within {MATCH:.0f} ft {np.sum(d <= MATCH)}, "
        f"median {np.median(d):.1f} ft; matched with a usable RimEl_Ft: {len(m)}",
        "",
        "differences (ft):",
        stats("lidar minus survey TOC", [None if r["lidar"] is None else r["lidar"] - r["toc"] for r in sv]),
        stats("lidar minus City RimEl_Ft", [None if r["lidar"] is None else r["lidar"] - r["city_rim"] for r in m]),
        stats("survey TOC minus City RimEl_Ft", [r["toc"] - r["city_rim"] for r in m]),
    ]
    text = "\n".join(lines)
    with open(os.path.join(args.out, "summary.txt"), "w") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
