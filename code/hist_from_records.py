#!/usr/bin/env python3
"""Build one histogram per statistic per family from the per-configuration records.

Input: the records files the enumeration writes, out/<family>/c*_records.csv,
schema 2:

    cfg,status,s,steps,dispx,dispy,fx,fy,bx0,by0,bx1,by1,pdisp,sdisp,class

Output: results/hist_<stat>_<family>.csv, one per statistic:
    onset       s, the turn-convention onset
    completion  steps, the step at which the certificate completed
    drift       dispx,dispy
    disp_onset  sdisp, the displacement-convention onset
    period      pdisp, the period the displacement detector found
    class       the terminal classification

Every file carries the family's parameters, the exact enumeration bounds, the
number of configurations counted, and the schema version in its header, so an
empty tail can be told apart from an enumeration that stopped.

A statistic that is not computable for a configuration is counted under `na`,
never under zero.

Usage: python3 code/hist_from_records.py [family ...]
"""
import csv
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import ladder  # noqa: E402  (PLAN only; no side effects on import)

SCHEMA = 2
OUT = os.path.join(ROOT, "results")
STATS = ["onset", "completion", "drift", "disp_onset", "period", "class"]


def records_for(name):
    return sorted(glob.glob(os.path.join(ROOT, "out", name, "c*_records.csv")))


def collect(name):
    """Stream every chunk's records and return per-statistic counters.

    Nothing is held in memory beyond the counters: the big families are millions
    of rows and a list of them does not fit.
    """
    files = records_for(name)
    if not files:
        return None
    counters = {k: {} for k in STATS}
    total = 0
    for path in files:
        with open(path) as f:
            r = csv.reader(f)
            next(r, None)
            for row in r:
                if len(row) < 15:
                    continue
                total += 1
                status, s, steps = int(row[1]), int(row[2]), int(row[3])
                dx, dy = int(row[4]), int(row[5])
                pdisp, sdisp, cls = row[12], row[13], row[14]
                if status == 0:
                    vals = {"onset": s, "completion": steps, "drift": (dx, dy),
                            "disp_onset": (int(sdisp) if sdisp != "na" else "na"),
                            "period": (int(pdisp) if pdisp != "na" else "na"),
                            "class": cls}
                else:
                    vals = {"onset": "na", "completion": "na", "drift": "na",
                            "disp_onset": "na", "period": "na", "class": cls}
                for k, v in vals.items():
                    counters[k][v] = counters[k].get(v, 0) + 1
    return counters, total


def write(path, family, d, stat, desc, header_cols, counts, total):
    with open(path, "w") as f:
        f.write("# schema %d\n" % SCHEMA)
        f.write("# family %s  ncol %d  k %d  rule %s  period %d  cap %d  grid %d\n"
                % (family, d["ncol"], d["k"], d["rule"], d["period"], d["cap"], d["grid"]))
        f.write("# enumeration bounds lo 0 hi %d (exhaustive, nothing sampled)\n" % d["total"])
        if total == d["total"]:
            f.write("# configurations counted %d of %d (complete)\n" % (total, d["total"]))
        else:
            f.write("# configurations counted %d of %d (PARTIAL: %d configurations missing, "
                    "do not read this histogram as a census)\n"
                    % (total, d["total"], d["total"] - total))
        f.write("# statistic %s: %s\n" % (stat, desc))
        f.write("# a configuration for which the statistic is not computable is counted under na\n")
        f.write(",".join(header_cols + ["count"]) + "\n")
        for key in sorted(counts, key=lambda k: (isinstance(k, str), k)):
            if isinstance(key, tuple):
                f.write("%d,%d,%d\n" % (key[0], key[1], counts[key]))
            else:
                f.write("%s,%d\n" % (key, counts[key]))
    return path


def main():
    only = sys.argv[1:] or None
    written = []
    for d in ladder.PLAN:
        if only and d["name"] not in only:
            continue
        got = collect(d["name"])
        if got is None:
            print("%-14s no records" % d["name"])
            continue
        counters, total = got
        specs = [
            ("onset", "turn-convention onset s", ["onset"]),
            ("completion", "steps at which the certificate completed", ["completion"]),
            ("drift", "drift over one period at completion", ["dx", "dy"]),
            ("disp_onset", "displacement-convention onset", ["disp_onset"]),
            ("period", "period found by the displacement detector", ["period"]),
            ("class", "terminal classification", ["class"]),
        ]
        for stat, desc, cols in specs:
            counts = counters[stat]
            path = os.path.join(OUT, "hist_%s_%s.csv" % (stat, d["name"]))
            written.append(write(path, d["name"], d, stat, desc, cols, counts, total))
        print("%-14s %d configurations, 6 histograms" % (d["name"], total))
    print("\n%d files written to results/" % len(written))
    return 0


if __name__ == "__main__":
    sys.exit(main())
