#!/usr/bin/env python3
"""
GIS layers for checking the errata by eye, e.g. in QGIS over imagery and the live City layers.

Vectors are GeoJSON in EPSG:3452 (NAD83 Louisiana South, US ft), declared with the legacy "crs"
member, which GDAL and QGIS honor. State plane keeps them aligned with the City's own layers and
the lidar: going through lon/lat adds about 0.8 m of disagreement between ArcGIS's and PROJ's
datum handling. The rim_map tile layer is EPSG:3857, the CRS its tiles are defined in.
Point layers carry a Google Street View link for a quick look at street level.

Vectors need the stdlib only. --rasters needs the PDAL CLI and writes, per patch, GeoTIFFs in
EPSG:3452 with Z in ft: ground_ft.tif (class 2), deck_ft.tif (class 17) and intensity.tif.

Usage:
  python3 scripts/errata_layers.py --out results/gis
  python3 scripts/errata_layers.py --out results/gis --rasters claiborne
"""
import argparse
import csv
import json
import math
import os
import subprocess

from check_drainage import BASE, get
from dotd_ownership import D as DOTD, PATCHES, base

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EPT = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/LA_2021GNO_1_C22/ept.json"
CRS = {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::3452"}}
HPMS = {"1": "State Highway Agency", "2": "County Highway Agency", "4": "City or Municipal Highway Agency",
        "11": "State Park, Forest, or Reservation Agency", "21": "Other State Agency",
        "26": "Private (other than Railroad)", "32": "Local Toll Authority", "66": "National Park Service",
        "73": "Navy/Marines"}


def rows(path):
    with open(os.path.join(ROOT, "results", path)) as f:
        return list(csv.DictReader(f))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def streetview(lon, lat):
    return f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat:.6f},{lon:.6f}"


def point(x, y, props):
    return {"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": [x, y]}}


def write(out, name, feats, crs=CRS):
    with open(os.path.join(out, name), "w") as f:
        json.dump({"type": "FeatureCollection", "crs": crs, "features": feats}, f, separators=(",", ":"))
    print(f"  {name:<34} {len(feats):>6} features")


def by_ids(layer, ids, fields):
    """{OBJECTID: (attributes, (x, y) in 3452, (lon, lat))} for City drainage features.
    The server 404s on query URLs past roughly 1,500 characters, so IDs go in chunks of 150."""
    ids, out = sorted({int(i) for i in ids}), {}
    for k in range(0, len(ids), 150):
        where = f"OBJECTID IN ({','.join(map(str, ids[k:k + 150]))})"
        sp, ll = ({f["attributes"]["OBJECTID"]: f for f in get(f"{BASE}/{layer}/query", {
            "where": where, "outFields": fields, "returnGeometry": "true", "outSR": sr, "f": "json"},
            timeout=120).get("features", []) if f.get("geometry")} for sr in (3452, 4326))
        for oid, f in sp.items():
            g, h = f["geometry"], ll[oid]["geometry"]
            out[oid] = (f["attributes"], (g["x"], g["y"]), (h["x"], h["y"]))
    return out


def e3(out):
    recs = rows("deck_check/records.csv")
    geo = by_ids(0, [r["objectid"] for r in recs], "OBJECTID")
    feats = []
    for r in recs:
        oid = int(r["objectid"])
        if oid in geo:
            _, (x, y), (lon, lat) = geo[oid]
            feats.append(point(x, y, {"errata": "E3", "objectid": oid, "type": r["type"], "street": r["street"],
                                      "recorded_ft": num(r["recorded_ft"]), "ground_ft": num(r["ground_ft"]),
                                      "deck_ft": num(r["deck_ft"]), "label": r["label"],
                                      "streetview": streetview(lon, lat)}))
    write(out, "e3_basins_over_10ft.geojson", feats)


def e4(out):
    recs = [r for r in rows("poydras/checks.csv") if r["layer"] == "catch_basin"]
    geo = by_ids(0, [r["objectid"] for r in recs], "OBJECTID,CatchBasinType")
    feats = []
    for r in recs:
        oid = int(r["objectid"])
        if oid in geo:
            a, (x, y), (lon, lat) = geo[oid]
            off = num(r["lidar_minus_recorded"])
            feats.append(point(x, y, {"errata": "E4", "objectid": oid, "type": a.get("CatchBasinType"),
                                      "street": r["street"], "recorded_ft": num(r["recorded_ft"]),
                                      "lidar_ft": num(r["lidar_ft"]), "lidar_minus_recorded_ft": off,
                                      "invert_like": 2.5 <= off <= 7, "streetview": streetview(lon, lat)}))
    write(out, "e4_poydras_basins.geojson", feats)


