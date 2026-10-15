#!/usr/bin/env python3
"""
Are the City's drain lines (OpenGov_Drainage/2) drawn pipe alignments, or schematic node-to-node links?

For each area, takes only lines fully inside it (so no line is cut at the edge) and measures:
  - vertex count per line (2 = straight segment),
  - distance from each line end to the nearest manhole (layer 1) or catch basin (layer 0),
  - attribute LENGTH divided by the drawn length.
Areas are either one box (--center/--size) or --tiles random 250 m tiles (seeded) among tiles
holding at least 5 manholes, the same candidate set as rim_map.py.

Stdlib only. Usage:
  python3 scripts/drain_lines_check.py --center 29.96375,-90.0965 --size 914 --out results/drain_lines/mid_city
  python3 scripts/drain_lines_check.py --tiles 40 --seed 1 --out results/drain_lines/tiles
"""
import argparse
import collections
import csv
import math
import os
import random
import statistics

from check_drainage import BASE, get

SR = 3452
TILE = 250.0
R = 6378137.0


def query(layer, bbox, rel, fields):
    out, off = [], 0
    while True:
        res = get(f"{BASE}/{layer}/query", {
            "where": "1=1", "geometry": ",".join(str(v) for v in bbox), "geometryType": "esriGeometryEnvelope",
            "inSR": 4326, "spatialRel": rel, "outFields": fields, "returnGeometry": "true", "outSR": SR,
            "orderByFields": "OBJECTID", "resultOffset": off, "resultRecordCount": 2000, "f": "json"}, timeout=120)
        if "error" in res:
            raise RuntimeError(res["error"])
        page = res.get("features", [])
        out += page
        if len(page) < 2000 and not res.get("exceededTransferLimit"):
            return out
        off += len(page)


def bbox_from_center(lat, lon, size_m):
    half = size_m / 2
    dlat = half / 111_320
    dlon = half / (111_320 * math.cos(math.radians(lat)))
    return (lon - dlon, lat - dlat, lon + dlon, lat + dlat)


def merc_to_ll(x, y):
    return math.degrees(x / R), math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2)


