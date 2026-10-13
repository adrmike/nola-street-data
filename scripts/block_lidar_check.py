#!/usr/bin/env python3
"""
block_lidar_check.py -- what can the public 2021 QL1 lidar tell us about one patch of streets?

For a small bounding box in New Orleans it:
  1. pulls manholes, catch basins and curb lines (Edge of Pavement) from City GIS,
  2. streams ground (class 2) and bridge-deck (class 17) points from the USGS EPT point cloud
     LA_2021GNO_1_C22 via PDAL,
  3. runs five checks:
       A. manhole rim (RimEl_Ft) vs lidar ground at the rim        -> datum + record accuracy
       B. catch basin "Elevation" vs lidar ground at the grate      -> same, for inlets
       C. gutter profiles along the curb lines                      -> noise vs. signal (grade)
       D. do inlets sit at low points of the gutter profile?        -> can lidar resolve drainage?
          compared against random curb stations as a control
       E. inlet distance to the mapped curb line, near-duplicate pairs -> location plausibility

Requirements: Python 3.9+, numpy, and the PDAL command-line tool on PATH
  macOS:  brew install pdal          conda:  conda install -c conda-forge pdal

Usage:
  python3 scripts/block_lidar_check.py                          # default Mid-City patch
  python3 scripts/block_lidar_check.py --bbox -90.0985,29.9620,-90.0945,29.9655
  python3 scripts/block_lidar_check.py --selftest               # synthetic street, no network

Outputs go to --out (default ./lidar_out/, or ./lidar_out_selftest/ with --selftest):
  summary.txt, checks.csv, profiles.csv, inlet_test.csv, inlet_locations.csv,
  and for real patches ground.csv (large; never commit) + ground.csv.pipeline.json
"""
import argparse
import collections
import csv
import json
import math
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

import numpy as np

DRAIN = "https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Drainage/MapServer"
BASEMAP = "https://maps.nola.gov/server/rest/services/Basemap/Vector_Basemap/FeatureServer"
EPT = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/LA_2021GNO_1_C22/ept.json"
SR = 3452                      # NAD83 / Louisiana South (ftUS) -- the City's native CRS (WKID 102682)
M2FT = 3.280833333             # metres -> US survey feet
DEFAULT_BBOX = (-90.0985, 29.9620, -90.0945, 29.9655)   # lon/lat, ~390 m square in Mid-City

# analysis parameters (feet)
R_POINT = 2.5        # radius for "ground at this point" (~0.75 m)
STEP = 3.0           # gutter profile station spacing (~1 m)
R_STATION = 2.0      # radius around each curb station (~0.6 m)
Q_STATION = 25       # low percentile at a curb station, biases toward the gutter not the sidewalk
SNAP = 5.0           # inlet must be within this distance of a mapped curb line
AT_WIN = 3.0         # "at the inlet" window along the curb
AROUND = (15.0, 40.0)  # "around the inlet" window along the curb
CONTROL_CLEAR = 50.0   # control stations at least this far from any inlet
MIN_PTS = 5