def e5(out):
    recs = rows("iris_drainage_only.csv")
    geo = by_ids(0, [r["objectid"] for r in recs], "OBJECTID,GISID,CatchBasinType,Street,Elevation")
    feats = [point(x, y, {"errata": "E5", "objectid": oid, "gisid": a.get("GISID"), "type": a.get("CatchBasinType"),
                          "street": a.get("Street"), "elevation_ft": a.get("Elevation"),
                          "streetview": streetview(lon, lat)})
             for oid, (a, (x, y), (lon, lat)) in sorted(geo.items())]
    write(out, "e5_basins_missing_from_iris.geojson", feats)


def e7(out):
    res = get(f"{BASE}/1/query", {"where": "RimEl_Ft = -100", "outFields": "OBJECTID", "returnGeometry": "false",
                                  "f": "json"}, timeout=120)
    geo = by_ids(1, [f["attributes"]["OBJECTID"] for f in res.get("features", [])], "OBJECTID,RimEl_Ft,BASIN")
    feats = [point(x, y, {"errata": "E7", "objectid": oid, "rim_ft": a.get("RimEl_Ft"), "basin": a.get("BASIN"),
                          "streetview": streetview(lon, lat)})
             for oid, (a, (x, y), (lon, lat)) in sorted(geo.items())]
    write(out, "e7_rims_minus100.geojson", feats)


def e8(out):
    sv = rows("survey_lakeview/manholes.csv")
    e = [float(r["east_ft"]) for r in sv]
    n = [float(r["north_ft"]) for r in sv]
    mh, off = [], 0
    while True:
        res = get(f"{BASE}/1/query", {
            "where": "1=1", "geometry": f"{min(e) - 200},{min(n) - 200},{max(e) + 200},{max(n) + 200}",
            "geometryType": "esriGeometryEnvelope", "inSR": 3452, "spatialRel": "esriSpatialRelIntersects",
            "outFields": "OBJECTID,RimEl_Ft", "returnGeometry": "true", "outSR": 3452, "orderByFields": "OBJECTID",
            "resultOffset": off, "resultRecordCount": 2000, "f": "json"}, timeout=120)
        page = [f for f in res.get("features", []) if f.get("geometry")]
        mh += page
        if len(page) < 2000:
            break
        off += len(page)
    pts, links = [], []
    for r in sv:
        x, y = float(r["east_ft"]), float(r["north_ft"])
        m = min(mh, key=lambda f: math.hypot(f["geometry"]["x"] - x, f["geometry"]["y"] - y))
        mx, my = m["geometry"]["x"], m["geometry"]["y"]
        d = round(math.hypot(mx - x, my - y), 1)
        props = {"errata": "E8", "survey_id": int(r["survey_id"]), "survey_type": r["type"], "toc_ft": num(r["toc_ft"]),
                 "lidar_ft": num(r["lidar_ft"]), "nearest_city_objectid": m["attributes"]["OBJECTID"],
                 "nearest_city_rim_ft": m["attributes"].get("RimEl_Ft"), "dist_ft": d}
        pts.append(point(x, y, props))
        links.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "LineString", "coordinates": [[x, y], [mx, my]]}})
    write(out, "e8_lakeview_survey.geojson", pts)
    write(out, "e8_lakeview_survey_to_city.geojson", links)


def e10(out):
    loc = rows("claiborne/inlet_locations.csv")
    chk = {r["objectid"]: r for r in rows("claiborne/checks.csv") if r["layer"] == "catch_basin"}
    geo = by_ids(0, [r["objectid"] for r in loc], "OBJECTID")
    feats = []
    for r in loc:
        oid = int(r["objectid"])
        c = chk.get(r["objectid"], {})
        lonlat = geo.get(oid, (None, None, None))[2]
        feats.append(point(float(r["x"]), float(r["y"]), {
            "errata": "E10", "objectid": oid, "type": r["type"], "dist_to_curb_ft": num(r["dist_to_curb_ft"]),
            "off_curb_10ft": num(r["dist_to_curb_ft"]) > 10, "deck_within_10ft": r["deck_within_10ft"] == "1",
            "elev_off_5ft": r["elev_off_5ft"] == "1", "recorded_ft": num(c.get("recorded_ft")),
            "lidar_minus_recorded_ft": num(c.get("lidar_minus_recorded")),
            "streetview": streetview(*lonlat) if lonlat else None}))
    write(out, "e10_claiborne_inlets.geojson", feats)


