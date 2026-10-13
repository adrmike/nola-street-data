#!/usr/bin/env python3
"""
Are high catch-basin elevations inlets on elevated roadways?

For every City catch basin matching --where (default Elevation > 10 ft), compare the recorded
Elevation with the 2021 QL1 lidar at the same spot, both bare ground (class 2) and bridge deck
(class 17), and label each record:
  ground  |recorded - ground| <= 1.5 ft
  deck    |recorded - deck|   <= 1.0 ft
  neither everything else (no lidar, or matches nothing)
Records are grouped into 250 m tiles; one PDAL read per tile.

Requirements: as block_lidar_check.py (numpy + PDAL CLI).
Usage:  python3 scripts/deck_check.py [--where "Elevation > 10"] [--out results/deck_check]
"""
import argparse
import collections
import csv
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from block_lidar_check import DRAIN, EPT, M2FT, SR, Grid, http_json, ll_to_3857

TILE = 250.0       # m, EPSG:3857
MARGIN = 15.0      # m
GROUND_TOL, DECK_TOL = 1.5, 1.0


def fetch(where, sr):
    out, off = [], 0
    while True:
        res = http_json(f"{DRAIN}/0/query", {
            "where": where, "outFields": "OBJECTID,Elevation,CatchBasinType,Street,Neighborhood",
            "returnGeometry": "true", "outSR": sr, "orderByFields": "OBJECTID",
            "resultOffset": off, "resultRecordCount": 2000, "f": "json"})
        page = res.get("features", [])
        out += [f for f in page if f.get("geometry")]
        if len(page) < 2000:
            return out
        off += len(page)


def read_tile(key, td):
    tx, ty = key
    x0, y0 = tx * TILE - MARGIN, ty * TILE - MARGIN
    x1, y1 = (tx + 1) * TILE + MARGIN, (ty + 1) * TILE + MARGIN
    return read_bounds(f"([{x0}, {x1}], [{y0}, {y1}])", os.path.join(td, f"{tx}_{ty}.csv"))


def read_bounds(bounds, out):
    """Ground (class 2) and bridge-deck (class 17) Grids for an EPT bounds string; Z in ft."""
    pipe = {"pipeline": [
        {"type": "readers.ept", "filename": EPT, "bounds": bounds},
        {"type": "filters.range", "limits": "Classification[2:2],Classification[17:17]"},
        {"type": "filters.reprojection", "out_srs": f"EPSG:{SR}"},
        {"type": "writers.text", "format": "csv", "order": "X,Y,Z,Classification",
         "keep_unspecified": False, "precision": 3, "filename": out}]}
    for attempt in range(3):
        r = subprocess.run(["pdal", "pipeline", "--stdin"], input=json.dumps(pipe), text=True, capture_output=True)
        if r.returncode == 0:
            break
    else:
        raise RuntimeError(f"{bounds}: {r.stderr.strip()[:300]}")
    pts = np.loadtxt(out, delimiter=",", skiprows=1, ndmin=2)
    os.remove(out)
    if len(pts) == 0:
        return None, None
    pts[:, 2] *= M2FT
    g, d = pts[pts[:, 3] == 2, :3], pts[pts[:, 3] == 17, :3]
    return (Grid(g) if len(g) else None), (Grid(d) if len(d) else None)


