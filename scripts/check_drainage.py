#!/usr/bin/env python3
"""
Sanity-check New Orleans drainage elevations against USGS 3DEP lidar ground.

Control:  manhole RimEl_Ft vs lidar ground  -> should be ~0 if same vertical datum (NAVD88)
Test:     catch basin "InvertElevation" vs lidar ground -> positive offset (~3-6 ft) means
          real inverts; ~0 means they're rims/ground mislabeled; a big constant offset in
          BOTH layers means a different datum.

Stdlib only. Usage:  python3 scripts/check_drainage.py [samples_per_layer] [--tail] [--seed N]
"""
import argparse
import json
import random
import statistics
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Drainage/MapServer"
EPQS = "https://epqs.nationalmap.gov/v1/json"


def get(url, params, timeout=30):
    full = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(full, headers={"User-Agent": "nola-street-data/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def count(layer, where):
    return get(f"{BASE}/{layer}/query", {"where": where, "returnCountOnly": "true", "f": "json"})["count"]


def sample(layer, where, fields, n):
    total = count(layer, where)
    out = []
    for off in random.sample(range(total), min(n, total)):
        res = get(f"{BASE}/{layer}/query", {
            "where": where,
            "outFields": fields,
            "orderByFields": "OBJECTID",
            "resultOffset": off,
            "resultRecordCount": 1,
            "returnGeometry": "true",
            "outSR": 4326,
            "f": "json",
        })
        if res.get("features"):
            out.append(res["features"][0])
        time.sleep(0.1)
    return out


def ground_ft(lon, lat):
    """EPQS ground (ft) plus the source raster's acquisition date and resolution (m)."""
    try:
        res = get(EPQS, {"x": lon, "y": lat, "wkid": 4326, "units": "Feet", "includeDate": "true"})
        v = float(res.get("value"))
        src = f"{(res.get('attributes') or {}).get('AcquisitionDate')} @{res.get('resolution')}m"
        return (None, None) if v < -1000 else (v, src)
    except Exception:
        return None, None


def run(label, layer, where, field, n):
    print(f"\n== {label} (n={n}) ==")
    diffs, sources = [], {}
    for f in sample(layer, where, f"OBJECTID,{field}", n):
        val = f["attributes"][field]
        lon, lat = f["geometry"]["x"], f["geometry"]["y"]
        g, src = ground_ft(lon, lat)
        if g is None:
            continue
        d = g - val
        diffs.append(d)
        sources[src] = sources.get(src, 0) + 1
        print(f"  {f['attributes']['OBJECTID']:>8}  value={val:7.2f}  lidar_ground={g:7.2f}  ground-value={d:6.2f}  src={src}")
        time.sleep(0.2)
    if len(diffs) >= 2:
        print(f"  -> median {statistics.median(diffs):.2f} ft | mean {statistics.mean(diffs):.2f} | "
              f"sd {statistics.stdev(diffs):.2f} | n={len(diffs)}")
        print(f"  -> EPQS sources: {sources}")
    return diffs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="?", type=int, default=40, help="samples per layer (default 40)")
    ap.add_argument("--tail", action="store_true", help="sample only catch basins with Elevation > 20 ft")
    ap.add_argument("--seed", type=int, help="fix the sample; same seed + same layer counts = same records")
    args = ap.parse_args()
    N = args.n
    random.seed(args.seed)
    if args.tail:
        # Datum test for the >+20 ft tail: a legacy local datum shows up as a CONSTANT
        # negative ground-value (e.g. ~ -20); data-entry junk shows up as scatter.
        run("TAIL: catch basins above +20 ft", 0, "Elevation > 20", "Elevation", N)
        sys.exit(0)
    cb_where = "Elevation IS NOT NULL AND Elevation <> 0"
    print("Catch basin outliers:",
          "above +20 ft:", count(0, "Elevation > 20"),
          "| below -25 ft:", count(0, "Elevation < -25"))
    run("CONTROL: manhole rims", 1, "RimEl_Ft IS NOT NULL AND RimEl_Ft <> 0", "RimEl_Ft", N)
    run("TEST: catch basin 'invert'", 0, cb_where + " AND Elevation BETWEEN -25 AND 20", "Elevation", N)