def dotd(out):
    feats = []
    for name, bb in PATCHES.items():
        off = 0
        while True:
            res = get(f"{DOTD}/91/query", {
                "where": "ToDate IS NULL", "geometry": ",".join(map(str, bb)), "geometryType": "esriGeometryEnvelope",
                "inSR": 4326, "spatialRel": "esriSpatialRelIntersects", "outFields": "OBJECTID,RouteID,Ownership",
                "returnGeometry": "true", "outSR": 3452, "orderByFields": "OBJECTID", "resultOffset": off,
                "resultRecordCount": 1000, "f": "json"}, timeout=120)
            page = res.get("features", [])
            for f in page:
                a, own = f["attributes"], f["attributes"]["Ownership"]
                feats.append({"type": "Feature", "geometry": {"type": "MultiLineString", "coordinates": f["geometry"]["paths"]},
                              "properties": {"patch": name, "route_id": a["RouteID"], "route": base(a["RouteID"]),
                                             "ownership": own, "ownership_meaning": HPMS.get(own),
                                             "state_owned": own == "1"}})
            if len(page) < 1000:
                break
            off += len(page)
    write(out, "dotd_ownership_patches.geojson", feats)


def tiles(out):
    R, T, feats = 6378137.0, 250.0, []
    for r in rows("rim_map/tiles.csv"):
        x0, y0 = int(r["tile_x"]) * T, int(r["tile_y"]) * T
        rm, bm = num(r["rim_median_ft"]), num(r["basin_median_ft"])
        feats.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [
            [[x0, y0], [x0 + T, y0], [x0 + T, y0 + T], [x0, y0 + T], [x0, y0]]]},
            "properties": {"neighborhood": r["neighborhood"], "n_rim": int(r["n_rim"]), "rim_median_ft": rm,
                           "n_basin": int(r["n_basin"]), "basin_median_ft": bm,
                           "rim_minus_basin_ft": num(r["rim_minus_basin_ft"])}})
    write(out, "rim_map_tiles.geojson", feats, {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::3857"}})


def rasters(out, patch):
    with open(os.path.join(ROOT, "results", patch, "ground.csv.pipeline.json")) as f:
        bounds = json.load(f)["pipeline"][0]["bounds"]
    d = os.path.join(out, patch)
    os.makedirs(d, exist_ok=True)
    gd = {"type": "writers.gdal", "gdaldriver": "GTiff", "data_type": "float32", "nodata": -9999, "resolution": 1.5}
    for name, limits, opts in (("ground_ft.tif", "Classification[2:2]", {"output_type": "idw", "window_size": 3}),
                               ("deck_ft.tif", "Classification[17:17]", {"output_type": "max"}),
                               ("intensity.tif", "ReturnNumber[1:1]", {"output_type": "mean", "dimension": "Intensity"})):
        path = os.path.join(d, name)
        pipe = {"pipeline": [
            {"type": "readers.ept", "filename": EPT, "bounds": bounds},
            {"type": "filters.range", "limits": "Classification![7:7],Classification![18:18]"},
            {"type": "filters.range", "limits": limits},
            {"type": "filters.reprojection", "out_srs": "EPSG:3452"},
            {"type": "filters.assign", "value": "Z = Z * 3.280833333"},
            dict(gd, filename=path, **opts)]}
        subprocess.run(["pdal", "pipeline", "--stdin"], input=json.dumps(pipe), text=True, check=True)
        if not os.path.exists(path):
            raise RuntimeError(f"PDAL did not write {path}")
        print(f"  {patch}/{name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/gis")
    ap.add_argument("--rasters", nargs="*", default=[], help="patch names under results/, e.g. claiborne")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for f in (e3, e4, e5, e7, e8, e10, dotd, tiles):
        f(args.out)
    for p in args.rasters:
        rasters(args.out, p)


if __name__ == "__main__":
    main()
