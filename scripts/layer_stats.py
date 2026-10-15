#!/usr/bin/env python3
"""
Whole-layer statistics for the City layers: record counts, field population, the +20 ft
catch-basin tail (types, streets, neighborhoods), edit provenance, parity between the
OpenGov_Drainage and OpenGovAssets_Iris services, pavement segments and Edge of Pavement.

Stdlib only. Usage:  python3 scripts/layer_stats.py > results/layer_stats.txt
"""
import datetime as dt
import json

from check_drainage import BASE, get

IRIS = "https://maps.nola.gov/server/rest/services/OpenGov/OpenGovAssets_Iris/MapServer"
PAVE = "https://maps.nola.gov/server/rest/services/OpenGov/OpenGov_Pavement/MapServer"
EOP = "https://maps.nola.gov/server/rest/services/Basemap/Vector_Basemap/FeatureServer/2"
POP = "{f} IS NOT NULL AND {f} <> 0"
TAIL = "Elevation > 20"


def count(layer, where, url=BASE):
    return get(f"{url}/{layer}/query", {"where": where, "returnCountOnly": "true", "f": "json"}, timeout=120)["count"]


def stats(layer, where, specs, group=None, url=BASE):
    """specs: [(statisticType, field, outName)]. Returns one attribute dict per group."""
    params = {"where": where, "f": "json", "outStatistics": json.dumps(
        [{"statisticType": t, "onStatisticField": f, "outStatisticFieldName": n} for t, f, n in specs])}
    if group:
        params["groupByFieldsForStatistics"] = group
    res = get(f"{url}/{layer}/query", params, timeout=120)
    if "error" in res:
        raise RuntimeError(f"layer {layer}: {res['error']}")
    return [f["attributes"] for f in res["features"]]


def groups(layer, where, field, url=BASE):
    rows = stats(layer, where, [("count", "OBJECTID", "n")], field, url)
    return sorted(((r[field], r["n"]) for r in rows), key=lambda kv: -kv[1])


def lbl(v):
    return "(null)" if v is None else "(blank)" if str(v).strip() == "" else str(v)


def day(v):
    if v is None:
        return "null"
    if isinstance(v, (int, float)):
        return dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return str(v)


def line(label, n, of=None):
    print(f"  {label:<44} {n:>7,}" + (f"  {n / of:6.1%}" if of else ""))


def date_ranges(layer, where="", url=BASE):
    w = where or "1=1"
    for fld in ("created_date", "last_edited_date"):
        r = stats(layer, w, [("min", fld, "lo"), ("max", fld, "hi")], url=url)[0]
        print(f"  {fld + ' range':<44} {day(r['lo'])} .. {day(r['hi'])}  "
              f"(null on {count(layer, f'({w}) AND {fld} IS NULL', url):,})")


