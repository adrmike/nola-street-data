#!/usr/bin/env python3
"""
Compare the two public City catch basin layers record by record:
  OpenGov_Drainage/0       (Elevation, aliased InvertElevation)
  OpenGovAssets_Iris/0     (X, Y, Z, CMID, CMrecordedat, CMssurl -> streetsmart.cyclomedia.com)
Joined on GISID. Reports overlap, position differences, Z vs Elevation, the +20 ft tail in both,
and Cyclomedia field coverage.

Stdlib only. Usage:  python3 scripts/compare_iris.py > results/iris_vs_drainage.txt
Also writes results/iris_drainage_only.csv (records in Drainage/0 with no Iris/0 match).
"""
import collections
import csv
import datetime as dt
import math
import os
import statistics

from check_drainage import BASE, get

IRIS = "https://maps.nola.gov/server/rest/services/OpenGov/OpenGovAssets_Iris/MapServer"


def fetch_all(url, fields):
    out, off = [], 0
    while True:
        res = get(f"{url}/query", {"where": "1=1", "outFields": fields, "returnGeometry": "true",
                                   "outSR": 3452, "orderByFields": "OBJECTID", "resultOffset": off,
                                   "resultRecordCount": 2000, "f": "json"}, timeout=180)
        if "error" in res:
            raise RuntimeError(res["error"])
        page = res.get("features", [])
        out += page
        if len(page) < 2000 and not res.get("exceededTransferLimit"):
            return out
        off += len(page)


def pct(a, q):
    a = sorted(a)
    return a[min(len(a) - 1, int(q / 100 * len(a)))]


def describe(label, a):
    if not a:
        print(f"  {label:<46} n=0")
        return
    print(f"  {label:<46} n={len(a):>6,}  median {statistics.median(a):+.2f}  p05 {pct(a, 5):+.2f}  "
          f"p95 {pct(a, 95):+.2f}  max|.| {max(abs(x) for x in a):.2f}")


def valid(v):
    return v is not None and v != 0


if __name__ == "__main__":
    print(f"as of {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}")
    drn = fetch_all(f"{BASE}/0", "OBJECTID,GISID,Elevation,CatchBasinType")
    iri = fetch_all(f"{IRIS}/0", "OBJECTID,GISID,X,Y,Z,CMID,CMrecordedat,CBTYPE")
    print(f"records: Drainage/0 {len(drn):,}  Iris/0 {len(iri):,}")

    def by_gisid(feats):
        m = collections.defaultdict(list)
        for f in feats:
            m[f["attributes"].get("GISID")].append(f)
        return m

    d, i = by_gisid(drn), by_gisid(iri)
    for name, m in (("Drainage/0", d), ("Iris/0", i)):
        dup = sum(len(v) for k, v in m.items() if k and len(v) > 1)
        print(f"  {name:<12} GISID null/blank: {sum(len(v) for k, v in m.items() if not k):,}  "
              f"records sharing a GISID: {dup:,}")
    keys = [k for k in d if k and k in i and len(d[k]) == 1 and len(i[k]) == 1]
    print(f"  GISIDs unique in both and matched: {len(keys):,}")
    only_d = sorted((d[k][0]["attributes"]["OBJECTID"], k) for k in d if k and k not in i)
    print(f"  GISIDs only in Drainage/0: {len(only_d):,}  "
          f"only in Iris/0: {sum(1 for k in i if k and k not in d):,}")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "iris_drainage_only.csv"),
              "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["objectid", "gisid"])
        w.writerows(only_d)

    print("\n== matched records: position (ft, state plane)")
    dist, xy_vs_shape = [], []
    for k in keys:
        a, b = d[k][0]["geometry"], i[k][0]["geometry"]
        dist.append(math.hypot(a["x"] - b["x"], a["y"] - b["y"]))
        at = i[k][0]["attributes"]
        if at.get("X") is not None:
            xy_vs_shape.append(math.hypot(at["X"] - b["x"], at["Y"] - b["y"]))
    describe("Drainage shape vs Iris shape", dist)
    print(f"  {'identical position (< 0.01 ft)':<46} {sum(x < 0.01 for x in dist):,}")
    print(f"  {'over 3 ft apart':<46} {sum(x > 3 for x in dist):,}")
    describe("Iris X,Y attributes vs Iris shape", xy_vs_shape)

    print("\n== matched records: Iris Z minus Drainage Elevation (ft)")
    both = [(d[k][0]["attributes"]["Elevation"], i[k][0]["attributes"]["Z"], i[k][0]["attributes"].get("CMID"))
            for k in keys if valid(d[k][0]["attributes"]["Elevation"]) and valid(i[k][0]["attributes"]["Z"])]
    diff = [z - e for e, z, _ in both]
    describe("all with both populated", diff)
    print(f"  {'equal to 0.01 ft':<46} {sum(abs(x) < 0.01 for x in diff):,} of {len(diff):,}")
    print(f"  {'equal to 0.1 ft':<46} {sum(abs(x) < 0.1 for x in diff):,} of {len(diff):,}")
    describe("CMID present", [z - e for e, z, c in both if c])
    describe("CMID null", [z - e for e, z, c in both if not c])
    zonly = sum(1 for k in keys if not valid(d[k][0]["attributes"]["Elevation"]) and valid(i[k][0]["attributes"]["Z"]))
    eonly = sum(1 for k in keys if valid(d[k][0]["attributes"]["Elevation"]) and not valid(i[k][0]["attributes"]["Z"]))
    print(f"  {'Iris Z populated, Drainage Elevation not':<46} {zonly:,}")
    print(f"  {'Drainage Elevation populated, Iris Z not':<46} {eonly:,}")

    print("\n== +20 ft tail")
    dt_ = {k for k in keys if (d[k][0]["attributes"]["Elevation"] or 0) > 20}
    it_ = {k for k in keys if (i[k][0]["attributes"]["Z"] or 0) > 20}
    print(f"  Drainage Elevation > 20: {sum(1 for f in drn if (f['attributes']['Elevation'] or 0) > 20):,}  "
          f"Iris Z > 20: {sum(1 for f in iri if (f['attributes']['Z'] or 0) > 20):,}")
    print(f"  matched GISIDs: in both tails {len(dt_ & it_):,}  Drainage tail only {len(dt_ - it_):,}  "
          f"Iris tail only {len(it_ - dt_):,}")
    print(f"  Iris tail with CMID present: {sum(1 for f in iri if (f['attributes']['Z'] or 0) > 20 and f['attributes'].get('CMID')):,}")

    print("\n== Iris Cyclomedia fields")
    cm = [f["attributes"] for f in iri]
    print(f"  CMID present: {sum(1 for a in cm if a.get('CMID')):,} of {len(cm):,}")
    months = collections.Counter()
    for a in cm:
        v = a.get("CMrecordedat")
        try:
            m = dt.datetime.strptime(v.strip(), "%m/%d/%Y").strftime("%Y-%m")
        except (AttributeError, ValueError):
            m = repr(v)[:20]
        months[(m, bool(a.get("CMID")))] += 1
    print("  CMrecordedat by month (CMID present / absent):")
    for m in sorted({k[0] for k in months}):
        print(f"    {m:<22} {months[(m, True)]:>7,}  {months[(m, False)]:>7,}")
