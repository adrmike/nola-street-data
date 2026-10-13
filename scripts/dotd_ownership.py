#!/usr/bin/env python3
"""
Road ownership in Orleans Parish from the LA DOTD Roads and Highways open data (LRS).

Layer 91 (Ownership) events: local routes have RouteIDs prefixed with the parish FIPS code
("071_" = Orleans); state-system routes are prefixed "999_" and are clipped to Orleans with
layer 19 (Parish) events where ParishFIPS = '071'. Measures are miles. Ownership values are
HPMS ownership codes. Also lists, per lidar patch, the routes whose ownership event lines
intersect the patch.

Stdlib only. Usage:  python3 scripts/dotd_ownership.py > results/dotd_ownership.txt
"""
import collections
import datetime as dt
import json
import re

from check_drainage import get

D = "https://maps.dotd.la.gov/road/rest/services/Roads_and_Highways_OpenData/MapServer"
PATCHES = {  # lon/lat bboxes of the committed lidar patches
    "mid_city": (-90.0985, 29.9620, -90.0945, 29.9655),
    "claiborne": (-90.0852, 29.9517, -90.0810, 29.9552),
    "esplanade": (-90.0741, 29.9702, -90.0700, 29.9738),
    "nola_east": (-89.9772, 30.0341, -89.9731, 30.0377),
    "poydras": (-90.0717, 29.9474, -90.0675, 29.9510),
}


def query(layer, where, fields, extra=None):
    out, off = [], 0
    while True:
        res = get(f"{D}/{layer}/query", {"where": where, "outFields": fields, "returnGeometry": "false",
                                         "orderByFields": "OBJECTID", "resultOffset": off,
                                         "resultRecordCount": 2000, "f": "json", **(extra or {})}, timeout=180)
        if "error" in res:
            raise RuntimeError(res["error"])
        page = [f["attributes"] for f in res.get("features", [])]
        out += page
        if len(page) < 2000 and not res.get("exceededTransferLimit"):
            return out
        off += len(page)


def base(route_id):
    return re.sub(r"(_[0-9A-Z]{1,2}){2}_\d{3}$", "", route_id)


if __name__ == "__main__":
    print(f"as of {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}")
    print(f"source {D} (layers 91 Ownership, 19 Parish); current events only (ToDate IS NULL)")

    local = query(91, "RouteID LIKE '071[_]%' AND ToDate IS NULL", "RouteID,FromMeasure,ToMeasure,Ownership,DataYear")
    miles = collections.Counter()
    for a in local:
        miles[a["Ownership"]] += a["ToMeasure"] - a["FromMeasure"]
    print(f"\n== Orleans local routes (RouteID 071_*): {len(local):,} events, {sum(miles.values()):,.1f} mi")
    for k, v in miles.most_common():
        print(f"  ownership {k:>3}  {v:8.1f} mi")
    print("  DataYear:", dict(collections.Counter(a["DataYear"] for a in local).most_common()))

    parish = query(19, "RouteID LIKE '999[_]%' AND ParishFIPS = '071' AND ToDate IS NULL", "RouteID,FromMeasure,ToMeasure")
    spans = collections.defaultdict(list)
    for a in parish:
        spans[a["RouteID"]].append((a["FromMeasure"], a["ToMeasure"]))
    own = collections.Counter()
    by_route = collections.defaultdict(collections.Counter)
    ids = sorted(spans)
    for i in range(0, len(ids), 50):
        chunk = ",".join("'" + r.replace("'", "''") + "'" for r in ids[i:i + 50])
        for a in query(91, f"RouteID IN ({chunk}) AND ToDate IS NULL", "RouteID,FromMeasure,ToMeasure,Ownership"):
            for lo, hi in spans[a["RouteID"]]:
                ov = min(hi, a["ToMeasure"]) - max(lo, a["FromMeasure"])
                if ov > 0:
                    own[a["Ownership"]] += ov
                    by_route[base(a["RouteID"])][a["Ownership"]] += ov
    print(f"\n== Orleans state-system routes (RouteID 999_*, clipped to ParishFIPS 071): "
          f"{len(ids)} route parts, {sum(own.values()):,.1f} mi")
    for k, v in own.most_common():
        print(f"  ownership {k:>3}  {v:8.1f} mi")
    print("  by route (mi by ownership code):")
    for r, c in sorted(by_route.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"    {r:<28} " + "  ".join(f"{k}: {v:.1f}" for k, v in c.most_common()))

    print("\n== routes intersecting each lidar patch (route, ownership codes)")
    for name, bb in PATCHES.items():
        ev = query(91, "ToDate IS NULL", "RouteID,Ownership", {
            "geometry": ",".join(map(str, bb)), "geometryType": "esriGeometryEnvelope", "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects"})
        c = collections.defaultdict(set)
        for a in ev:
            c[base(a["RouteID"])].add(a["Ownership"])
        state = sorted(r for r, o in c.items() if "1" in o)
        print(f"  {name:<10} {len(c):>3} routes; state-owned (code 1): {', '.join(state) or 'none'}")