def catch_basins():
    print("\n== Catch basins (layer 0)")
    total = count(0, "1=1")
    pop = count(0, POP.format(f="Elevation"))
    tail = count(0, TAIL)
    line("records", total)
    line("Elevation populated (not null, not 0)", pop, total)
    line("Elevation null", count(0, "Elevation IS NULL"), total)
    line("Elevation = 0", count(0, "Elevation = 0"), total)
    line("Elevation_unit populated", count(0, "Elevation_unit IS NOT NULL"), total)
    line("Installed populated", count(0, "Installed IS NOT NULL"), total)
    line("created_user populated", count(0, "created_user IS NOT NULL"), total)
    date_ranges(0)
    line("Elevation < -25 ft", count(0, "Elevation < -25"), pop)
    line("Elevation > 20 ft (the tail), share of populated", tail, pop)
    s = stats(0, TAIL, [("min", "Elevation", "lo"), ("max", "Elevation", "hi"),
                        ("avg", "Elevation", "mean"), ("stddev", "Elevation", "sd")])[0]
    print(f"  {'tail Elevation min / max / mean / sd (ft)':<44} {s['lo']:.1f} / {s['hi']:.1f} / {s['mean']:.1f} / {s['sd']:.1f}")
    line("tail created_user populated", count(0, TAIL + " AND created_user IS NOT NULL"), tail)
    line("tail Installed populated", count(0, TAIL + " AND Installed IS NOT NULL"), tail)
    date_ranges(0, TAIL)

    print("\n-- CatchBasinType: citywide, in tail, share of the type that is in the tail")
    city = dict(groups(0, "1=1", "CatchBasinType"))
    intail = dict(groups(0, TAIL, "CatchBasinType"))
    for t, n in sorted(city.items(), key=lambda kv: -kv[1]):
        k = intail.get(t, 0)
        print(f"  {lbl(t):<44} {n:>7,}  {k:>5,}  {k / n:6.1%}")
    dotd = [t for t in city if t and "DOTD" in t]
    nd_city, nd_tail = sum(city[t] for t in dotd), sum(intail.get(t, 0) for t in dotd)
    print(f"  {'DOTD types, share of all records':<44} {nd_city:>7,}  {nd_city / total:6.1%}")
    print(f"  {'DOTD types, share of tail':<44} {nd_tail:>7,}  {nd_tail / tail:6.1%}")

    print("\n-- Street, tail records (top 20)")
    for k, n in groups(0, TAIL, "Street")[:20]:
        print(f"  {lbl(k):<44} {n:>7,}")
    print("\n-- Neighborhood, tail records (top 10)")
    hoods = groups(0, TAIL, "Neighborhood")
    for k, n in hoods[:10]:
        print(f"  {lbl(k):<44} {n:>7,}")
    print(f"  {'top 6 neighborhoods, share of tail':<44} {sum(n for _, n in hoods[:6]):>7,}  "
          f"{sum(n for _, n in hoods[:6]) / tail:6.1%}")


def manholes():
    print("\n== Manholes (layer 1)")
    total = count(1, "1=1")
    line("records", total)
    line("RimEl_Ft populated (not null, not 0)", count(1, POP.format(f="RimEl_Ft")), total)
    s = stats(1, POP.format(f="RimEl_Ft"), [("min", "RimEl_Ft", "lo"), ("max", "RimEl_Ft", "hi")])[0]
    print(f"  {'RimEl_Ft min / max (ft)':<44} {s['lo']:.2f} / {s['hi']:.2f}")
    line("RimEl_Ft < -25 ft", count(1, "RimEl_Ft < -25"), total)
    line("RimEl_Ft = -100 ft", count(1, "RimEl_Ft = -100"), total)
    line("created_user populated", count(1, "created_user IS NOT NULL"), total)
    date_ranges(1)


def drain_lines():
    print("\n== Drain lines (layer 2)")
    total = count(2, "1=1")
    line("records", total)
    line("HEIGHT populated (not null, not 0)", count(2, POP.format(f="HEIGHT")), total)
    line("WIDTH populated (not null, not 0)", count(2, POP.format(f="WIDTH")), total)
    print(f"  {'most common HEIGHT values (value, n)':<44} {groups(2, POP.format(f='HEIGHT'), 'HEIGHT')[:10]}")
    dom = get(f"{BASE}/queryDomains", {"layers": "[2]", "f": "json"}).get("domains")
    print(f"  {'coded domains published for layer 2':<44} {dom or 'none'}")
    print("  PROFILE: n, HEIGHT min-max, WIDTH min-max, n HEIGHT missing (null or 0), n WIDTH missing, n both missing")
    hmiss = dict(groups(2, "HEIGHT IS NULL OR HEIGHT = 0", "PROFILE"))
    wmiss = dict(groups(2, "WIDTH IS NULL OR WIDTH = 0", "PROFILE"))
    bmiss = dict(groups(2, "(HEIGHT IS NULL OR HEIGHT = 0) AND (WIDTH IS NULL OR WIDTH = 0)", "PROFILE"))
    rows = stats(2, "1=1", [("count", "OBJECTID", "n"), ("min", "HEIGHT", "hlo"), ("max", "HEIGHT", "hhi"),
                            ("min", "WIDTH", "wlo"), ("max", "WIDTH", "whi")], "PROFILE")
    for r in sorted(rows, key=lambda r: -r["n"]):
        p = r["PROFILE"]
        print(f"    {lbl(p):<8} {r['n']:>7,}  H {r['hlo']:g}-{r['hhi']:g}  W {r['wlo']:g}-{r['whi']:g}  "
              f"H missing {hmiss.get(p, 0):>6,}  W missing {wmiss.get(p, 0):>6,}  both {bmiss.get(p, 0):>5,}")
    fields = [f["name"] for f in get(f"{BASE}/2", {"f": "json"})["fields"]]
    inv = [f for f in fields if "inv" in f.lower() or "elev" in f.lower()]
    print(f"  {'invert or elevation fields':<44} {', '.join(inv) or 'none'}")
    print(f"  {'all fields':<44} {', '.join(fields)}")
    date_ranges(2)


