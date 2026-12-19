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
    period      the period the displacement detector found
    class       the terminal classification

Every file carries the family's parameters, the exact enumeration bounds, the
number of configurations counted, and the schema version in its header, so an
empty tail can be told apart from an enumeration that stopped.

A statistic that is not computable for a configuration is counted under `na`,
never under zero.

Three ways to run it, and the first two are the same arithmetic:

    python3 code/hist_from_records.py n3_k3_RRL
        one pass over the family's records, write the histograms.

    python3 code/hist_from_records.py --chunk n3_k4_LLR
        one pass per chunk, writing out/<family>/<chunk>_hist6.json for each. The
        counters are additive, so a chunk can be done in its own call and a
        killed call costs one chunk, not the family.

    python3 code/hist_from_records.py --merge n3_k4_LLR
        sum the per-chunk counters and write the histograms. The result is
        identical to the single pass, byte for byte, which is checked on
        n5_k3_RRRRL.
"""
import csv
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import ladder  # noqa: E402  (PLAN only; no side effects on import)

SCHEMA = 2
OUT = os.path.join(ROOT, "results")
STATS = ["onset", "completion", "drift", "disp_onset", "period", "class"]
INT_STATS = ("onset", "completion", "disp_onset", "period")

SPECS = [
    ("onset", "turn-convention onset s", ["onset"]),
    ("completion", "steps at which the certificate completed", ["completion"]),
    ("drift", "drift over one period at completion", ["dx", "dy"]),
    ("disp_onset", "displacement-convention onset", ["disp_onset"]),
    ("period", "period found by the displacement detector", ["period"]),
    ("class", "terminal classification", ["class"]),
]


def records_for(name):
    return sorted(glob.glob(os.path.join(ROOT, "out", name, "c*_records.csv")))


def count_files(paths):
    """Stream records files and return per-statistic counters and the row total.

    Nothing is held in memory beyond the counters: the big families are millions
    of rows and a list of them does not fit.
    """
    counters = {k: {} for k in STATS}
    total = 0
    for path in paths:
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


def collect(name):
    files = records_for(name)
    if not files:
        return None
    return count_files(files)


def encode_key(stat, key):
    if stat in INT_STATS:
        return "na" if key == "na" else str(key)
    if stat == "drift":
        return "na" if key == "na" else "%d,%d" % key
    return key


def decode_key(stat, key):
    if stat in INT_STATS:
        return "na" if key == "na" else int(key)
    if stat == "drift":
        return "na" if key == "na" else tuple(int(x) for x in key.split(","))
    return key


def chunk_json(name, chunk):
    return os.path.join(ROOT, "out", name, "%s_hist6.json" % chunk)


def write_chunk(name, chunk):
    path = os.path.join(ROOT, "out", name, "%s_records.csv" % chunk)
    if not os.path.exists(path):
        print("%-14s %s no records" % (name, chunk))
        return 1
    counters, total = count_files([path])
    out = {"family": name, "chunk": chunk, "rows": total, "counters": {}}
    for stat in STATS:
        out["counters"][stat] = {encode_key(stat, k): v for k, v in counters[stat].items()}
    with open(chunk_json(name, chunk), "w") as f:
        json.dump(out, f, sort_keys=True)
    print("%-14s %s %d rows -> %s" % (name, chunk, total, os.path.basename(chunk_json(name, chunk))))
    return 0


def merge(name):
    paths = sorted(glob.glob(os.path.join(ROOT, "out", name, "c*_hist6.json")))
    if not paths:
        print("%-14s no per-chunk histograms to merge" % name)
        return None
    counters = {k: {} for k in STATS}
    total = 0
    for p in paths:
        with open(p) as f:
            part = json.load(f)
        total += part["rows"]
        for stat in STATS:
            for k, v in part["counters"][stat].items():
                key = decode_key(stat, k)
                counters[stat][key] = counters[stat].get(key, 0) + v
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


def emit(d, counters, total):
    written = []
    for stat, desc, cols in SPECS:
        path = os.path.join(OUT, "hist_%s_%s.csv" % (stat, d["name"]))
        written.append(write(path, d["name"], d, stat, desc, cols, counters[stat], total))
    return written


def plan_for(name):
    for d in ladder.PLAN:
        if d["name"] == name:
            return d
    raise SystemExit("unknown family %s" % name)


def main(argv):
    if argv and argv[0] == "--chunk":
        names = argv[1:]
        rc = 0
        for name in names:
            d = plan_for(name)
            for i, lo, hi, pre in ladder.chunks(d):
                rc |= write_chunk(name, "c%03d" % i)
        return rc
    if argv and argv[0] == "--merge":
        written = []
        for name in argv[1:]:
            got = merge(name)
            if got is None:
                continue
            counters, total = got
            d = plan_for(name)
            written += emit(d, counters, total)
            print("%-14s %d configurations, 6 histograms merged" % (name, total))
        print("\n%d files written to results/" % len(written))
        return 0

    only = argv or None
    written = []
    for d in ladder.PLAN:
        if only and d["name"] not in only:
            continue
        got = collect(d["name"])
        if got is None:
            print("%-14s no records" % d["name"])
            continue
        counters, total = got
        written += emit(d, counters, total)
        print("%-14s %d configurations, 6 histograms" % (d["name"], total))
    print("\n%d files written to results/" % len(written))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