# --------------------------------------------------------------------------- network helpers
def http_json(url, params=None, timeout=120):
    full = url + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(full, headers={"User-Agent": "block-lidar-check/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def arcgis_features(layer_url, bbox_ll, out_fields, in_sr=4326):
    """All features intersecting a bbox (lon/lat unless in_sr says otherwise), geometry returned in state plane feet."""
    out, off, page = [], 0, 1000
    while True:
        res = http_json(f"{layer_url}/query", {
            "where": "1=1",
            "geometry": ",".join(str(v) for v in bbox_ll),
            "geometryType": "esriGeometryEnvelope",
            "inSR": in_sr,
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": out_fields,
            "returnGeometry": "true",
            "outSR": SR,
            "orderByFields": "OBJECTID",
            "resultOffset": off,
            "resultRecordCount": page,
            "f": "json",
        })
        if "error" in res:
            raise RuntimeError(f"{layer_url}: {res['error']}")
        feats = res.get("features", [])
        out.extend(feats)
        if len(feats) < page and not res.get("exceededTransferLimit"):
            return out
        off += len(feats)


def find_curb_layer():
    """Prefer a polyline Edge of Pavement / curb layer; fall back to the polygon layer."""
    info = http_json(BASEMAP, {"f": "json"})
    layers = info.get("layers", [])
    best = None
    for lyr in layers:
        name = lyr.get("name", "").lower()
        if "edge" in name or "curb" in name:
            gt = lyr.get("geometryType", "")
            if gt == "esriGeometryPolyline":
                return lyr["id"], lyr["name"], gt
            best = best or (lyr["id"], lyr["name"], gt)
    if best:
        return best
    return 2, "EdgeOfPavementPolygon (assumed)", "esriGeometryPolygon"


# --------------------------------------------------------------------------- lidar
def ll_to_3857(lon, lat):
    r = 6378137.0
    x = r * math.radians(lon)
    y = r * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    return x, y


def fetch_ground(bbox_ll, out_csv, margin_m=30):
    if not shutil.which("pdal"):
        sys.exit("PDAL not found. Install it (brew install pdal, or conda install -c conda-forge pdal) and retry.")
    ept = http_json(EPT)
    print(f"  EPT srs: {json.dumps(ept.get('srs', {}))[:200]}")
    x0, y0 = ll_to_3857(bbox_ll[0], bbox_ll[1])
    x1, y1 = ll_to_3857(bbox_ll[2], bbox_ll[3])
    bounds = f"([{x0 - margin_m}, {x1 + margin_m}], [{y0 - margin_m}, {y1 + margin_m}])"
    pipeline = {"pipeline": [
        {"type": "readers.ept", "filename": EPT, "bounds": bounds},
        {"type": "filters.range", "limits": "Classification[2:2],Classification[17:17]"},
        {"type": "filters.reprojection", "out_srs": f"EPSG:{SR}"},
        {"type": "writers.text", "format": "csv", "order": "X,Y,Z,Classification",
         "keep_unspecified": False, "precision": 3, "filename": out_csv},
    ]}
    pfile = out_csv + ".pipeline.json"
    with open(pfile, "w") as f:
        json.dump(pipeline, f, indent=2)
    print(f"  streaming ground + bridge deck points (PDAL pipeline saved to {pfile}) ...")
    subprocess.run(["pdal", "pipeline", pfile], check=True)


def load_ground(path):
    """Ground (class 2) and bridge-deck (class 17) points, Z in ft. Older 3-column files are all ground."""
    pts = np.loadtxt(path, delimiter=",", skiprows=1, dtype=float, ndmin=2)
    pts[:, 2] *= M2FT            # horizontal reprojection leaves Z in metres
    if pts.shape[1] < 4:
        return pts, np.empty((0, 3))
    return pts[pts[:, 3] == 2, :3], pts[pts[:, 3] == 17, :3]


# --------------------------------------------------------------------------- spatial index
class Grid:
    def __init__(self, xyz, cell=3.0):
        self.cell = cell
        self.xyz = xyz
        ix = np.floor(xyz[:, 0] / cell).astype(np.int64)
        iy = np.floor(xyz[:, 1] / cell).astype(np.int64)
        order = np.lexsort((iy, ix))
        self.xyz = xyz[order]
        ix, iy = ix[order], iy[order]
        keys = ix * 10_000_000 + iy
        uniq, start = np.unique(keys, return_index=True)
        end = np.append(start[1:], len(keys))
        self.index = {int(k): (int(s), int(e)) for k, s, e in zip(uniq, start, end)}

    def z_near(self, x, y, r):
        c = self.cell
        zs = []
        for gx in range(int(math.floor((x - r) / c)), int(math.floor((x + r) / c)) + 1):
            for gy in range(int(math.floor((y - r) / c)), int(math.floor((y + r) / c)) + 1):
                se = self.index.get(gx * 10_000_000 + gy)
                if se:
                    blk = self.xyz[se[0]:se[1]]
                    d2 = (blk[:, 0] - x) ** 2 + (blk[:, 1] - y) ** 2
                    zs.append(blk[d2 <= r * r, 2])
        return np.concatenate(zs) if zs else np.empty(0)


# --------------------------------------------------------------------------- checks
def robust_sd(a):
    a = np.asarray(a, float)
    a = a[~np.isnan(a)]
    return float(1.4826 * np.median(np.abs(a - np.median(a)))) if len(a) else float("nan")


def point_checks(grid, feats, field, label, rows):
    diffs = []
    for f in feats:
        val = f["attributes"].get(field)
        g = f.get("geometry") or {}
        if val in (None, 0) or "x" not in g:
            continue
        z = grid.z_near(g["x"], g["y"], R_POINT)
        if len(z) < MIN_PTS:
            continue
        lid = float(np.median(z))
        d = lid - float(val)
        diffs.append(d)
        rows.append([label, f["attributes"]["OBJECTID"], val, round(lid, 3), round(d, 3), len(z),
                     f["attributes"].get("Street")])
    return np.array(diffs)


def curb_paths(feats, extent, pad=10.0):
    """Polyline paths or polygon rings, clipped to vertex pairs that touch the lidar extent."""
    xmin, ymin, xmax, ymax = extent[0] + pad, extent[1] + pad, extent[2] - pad, extent[3] - pad
    paths = []
    for f in feats:
        g = f.get("geometry") or {}
        for part in g.get("paths", []) + g.get("rings", []):
            cur = []
            for (ax, ay), (bx, by) in zip(part[:-1], part[1:]):
                inside = (min(ax, bx) <= xmax and max(ax, bx) >= xmin and
                          min(ay, by) <= ymax and max(ay, by) >= ymin)
                if inside:
                    if not cur:
                        cur.append((ax, ay))
                    cur.append((bx, by))
                elif cur:
                    paths.append(cur)
                    cur = []
            if len(cur) > 1:
                paths.append(cur)
    return paths


def densify(path, step):
    xs, ys, ss = [], [], []
    s_total = 0.0
    for (ax, ay), (bx, by) in zip(path[:-1], path[1:]):
        seg = math.hypot(bx - ax, by - ay)
        if seg == 0:
            continue
        n = max(1, int(seg // step))
        for k in range(n):
            t = k / n
            xs.append(ax + t * (bx - ax))
            ys.append(ay + t * (by - ay))
            ss.append(s_total + t * seg)
        s_total += seg
    xs.append(path[-1][0]); ys.append(path[-1][1]); ss.append(s_total)
    return np.array(xs), np.array(ys), np.array(ss)


def build_profiles(grid, paths, extent, pad=10.0):
    profs = []
    for pid, path in enumerate(paths):
        x, y, s = densify(path, STEP)
        keep = (x > extent[0] + pad) & (x < extent[2] - pad) & (y > extent[1] + pad) & (y < extent[3] - pad)
        z = np.full(len(x), np.nan)
        for i in np.nonzero(keep)[0]:
            pts = grid.z_near(x[i], y[i], R_STATION)
            if len(pts) >= MIN_PTS:
                z[i] = np.percentile(pts, Q_STATION)
        if np.count_nonzero(~np.isnan(z)) >= 10:
            profs.append({"id": pid, "x": x, "y": y, "s": s, "z": z})
    return profs


def profile_noise_and_grade(profs):
    resid, grades = [], []
    for p in profs:
        s, z = p["s"], p["z"]
        for i in range(len(s)):
            if np.isnan(z[i]):
                continue
            w = np.abs(s - s[i]) <= 15
            m = np.nanmedian(z[w])
            resid.append(z[i] - m)
            j = np.nonzero((s >= s[i] + 30) & (s <= s[i] + 33))[0]
            if len(j) and not np.isnan(z[j[0]]):
                grades.append(abs(z[j[0]] - z[i]) / (s[j[0]] - s[i]) * 100)
    return robust_sd(resid), (float(np.median(grades)) if grades else float("nan")), len(resid)


def depression(p, i):
    s, z = p["s"], p["z"]
    d = np.abs(s - s[i])
    at = z[d <= AT_WIN]
    around = z[(d >= AROUND[0]) & (d <= AROUND[1])]
    at, around = at[~np.isnan(at)], around[~np.isnan(around)]
    if len(at) == 0 or len(around) < 3:
        return None
    return float(np.median(around) - np.median(at))


def inlet_test(profs, basins, rows, rng):
    if not profs:
        return np.array([]), np.array([])
    allx = np.concatenate([p["x"] for p in profs])
    ally = np.concatenate([p["y"] for p in profs])
    owner = np.concatenate([np.full(len(p["x"]), k) for k, p in enumerate(profs)])
    local = np.concatenate([np.arange(len(p["x"])) for p in profs])
    bxy = np.array([[b["geometry"]["x"], b["geometry"]["y"]] for b in basins
                    if b.get("geometry") and "x" in b["geometry"]]) if basins else np.empty((0, 2))

    inlet = []
    for b in bxy:
        d = np.hypot(allx - b[0], ally - b[1])
        k = int(np.argmin(d))
        if d[k] > SNAP:
            continue
        dep = depression(profs[owner[k]], local[k])
        if dep is not None:
            inlet.append(dep)
            rows.append(["inlet", round(b[0], 1), round(b[1], 1), round(dep, 3)])

    if len(bxy):
        dmin = np.min(np.hypot(allx[:, None] - bxy[None, :, 0], ally[:, None] - bxy[None, :, 1]), axis=1)
        cand = np.nonzero(dmin >= CONTROL_CLEAR)[0]
    else:
        cand = np.arange(len(allx))
    ctrl = []
    for k in rng.permutation(cand)[:max(3 * len(inlet), 60)]:
        dep = depression(profs[owner[k]], local[k])
        if dep is not None:
            ctrl.append(dep)
            rows.append(["control", round(allx[k], 1), round(ally[k], 1), round(dep, 3)])
    return np.array(inlet), np.array(ctrl)


def summarize(name, a):
    if len(a) == 0:
        return f"{name}: no samples"
    return (f"{name}: n={len(a)}  median {np.median(a):+.2f} ft  robust sd {robust_sd(a):.2f} ft  "
            f"| share > 0: {np.mean(a > 0):.0%}")


def location_check(basins, paths, extent, outdir, bad=frozenset(), deck=None, pad=10.0):
    """E. Are inlets where inlets should be? Curb inlets sit at the gutter, i.e. on the curb line.
    Distance to the nearest mapped curb line is a plausibility test, not ground truth: the curb
    lines are from 2013 imagery, and drop inlets in medians or mid-block are legitimately off-curb.
    `bad` holds OBJECTIDs whose Elevation is >5 ft off lidar (check B), to cross-reference by type.
    `deck` is a Grid of bridge-deck (class 17) points; inlets with deck points within 10 ft are flagged."""
    pts = [(b["attributes"].get("OBJECTID"), b["attributes"].get("CatchBasinType"), b["geometry"]["x"], b["geometry"]["y"])
           for b in basins if b.get("geometry") and "x" in b["geometry"]]
    pts = [p for p in pts if extent[0] + pad < p[2] < extent[2] - pad and extent[1] + pad < p[3] < extent[3] - pad]
    out = ["E. inlet locations vs mapped curb lines (plausibility, not ground truth):"]
    if not pts:
        return out + ["  no inlets inside the lidar extent"]
    dens = [densify(p, 1.0) for p in paths]
    cx = np.concatenate([d[0] for d in dens]) if dens else np.empty(0)
    cy = np.concatenate([d[1] for d in dens]) if dens else np.empty(0)
    rows, dists, under = [], [], []
    for oid, typ, x, y in pts:
        d = float(np.min(np.hypot(cx - x, cy - y))) if len(cx) else float("nan")
        u = bool(deck is not None and len(deck.z_near(x, y, 10.0)))
        dists.append(d)
        under.append(u)
        rows.append([oid, typ, round(x, 1), round(y, 1), round(d, 1), int(oid in bad), int(u)])
    dists, under = np.array(dists), np.array(under)
    xy = np.array([[p[2], p[3]] for p in pts])
    pair = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
    iu = np.triu_indices(len(xy), 1)
    dupes = int(np.sum(pair[iu] < 3.0))
    with open(os.path.join(outdir, "inlet_locations.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["objectid", "type", "x", "y", "dist_to_curb_ft", "elev_off_5ft", "deck_within_10ft"])
        w.writerows(rows)
    ok = dists[~np.isnan(dists)]
    far = dists > 10
    out += [f"  inlets: {len(pts)}  median distance to curb line: {np.median(ok):.1f} ft",
            f"  within 3 ft: {np.mean(ok <= 3):.0%}  | 3-10 ft: {np.mean((ok > 3) & (ok <= 10)):.0%}  | over 10 ft: {np.mean(ok > 10):.0%}",
            f"  inlet pairs closer than 3 ft (likely duplicates): {dupes}",
            f"  bridge deck within 10 ft: {under.sum()} inlets, {(under & far).sum()} of the {far.sum()} over 10 ft from a curb line",
            "  by type (n, median ft to curb line, n over 10 ft, n with Elevation >5 ft off lidar, n with deck within 10 ft):"]
    types = np.array(["(null)" if p[1] is None else p[1] for p in pts], dtype=object)
    isbad = np.array([p[0] in bad for p in pts])
    for t in sorted(set(types), key=lambda t: -np.sum(types == t)):
        m = types == t
        out.append(f"    {t:<30} {m.sum():>4}  {np.nanmedian(dists[m]):6.1f}  {np.sum(dists[m] > 10):>4}  "
                   f"{isbad[m].sum():>4}  {under[m].sum():>4}")
    return out


# --------------------------------------------------------------------------- driver
def analyse(pts, manholes, basins, curb_feats, outdir, rng, deck_pts=None):
    os.makedirs(outdir, exist_ok=True)
    grid = Grid(pts)
    deck = Grid(deck_pts) if deck_pts is not None and len(deck_pts) else None
    extent = (pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max())
    lines = [f"ground points: {len(pts):,}  over {(extent[2]-extent[0]):.0f} x {(extent[3]-extent[1]):.0f} ft",
             f"bridge deck points: {0 if deck_pts is None else len(deck_pts):,}",
             f"manholes: {len(manholes)}  catch basins: {len(basins)}  curb features: {len(curb_feats)}", ""]

    rows = []
    a = point_checks(grid, manholes, "RimEl_Ft", "manhole_rim", rows)
    b = point_checks(grid, basins, "Elevation", "catch_basin", rows)
    cb_rows = [r for r in rows if r[0] == "catch_basin"]
    inv = [r for r in cb_rows if 2.5 <= r[4] <= 7]
    on_street = collections.Counter(r[6] for r in cb_rows)
    by_street = collections.Counter(r[6] for r in inv)
    lines += ["A/B. recorded vs lidar ground (lidar minus recorded):",
              "  " + summarize("manhole rims ", a),
              "  " + summarize("catch basins ", b[np.abs(b) < 5] if len(b) else b),
              f"  catch basins off by >5 ft (bad records): {int(np.sum(np.abs(b) >= 5)) if len(b) else 0}",
              f"  catch basins 2.5-7 ft below lidar (invert-like): {len(inv)}"
              + ("  by street (invert-like / checked): " + ", ".join(f"{s} {n}/{on_street[s]}" for s, n in by_street.most_common())
                 if inv else ""), ""]
    with open(os.path.join(outdir, "checks.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["layer", "objectid", "recorded_ft", "lidar_ft", "lidar_minus_recorded", "n_pts", "street"])
        w.writerows(rows)

    paths = curb_paths(curb_feats, extent)
    profs = build_profiles(grid, paths, extent)
    noise, grade, nst = profile_noise_and_grade(profs)
    lines += ["C. gutter profiles along mapped curb lines:",
              f"  profiles: {len(profs)}  stations with data: {nst}",
              f"  station noise (robust sd about a 30 ft running median): {noise:.3f} ft",
              f"  typical along-curb grade over 30 ft: {grade:.2f}%  (= {grade*0.3:.2f} ft of fall per 30 ft)", ""]
    with open(os.path.join(outdir, "profiles.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["profile", "s_ft", "x", "y", "z_low_ft"])
        for p in profs:
            for i in range(len(p["s"])):
                if not np.isnan(p["z"][i]):
                    w.writerow([p["id"], round(p["s"][i], 1), round(p["x"][i], 1), round(p["y"][i], 1), round(p["z"][i], 3)])

    rows2 = []
    inl, ctl = inlet_test(profs, basins, rows2, rng)
    lines += ["D. are inlets at low points? (median of 15-40 ft either side minus at-inlet; >0 = inlet is low)",
              "  " + summarize("inlets  ", inl),
              "  " + summarize("control ", ctl)]
    if len(inl) and len(ctl):
        gap = np.median(inl) - np.median(ctl)
        lines.append(f"  inlet minus control median: {gap:+.2f} ft")
    with open(os.path.join(outdir, "inlet_test.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["kind", "x", "y", "depression_ft"]); w.writerows(rows2)

    lines += [""] + location_check(basins, paths, extent, outdir,
                                   {r[1] for r in rows if r[0] == "catch_basin" and abs(r[4]) >= 5}, deck)

    text = "\n".join(lines)
    with open(os.path.join(outdir, "summary.txt"), "w") as f:
        f.write(text + "\n")
    print("\n" + text)


def synthetic(rng):
    """A 600 ft street: crowned, curbed, gutters falling to inlets every 150 ft, noisy points."""
    n = 110000
    x = rng.uniform(-20, 620, n); y = rng.uniform(-25, 55, n)
    gutter_low = np.array([75, 225, 375, 525])
    dist_inlet = np.min(np.abs(x[:, None] - gutter_low[None, :]), axis=1)
    gutter = -3.0 + 0.002 * dist_inlet          # 0.2% grade up from each inlet
    across = np.minimum(y, 30 - y)               # 0 at gutters, 15 at crown
    z = np.where((y >= 0) & (y <= 30), gutter + 0.02 * across, gutter + 0.5)   # 2% cross slope, 6" curb
    z += rng.normal(0, 0.10, n)                  # ~3 cm point noise
    pts = np.column_stack([x, y, z])
    curb = [{"geometry": {"paths": [[[-20, 0], [620, 0]], [[-20, 30], [620, 30]]]}}]
    basins = [{"attributes": {"OBJECTID": i, "Elevation": -3.0}, "geometry": {"x": float(gx), "y": float(gy)}}
              for i, (gx, gy) in enumerate([(g, yy) for g in gutter_low for yy in (0.5, 29.5)])]
    manholes = [{"attributes": {"OBJECTID": 100 + i, "RimEl_Ft": float(-3.0 + 0.002 * 75 + 0.3)},
                 "geometry": {"x": float(mx), "y": 15.0}} for i, mx in enumerate([150, 450])]
    return pts, manholes, basins, curb


def center_from_street(street, neighborhood=None):
    """Median location of the City's catch basins on a street (optionally within one neighborhood)."""
    q = lambda s: s.replace("'", "''")
    where = f"Street = '{q(street)}'" + (f" AND Neighborhood = '{q(neighborhood.upper())}'" if neighborhood else "")
    feats, off = [], 0
    while True:
        res = http_json(f"{DRAIN}/0/query", {"where": where, "outFields": "OBJECTID", "returnGeometry": "true",
                                             "outSR": 4326, "orderByFields": "OBJECTID", "resultOffset": off,
                                             "resultRecordCount": 1000, "f": "json"})
        page = res.get("features", [])
        feats += page
        if len(page) < 1000:
            break
        off += len(page)
    pts = [(f["geometry"]["y"], f["geometry"]["x"]) for f in feats if f.get("geometry")]
    if not pts:
        res = http_json(f"{DRAIN}/0/query", {"where": f"Street = '{q(street)}'", "outFields": "Neighborhood",
                                             "returnDistinctValues": "true", "returnGeometry": "false", "f": "json"})
        hoods = sorted({f["attributes"]["Neighborhood"] for f in res.get("features", []) if f["attributes"].get("Neighborhood")})
        hint = ("neighborhoods on that street: " + "; ".join(hoods)) if hoods else "no catch basins carry that exact street name"
        sys.exit(f"No catch basins match {where!r}. {hint}")
    lats, lons = zip(*pts)
    return float(np.median(lats)), float(np.median(lons))


def bbox_from_center(lat, lon, size_m):
    half = size_m / 2
    dlat = half / 111_320
    dlon = half / (111_320 * math.cos(math.radians(lat)))
    return (round(lon - dlon, 6), round(lat - dlat, 6), round(lon + dlon, 6), round(lat + dlat, 6))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bbox", help="minlon,minlat,maxlon,maxlat (keep it under ~500 m on a side)")
    ap.add_argument("--center", help="lat,lon as copied from a map right-click; builds a square bbox")
    ap.add_argument("--street", help="centre the box on City catch basins along this street, e.g. 'South Claiborne Avenue'")
    ap.add_argument("--neighborhood", help="with --street: limit to one neighborhood, e.g. 'TULANE - GRAVIER'")
    ap.add_argument("--size", type=float, default=400, help="side of the box in metres for --center/--street (default 400)")
    ap.add_argument("--out", help="output directory (default lidar_out, or lidar_out_selftest with --selftest)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--reuse", action="store_true", help="reuse <out>/ground.csv instead of re-streaming")
    args = ap.parse_args()
    args.out = args.out or ("lidar_out_selftest" if args.selftest else "lidar_out")
    rng = np.random.default_rng(7)

    if args.selftest:
        pts, mh, cb, curb = synthetic(rng)
        analyse(pts, mh, cb, curb, args.out, rng)
        return

    if args.street:
        lat, lon = center_from_street(args.street, args.neighborhood)
        print(f"centre from City catch basins on {args.street}: {lat:.6f},{lon:.6f}")
        bbox = bbox_from_center(lat, lon, args.size)
    elif args.center:
        try:
            lat, lon = (float(v) for v in args.center.split(","))
        except ValueError:
            sys.exit("--center needs real numbers, e.g. --center 29.9637,-90.0965 (right-click a spot in Google Maps to copy them)")
        bbox = bbox_from_center(lat, lon, args.size)
    elif args.bbox:
        bbox = tuple(float(v) for v in args.bbox.split(","))
    else:
        bbox = DEFAULT_BBOX
    os.makedirs(args.out, exist_ok=True)
    print(f"bbox (lon/lat): {bbox}")
    print("City GIS ...")
    manholes = arcgis_features(f"{DRAIN}/1", bbox, "OBJECTID,RimEl_Ft")
    basins = arcgis_features(f"{DRAIN}/0", bbox, "OBJECTID,Elevation,CatchBasinType,Street")
    lid, lname, gtype = find_curb_layer()
    print(f"  curb layer: {lid} {lname} ({gtype})")
    curb = arcgis_features(f"{BASEMAP}/{lid}", bbox, "OBJECTID")
    print(f"  {len(manholes)} manholes, {len(basins)} catch basins, {len(curb)} curb features")

    gpath = os.path.join(args.out, "ground.csv")
    if not (args.reuse and os.path.exists(gpath)):
        print("USGS 3DEP LA_2021GNO_1_C22 ...")
        fetch_ground(bbox, gpath)
    pts, deck_pts = load_ground(gpath)
    analyse(pts, manholes, basins, curb, args.out, rng, deck_pts)


if __name__ == "__main__":
    main()