def random_tiles(n, seed):
    counts = collections.Counter()
    off = 0
    while True:
        res = get(f"{BASE}/1/query", {"where": "1=1", "outFields": "OBJECTID", "returnGeometry": "true",
                                      "outSR": 4326, "orderByFields": "OBJECTID", "resultOffset": off,
                                      "resultRecordCount": 2000, "f": "json"}, timeout=120)
        page = res.get("features", [])
        for f in page:
            g = f.get("geometry")
            if g:
                x = R * math.radians(g["x"])
                y = R * math.log(math.tan(math.pi / 4 + math.radians(g["y"]) / 2))
                counts[(int(x // TILE), int(y // TILE))] += 1
        if len(page) < 2000:
            break
        off += len(page)
    cand = sorted(k for k, c in counts.items() if c >= 5)
    pick = random.Random(seed).sample(cand, min(n, len(cand)))
    boxes = []
    for tx, ty in pick:
        lon0, lat0 = merc_to_ll(tx * TILE, ty * TILE)
        lon1, lat1 = merc_to_ll((tx + 1) * TILE, (ty + 1) * TILE)
        boxes.append((f"{tx}_{ty}", (lon0, lat0, lon1, lat1)))
    return boxes, len(cand)


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def check(name, bbox, rows):
    lines = query(2, bbox, "esriSpatialRelContains", "OBJECTID,PROFILE,HEIGHT,WIDTH,LENGTH")
    nodes = [("manhole", f) for f in query(1, bbox, "esriSpatialRelIntersects", "OBJECTID")]
    nodes += [("basin", f) for f in query(0, bbox, "esriSpatialRelIntersects", "OBJECTID")]
    pts = [(lyr, f["geometry"]["x"], f["geometry"]["y"]) for lyr, f in nodes if f.get("geometry")]
    segs = [(f["attributes"]["OBJECTID"], a, b) for f in lines
            for path in ((f.get("geometry") or {}).get("paths") or []) for a, b in zip(path[:-1], path[1:])]
    for f in lines:
        paths = (f.get("geometry") or {}).get("paths") or []
        if not paths:
            continue
        oid = f["attributes"]["OBJECTID"]
        verts = [p for path in paths for p in path]
        drawn = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for path in paths for a, b in zip(path[:-1], path[1:]))
        ends = []
        for x, y in (paths[0][0], paths[-1][-1]):
            if pts:
                lyr, d = min(((l, math.hypot(px - x, py - y)) for l, px, py in pts), key=lambda t: t[1])
            else:
                lyr, d = None, None
            other = min((seg_dist(x, y, a[0], a[1], b[0], b[1]) for o, a, b in segs if o != oid), default=None)
            ends.append((lyr, d, other))
        a = f["attributes"]
        L = a.get("LENGTH")
        rows.append([name, oid, a.get("PROFILE"), a.get("HEIGHT"), a.get("WIDTH"), len(paths), len(verts),
                     L, round(drawn, 2), round(L / drawn, 4) if L and drawn else None,
                     ends[0][0], None if ends[0][1] is None else round(ends[0][1], 2),
                     ends[1][0], None if ends[1][1] is None else round(ends[1][1], 2),
                     None if ends[0][2] is None else round(ends[0][2], 2),
                     None if ends[1][2] is None else round(ends[1][2], 2)])
    return len(lines), len(pts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--center", help="lat,lon")
    ap.add_argument("--size", type=float, default=914, help="box side in metres for --center (default 914 = 3000 ft)")
    ap.add_argument("--tiles", type=int)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    if args.tiles:
        boxes, ncand = random_tiles(args.tiles, args.seed)
        head = f"{len(boxes)} random 250 m tiles (seed {args.seed}) of {ncand} with >= 5 manholes"
    else:
        lat, lon = (float(v) for v in args.center.split(","))
        boxes = [("box", bbox_from_center(lat, lon, args.size))]
        head = f"box {args.size:.0f} m square centred {lat},{lon}"

    rows, nl, nn = [], 0, 0
    for name, bb in boxes:
        a, b = check(name, bb, rows)
        nl += a
        nn += b
    with open(os.path.join(args.out, "lines.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["area", "objectid", "profile", "height", "width", "parts", "vertices", "length_attr",
                    "drawn_ft", "length_ratio", "start_nearest", "start_dist_ft", "end_nearest", "end_dist_ft",
                    "start_to_other_line_ft", "end_to_other_line_ft"])
        w.writerows(rows)

    v = collections.Counter(r[6] for r in rows)
    ratio = [r[9] for r in rows if r[9] is not None]
    ends = [d for r in rows for d in (r[11], r[13]) if d is not None]
    loose = [(d, o) for r in rows for d, o in ((r[11], r[14]), (r[13], r[15])) if d is not None and d > 3]
    near = collections.Counter(l for r in rows for l in (r[10], r[12]) if l)
    prof = collections.Counter(r[2] for r in rows)
    n = len(rows)
    lines = [head,
             f"lines fully inside: {n}  (manholes + basins in the areas: {nn})", "",
             "vertices per line: " + ", ".join(f"{k}: {c}" for k, c in sorted(v.items())),
             f"  straight two-vertex, single-part lines: {sum(1 for r in rows if r[6] == 2 and r[5] == 1)} of {n}",
             f"  multi-part lines: {sum(1 for r in rows if r[5] > 1)}", "",
             f"line ends to nearest manhole or basin (ft): n={len(ends)}  median {statistics.median(ends):.2f}  "
             f"within 1 ft {sum(d <= 1 for d in ends) / len(ends):.0%}  within 3 ft {sum(d <= 3 for d in ends) / len(ends):.0%}  "
             f"over 10 ft {sum(d > 10 for d in ends) / len(ends):.0%}",
             f"  nearest is a manhole: {near['manhole']}, a basin: {near['basin']}",
             f"  ends more than 3 ft from any node: {len(loose)}; of those, on another drain line (within 1 ft): "
             f"{sum(1 for d, o in loose if o is not None and o <= 1)}",
             (lambda q: f"  neither: {len(q)} ({len(q) / len(ends):.0%} of ends); distance to nearest node "
                        f"median {statistics.median(q):.1f} ft, p25-p75 {q[len(q) // 4]:.1f}-{q[3 * len(q) // 4]:.1f} ft"
              if q else "  neither: 0")(sorted(d for d, o in loose if not (o is not None and o <= 1))), "",
             f"LENGTH / drawn length: n={len(ratio)}  median {statistics.median(ratio):.3f}  "
             f"within 0.99-1.01 {sum(0.99 <= x <= 1.01 for x in ratio) / len(ratio):.0%}", "",
             "PROFILE in these lines: " + ", ".join(f"{k}: {c}" for k, c in prof.most_common())]
    text = "\n".join(lines)
    with open(os.path.join(args.out, "summary.txt"), "w") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