def z_at(grid, x, y):
    if grid is None:
        return None, 0
    for r in (2.5, 5.0):
        z = grid.z_near(x, y, r)
        if len(z) >= 3:
            return float(np.median(z)), len(z)
    return None, len(z)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--where", default="Elevation > 10")
    ap.add_argument("--out", default="results/deck_check")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    feats = fetch(args.where, SR)
    ll = {f["attributes"]["OBJECTID"]: (f["geometry"]["x"], f["geometry"]["y"]) for f in fetch(args.where, 4326)}
    tiles = collections.defaultdict(list)
    for k, f in enumerate(feats):
        x, y = ll_to_3857(*ll[f["attributes"]["OBJECTID"]])
        tiles[(int(x // TILE), int(y // TILE))].append(k)
    print(f"{len(feats)} records where {args.where!r}, {len(tiles)} tiles of {TILE:.0f} m")

    rows = []
    with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(args.workers) as pool:
        futs = {pool.submit(read_tile, key, td): key for key in tiles}
        for n, fut in enumerate(futs, 1):
            ground, deck = fut.result()
            for k in tiles[futs[fut]]:
                a = feats[k]["attributes"]
                x, y = feats[k]["geometry"]["x"], feats[k]["geometry"]["y"]
                rec = a["Elevation"]
                gz, gn = z_at(ground, x, y)
                dz, dn = z_at(deck, x, y)
                label = ("deck" if dz is not None and abs(dz - rec) <= DECK_TOL else
                         "ground" if gz is not None and abs(gz - rec) <= GROUND_TOL else "neither")
                rows.append([a["OBJECTID"], a.get("CatchBasinType"), a.get("Street"), a.get("Neighborhood"),
                             rec, None if gz is None else round(gz, 2), gn,
                             None if dz is None else round(dz, 2), dn, label])
            if n % 25 == 0:
                print(f"  {n}/{len(tiles)} tiles")
    rows.sort(key=lambda r: r[0])
    with open(os.path.join(args.out, "records.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["objectid", "type", "street", "neighborhood", "recorded_ft", "ground_ft", "n_ground",
                    "deck_ft", "n_deck", "label"])
        w.writerows(rows)

    def table(title, key, keys):
        c = collections.Counter((key(r), r[9]) for r in rows)
        out = [title, f"  {'':<28} {'n':>6} {'deck':>6} {'ground':>7} {'neither':>8}"]
        for k in keys:
            n = sum(c[(k, l)] for l in ("deck", "ground", "neither"))
            if n:
                out.append(f"  {str(k):<28} {n:>6} {c[(k, 'deck')]:>6} {c[(k, 'ground')]:>7} {c[(k, 'neither')]:>8}")
        return out

    band = lambda r: "10-15 ft" if r[4] <= 15 else "15-20 ft" if r[4] <= 20 else "over 20 ft"
    dotd = lambda r: "DOTD types" if r[1] and "DOTD" in r[1] else "other types"
    deck_off = [r[4] - r[7] for r in rows if r[9] == "deck"]
    lines = [f"where {args.where!r}: {len(rows)} records, {len(tiles)} tiles; lidar LA_2021GNO_1_C22 classes 2 and 17",
             f"labels: deck = within {DECK_TOL} ft of bridge-deck lidar, ground = within {GROUND_TOL} ft of ground lidar", ""]
    lines += table("by recorded elevation", band, ["10-15 ft", "15-20 ft", "over 20 ft"]) + [""]
    lines += table("by type", dotd, ["DOTD types", "other types"]) + [""]
    if deck_off:
        lines += [f"deck matches, recorded minus deck: median {np.median(deck_off):+.2f} ft, "
                  f"p05 {np.percentile(deck_off, 5):+.2f}, p95 {np.percentile(deck_off, 95):+.2f}", ""]
    nei = [r for r in rows if r[9] == "neither"]
    lines += [f"neither: {len(nei)}  (no deck points within 5 ft: {sum(1 for r in nei if r[7] is None)}, "
              f"no ground points: {sum(1 for r in nei if r[5] is None)})"]
    top = collections.Counter(r[2] for r in rows if r[4] > 20 and r[9] == "deck").most_common(12)
    lines += ["", "over 20 ft and deck, by street (top 12):"] + [f"  {str(s):<36} {n:>4}" for s, n in top]
    text = "\n".join(lines)
    with open(os.path.join(args.out, "summary.txt"), "w") as f:
        f.write(text + "\n")
    print("\n" + text)


if __name__ == "__main__":
    main()
