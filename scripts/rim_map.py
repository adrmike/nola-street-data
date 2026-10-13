#!/usr/bin/env python3
"""
Map the City's vertical offsets against the 2021 QL1 lidar across the city.

Samples --tiles random 250 m tiles (seeded) among tiles holding at least 5 City manholes. In each,
every manhole rim (OpenGov_Drainage/1 RimEl_Ft) and catch basin (OpenGov_Drainage/0 Elevation)
is compared with lidar ground (class 2). Basins on bridge decks (within 1 ft of class 17) and
records more than 5 ft off are left out of the medians. If rims and basins shift together by
area, that points at the reference surface or datum; if only one layer shifts, at its source.

Requirements: as block_lidar_check.py.
Usage:  python3 scripts/rim_map.py --tiles 120 --seed 1 --out results/rim_map
"""
import argparse
import collections
import csv
import math
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from block_lidar_check import DRAIN, arcgis_features, http_json, ll_to_3857, robust_sd
from deck_check import read_bounds, z_at

TILE = 250.0
R = 6378137.0


def merc_to_ll(x, y):
    return math.degrees(x / R), math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2)


def all_manholes():
    out, off = [], 0
    while True:
        res = http_json(f"{DRAIN}/1/query", {"where": "1=1", "outFields": "OBJECTID", "returnGeometry": "true",
                                             "outSR": 4326, "orderByFields": "OBJECTID", "resultOffset": off,
                                             "resultRecordCount": 2000, "f": "json"})
        page = res.get("features", [])
        out += [f["geometry"] for f in page if f.get("geometry")]
        if len(page) < 2000:
            return out
        off += len(page)


def tile(key, td):
    tx, ty = key
    lon0, lat0 = merc_to_ll(tx * TILE, ty * TILE)
    lon1, lat1 = merc_to_ll((tx + 1) * TILE, (ty + 1) * TILE)
    bbox = (lon0, lat0, lon1, lat1)
    mh = arcgis_features(f"{DRAIN}/1", bbox, "OBJECTID,RimEl_Ft,BASIN")
    cb = arcgis_features(f"{DRAIN}/0", bbox, "OBJECTID,Elevation,Neighborhood")
    ground, deck = read_bounds(f"([{tx * TILE - 15}, {(tx + 1) * TILE + 15}], [{ty * TILE - 15}, {(ty + 1) * TILE + 15}])",
                               os.path.join(td, f"{tx}_{ty}.csv"))
    rim, bas, recs = [], [], []
    for layer, feats, field in (("manhole", mh, "RimEl_Ft"), ("basin", cb, "Elevation")):
        for f in feats:
            v = f["attributes"].get(field)
            if v in (None, 0, -100):
                continue
            x, y = f["geometry"]["x"], f["geometry"]["y"]
            g, n = z_at(ground, x, y)
            if g is None:
                continue
            on_deck = False
            if layer == "basin":
                d, _ = z_at(deck, x, y)
                on_deck = d is not None and abs(d - v) <= 1.0
            off = g - v
            recs.append([layer, f["attributes"]["OBJECTID"], v, round(g, 2), round(off, 2), int(on_deck)])
            if not on_deck and abs(off) < 5:
                (rim if layer == "manhole" else bas).append(off)
    hood = collections.Counter(f["attributes"].get("Neighborhood") for f in cb).most_common(1)
    basin = collections.Counter(f["attributes"].get("BASIN") for f in mh).most_common(1)
    return dict(lon=(lon0 + lon1) / 2, lat=(lat0 + lat1) / 2, rim=rim, bas=bas, recs=recs,
                hood=hood[0][0] if hood else None, basin=basin[0][0] if basin else None)


