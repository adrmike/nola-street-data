#!/usr/bin/env python3
"""
Pool the per-patch results committed under results/<patch>/ into one table.

Stdlib only. Usage:  python3 scripts/pool_patches.py > results/patches_pooled.txt
"""
import csv
import os
import statistics

PATCHES = ["mid_city", "claiborne", "esplanade", "nola_east", "poydras"]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")


def rows(patch, name):
    with open(os.path.join(ROOT, patch, name)) as f:
        return list(csv.DictReader(f))


def robust_sd(a):
    m = statistics.median(a)
    return 1.4826 * statistics.median(abs(x - m) for x in a)


if __name__ == "__main__":
    print("patch       rim n  rim med  rim rsd | basin n  basin med  basin rsd  >5ft | inlets low  control low | <=3ft of curb")
    tot = {"il": 0, "in": 0, "cl": 0, "cn": 0}
    for p in PATCHES:
        chk = rows(p, "checks.csv")
        rim = [float(r["lidar_minus_recorded"]) for r in chk if r["layer"] == "manhole_rim"]
        bas = [float(r["lidar_minus_recorded"]) for r in chk if r["layer"] == "catch_basin"]
        good = [x for x in bas if abs(x) < 5]
        it = rows(p, "inlet_test.csv")
        inl = [float(r["depression_ft"]) for r in it if r["kind"] == "inlet"]
        ctl = [float(r["depression_ft"]) for r in it if r["kind"] == "control"]
        loc = [float(r["dist_to_curb_ft"]) for r in rows(p, "inlet_locations.csv")]
        il, cl = sum(x > 0 for x in inl), sum(x > 0 for x in ctl)
        tot["il"] += il; tot["in"] += len(inl); tot["cl"] += cl; tot["cn"] += len(ctl)
        print(f"{p:<11} {len(rim):>5}  {statistics.median(rim):+7.2f}  {robust_sd(rim):7.2f} | "
              f"{len(good):>7}  {statistics.median(good):+9.2f}  {robust_sd(good):9.2f}  {len(bas) - len(good):>4} | "
              f"{il:>3}/{len(inl):<3} {il / len(inl):4.0%}  {cl:>3}/{len(ctl):<3} {cl / len(ctl):4.0%} | "
              f"{sum(d <= 3 for d in loc):>3}/{len(loc):<3} {sum(d <= 3 for d in loc) / len(loc):4.0%}")
    print(f"\npooled inlets at a low point: {tot['il']}/{tot['in']} ({tot['il'] / tot['in']:.0%}); "
          f"control stations: {tot['cl']}/{tot['cn']} ({tot['cl'] / tot['cn']:.0%})")
    four = PATCHES[:4]
    il = sum(sum(float(r["depression_ft"]) > 0 for r in rows(p, "inlet_test.csv") if r["kind"] == "inlet") for p in four)
    n = sum(sum(r["kind"] == "inlet" for r in rows(p, "inlet_test.csv")) for p in four)
    cl = sum(sum(float(r["depression_ft"]) > 0 for r in rows(p, "inlet_test.csv") if r["kind"] == "control") for p in four)
    cn = sum(sum(r["kind"] == "control" for r in rows(p, "inlet_test.csv")) for p in four)
    print(f"first four patches only: inlets {il}/{n} ({il / n:.0%}); control {cl}/{cn} ({cl / cn:.0%})")
