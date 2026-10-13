#!/usr/bin/env python3
"""
2021 QL1 lidar ground vs NGS survey marks with published NAVD88 heights in Orleans Parish.

Marks come from the NGS Data Explorer API (https://geodesy.noaa.gov/api/nde/bounds, field
definitions at /api/nde/meta), queried in 0.05 deg tiles (the API caps a response at 500).
Only marks with stCounty "LA,ORLEANS" and a published orthoHt are compared. Lidar ground is the
median of class-2 points within 2.5 ft (5 ft if sparse) of the mark's state plane position.

Caveats printed with the results: heights are epoch 2009.55, the lidar is Nov 2021, and a mark's
top is not the ground surface (rods sit in sleeves below grade, disks sit on structures).

Requirements: as block_lidar_check.py.
Usage:  python3 scripts/ngs_check.py --out results/ngs
"""
import argparse
import collections
import csv
import json
import os
import tempfile

import numpy as np

from block_lidar_check import M2FT, SR, http_json
from deck_check import read_bounds, z_at

NDE = "https://geodesy.noaa.gov/api/nde/bounds"
BBOX = (29.86, 30.20, -90.14, -89.62)      # lat min/max, lon min/max, covers Orleans Parish
STEP = 0.05
GROUND_SETTINGS = ("ROD", "PAVEMENT", "POST", "CONCRETE MONUMENT")


def marks():
    out = {}
    lat = BBOX[0]
    while lat < BBOX[1]:
        lon = BBOX[2]
        while lon < BBOX[3]:
            page = http_json(NDE, {"minlat": round(lat, 3), "maxlat": round(lat + STEP, 3),
                                   "minlon": round(lon, 3), "maxlon": round(lon + STEP, 3)})
            if len(page) >= 500:
                raise RuntimeError(f"tile {lat},{lon} hit the 500-record cap; reduce STEP")
            out.update((m["pid"], m) for m in page)
            lon += STEP
        lat += STEP
    return [m for m in out.values() if m.get("stCounty", "").strip() == "LA,ORLEANS"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/ngs")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    allm = marks()
    pub = [m for m in allm if m.get("orthoHt", "").strip()]
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for m in pub:
            x, y = float(m["spcEasting"]) * M2FT, float(m["spcNorthing"]) * M2FT
            ground, _ = read_bounds(f"([{x - 60}, {x + 60}], [{y - 60}, {y + 60}]) / EPSG:{SR}",
                                    os.path.join(td, m["pid"] + ".csv"))
            gz, gn = z_at(ground, x, y)
            h = float(m["orthoHt"]) * M2FT
            setting = m.get("setting", "").strip()
            rows.append([m["pid"], m["name"].strip(), m["lat"][:10], m["lon"][:11], setting,
                         m["vertSource"].strip(), m["vertEpoch"].strip(), (m.get("lastRecovered") or "").strip()[:4],
                         m.get("condition", "").strip(), round(h, 2),
                         None if gz is None else round(gz, 2), gn,
                         None if gz is None else round(gz - h, 2),
                         int(any(s in setting.upper() for s in GROUND_SETTINGS))])
    with open(os.path.join(args.out, "marks.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pid", "name", "lat", "lon", "setting", "vert_source", "vert_epoch", "last_recovered",
                    "condition", "navd88_ft", "lidar_ft", "n_lidar", "lidar_minus_mark_ft", "ground_type_setting"])
        w.writerows(rows)

    src = collections.Counter(m.get("vertSource", "").strip() or "(blank)" for m in allm)
    g = [r[12] for r in rows if r[13] and r[12] is not None]
    lines = [f"NGS marks in Orleans Parish (stCounty LA,ORLEANS): {len(allm)}",
             f"  vertSource: {dict(src.most_common())}",
             f"  with a published NAVD88 orthoHt: {len(pub)}  (vertEpoch: "
             f"{dict(collections.Counter(m['vertEpoch'].strip() for m in pub))})",
             "",
             "lidar (2021 QL1 ground) minus published mark height, ft:"]
    for r in rows:
        lines.append(f"  {r[0]} {r[1][:22]:<22} {r[4][:44]:<44} {r[5]:<9} mark {r[9]:>6}  "
                     f"lidar {('%6.2f' % r[10]) if r[10] is not None else '  none'}  "
                     f"diff {('%+6.2f' % r[12]) if r[12] is not None else '   n/a'}")
    if g:
        lines += ["", f"ground-type settings (rod, pavement, post, concrete monument): n={len(g)}  "
                      f"median {np.median(g):+.2f} ft  range {min(g):+.2f} .. {max(g):+.2f}"]
    lines += ["", "caveats: heights are epoch 2009.55, lidar Nov 2021 (12 years of subsidence); rod marks sit",
              "below grade in sleeves and disks sit on structures, so mark top != ground surface"]
    text = "\n".join(lines)
    with open(os.path.join(args.out, "summary.txt"), "w") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