def med(a):
    return round(float(np.median(a)), 2) if len(a) else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tiles", type=int, default=120)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--min-manholes", type=int, default=5)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="results/rim_map")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    counts = collections.Counter()
    for g in all_manholes():
        x, y = ll_to_3857(g["x"], g["y"])
        counts[(int(x // TILE), int(y // TILE))] += 1
    cand = sorted(k for k, n in counts.items() if n >= args.min_manholes)
    rng = np.random.default_rng(args.seed)
    pick = [cand[i] for i in rng.choice(len(cand), size=min(args.tiles, len(cand)), replace=False)]
    print(f"{len(cand)} candidate tiles, sampling {len(pick)}")

    with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(args.workers) as pool:
        res = list(pool.map(lambda k: tile(k, td), pick))

    with open(os.path.join(args.out, "tiles.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tile_x", "tile_y", "lon", "lat", "neighborhood", "basin", "n_rim", "rim_median_ft",
                    "n_basin", "basin_median_ft", "rim_minus_basin_ft"])
        for k, r in zip(pick, res):
            rm, bm = med(r["rim"]), med(r["bas"])
            w.writerow([k[0], k[1], round(r["lon"], 5), round(r["lat"], 5), r["hood"], r["basin"],
                        len(r["rim"]), rm, len(r["bas"]), bm,
                        None if rm is None or bm is None else round(rm - bm, 2)])
    with open(os.path.join(args.out, "records.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tile_x", "tile_y", "layer", "objectid", "recorded_ft", "lidar_ft", "lidar_minus_recorded", "on_deck"])
        for k, r in zip(pick, res):
            w.writerows([[k[0], k[1]] + rec for rec in r["recs"]])

    both = [(r, med(r["rim"]), med(r["bas"])) for r in res if len(r["rim"]) >= 3 and len(r["bas"]) >= 3]
    rm = np.array([b[1] for b in both]); bm = np.array([b[2] for b in both])
    east = np.array([b[0]["lon"] > -90.03 for b in both])   # east of the Industrial Canal, roughly
    allrim = [x for r in res for x in r["rim"]]; allbas = [x for r in res for x in r["bas"]]
    basrec = [rec for r in res for rec in r["recs"] if rec[0] == "basin"]
    inv = sum(1 for rec in basrec if 2.5 <= rec[4] <= 7 and not rec[5])
    lines = [f"{len(pick)} random 250 m tiles (seed {args.seed}) of {len(cand)} with >= {args.min_manholes} manholes",
             "offsets are lidar ground minus recorded, ft; bridge-deck basins and |offset| >= 5 ft excluded", "",
             f"all records: rims n={len(allrim)} median {np.median(allrim):+.2f} robust sd {robust_sd(allrim):.2f} | "
             f"basins n={len(allbas)} median {np.median(allbas):+.2f} robust sd {robust_sd(allbas):.2f}",
             f"basins with lidar ground: {len(basrec)}; on bridge deck: {sum(1 for rec in basrec if rec[5])}; "
             f"invert-like (2.5-7 ft below lidar, not on deck): {inv}",
             f"tiles with >= 3 of each: {len(both)}",
             f"  per-tile rim median:    median {np.median(rm):+.2f}  p10 {np.percentile(rm, 10):+.2f}  p90 {np.percentile(rm, 90):+.2f}",
             f"  per-tile basin median:  median {np.median(bm):+.2f}  p10 {np.percentile(bm, 10):+.2f}  p90 {np.percentile(bm, 90):+.2f}",
             f"  per-tile rim - basin:   median {np.median(rm - bm):+.2f}  p10 {np.percentile(rm - bm, 10):+.2f}  p90 {np.percentile(rm - bm, 90):+.2f}",
             f"  correlation of per-tile rim and basin medians: r = {np.corrcoef(rm, bm)[0, 1]:.2f}", ""]
    for label, m in (("west of lon -90.03", ~east), ("east of lon -90.03", east)):
        if m.sum():
            lines.append(f"  {label:<20} tiles {m.sum():>3}  rim {np.median(rm[m]):+.2f}  basin {np.median(bm[m]):+.2f}  "
                         f"rim-basin {np.median(rm[m] - bm[m]):+.2f}")
    hood = collections.defaultdict(list)
    for r, a, b in both:
        hood[r["hood"]].append((a, b))
    lines += ["", "by neighborhood (tiles with >= 3 of each; neighborhood = most common among the tile's basins):"]
    for h, v in sorted(hood.items(), key=lambda kv: -len(kv[1])):
        a = np.array(v)
        lines.append(f"  {str(h)[:30]:<30} tiles {len(v):>2}  rim {np.median(a[:, 0]):+.2f}  basin {np.median(a[:, 1]):+.2f}")
    text = "\n".join(lines)
    with open(os.path.join(args.out, "summary.txt"), "w") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