def iris_parity():
    print(f"\n== OpenGovAssets_Iris vs OpenGov_Drainage (count, sum of a numeric field, OBJECTID range)")
    for a, b, fld in ((1, 1, "RimEl_Ft"), (2, 4, "HEIGHT")):
        for svc, lyr in ((BASE, a), (IRIS, b)):
            r = stats(lyr, "1=1", [("count", "OBJECTID", "n"), ("sum", fld, "s_sum"),
                                   ("min", "OBJECTID", "s_lo"), ("max", "OBJECTID", "s_hi")], url=svc)[0]
            print(f"  {svc.split('/')[-2] + '/' + str(lyr):<44} n={r['n']:,}  sum({fld})={r['s_sum']:.2f}  "
                  f"OBJECTID {r['s_lo']}..{r['s_hi']}")
    total = count(0, "1=1", IRIS)
    print(f"  {'Iris/0 catch basins records':<44} {total:>7,}")
    for label, w in (("Z populated (not null, not 0)", "Z IS NOT NULL AND Z <> 0"), ("CMID populated", "CMID IS NOT NULL"),
                     ("CMssurl populated", "CMssurl IS NOT NULL"), ("Z > 20 ft", "Z > 20")):
        line(label, count(0, w, IRIS), total)


def pavement():
    print(f"\n== Pavement segments ({PAVE})")
    total = count(2, "1=1", PAVE)
    line("records", total)
    for f in ("Width", "RightOfWayWidth", "NumberofLanes", "SpeedZone", "CurrentInspectionOCI", "EstimatedOCI"):
        line(f"{f} populated (not null, not 0)", count(2, POP.format(f=f), PAVE), total)
    line("Jurisdiction populated", count(2, "Jurisdiction IS NOT NULL AND Jurisdiction <> ''", PAVE), total)
    line("FunctionalClassification = 'None' (string)", count(2, "FunctionalClassification = 'None'", PAVE), total)
    s = stats(2, "Width > 0", [("min", "Width", "lo"), ("max", "Width", "hi")], url=PAVE)[0]
    r = stats(2, "RightOfWayWidth > 0", [("min", "RightOfWayWidth", "lo"), ("max", "RightOfWayWidth", "hi")], url=PAVE)[0]
    print(f"  {'Width / RightOfWayWidth range (ft)':<44} {s['lo']:.0f}-{s['hi']:.0f} / {r['lo']:.0f}-{r['hi']:.0f}")
    print(f"  {'Width_unit values':<44} {groups(2, '1=1', 'Width_unit', PAVE)}")
    print(f"  {'FunctionalClassification':<44} {groups(2, '1=1', 'FunctionalClassification', PAVE)}")
    date_ranges(2, url=PAVE)


def edge_of_pavement():
    print(f"\n== Edge of Pavement polygon ({EOP})")
    d = get(EOP, {"f": "json"})
    print(f"  {'layer name':<44} {d.get('name')}")
    print(f"  {'records':<44} {get(EOP + '/query', {'where': '1=1', 'returnCountOnly': 'true', 'f': 'json'})['count']:>7,}")
    ei = d.get("editingInfo") or {}
    print(f"  {'editingInfo.lastEditDate':<44} {day(ei.get('lastEditDate'))}")


if __name__ == "__main__":
    print(f"as of {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}")
    print(f"source {BASE}")
    catch_basins()
    manholes()
    drain_lines()
    iris_parity()
    pavement()
    edge_of_pavement()
