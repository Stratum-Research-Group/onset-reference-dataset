#!/usr/bin/env python3
"""The exhaustive ladder: one declarative plan, chunked and resumable.

Every dataset is enumerated in fixed-size chunks. A chunk is done when its
histogram file exists and its summary file says it finished, so a killed run
costs at most the chunk in flight. `status` prints the whole ladder; `run N`
executes up to N pending chunks in the fixed order (nothing is skipped, nothing
is reordered) and rewrites the manifest after each one.

Order is the order of PLAN below, which is the order the work was asked for.
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
MANIFEST = os.path.join(OUT, "manifest.json")
INDEX = os.path.join(ROOT, "data", "records_index.tsv")

# name, kind, argv builder, total configs, chunk size
PLAN = [
    # ---- two colours, rule RL, period 104, cap 5,000,000, grid 4096 ----
    dict(name="n2_k1", ncol=2, k=1, rule="RL", period=104, cap=5000000, grid=4096,
         total=2, chunk=2, note="two colours k=1, exhaustive"),
    dict(name="n2_k2", ncol=2, k=2, rule="RL", period=104, cap=5000000, grid=4096,
         total=16, chunk=16, note="two colours k=2, exhaustive"),
    dict(name="n2_k3", ncol=2, k=3, rule="RL", period=104, cap=5000000, grid=4096,
         total=512, chunk=512, note="two colours k=3, exhaustive"),
    dict(name="n2_k4", ncol=2, k=4, rule="RL", period=104, cap=5000000, grid=4096,
         total=65536, chunk=65536, note="two colours k=4, exhaustive"),
    dict(name="n2_k5", ncol=2, k=5, rule="RL", period=104, cap=5000000, grid=4096,
         total=33554432, chunk=1300000, note="two colours k=5, exhaustive, cap 5,000,000"),
    # ---- three colours, k = 3, period 18, cap 20,000, grid 16384 ----
    dict(name="n3_k3_RRL", ncol=3, k=3, rule="RRL", period=18, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule RRL"),
    dict(name="n3_k3_LLR", ncol=3, k=3, rule="LLR", period=18, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule LLR"),
    # ---- three colours, k = 3, the six rules the earlier census skipped. Cap 20,000
    #      and grid 16384 as for LLR and RRL. Periods follow run_three_colour.sh: 1 for
    #      RRR and LLL, which turn the same way on every colour and never travel, and
    #      104 for the other four, the value that script has always used for them. ----
    dict(name="n3_k3_LLL", ncol=3, k=3, rule="LLL", period=1, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule LLL"),
    dict(name="n3_k3_RRR", ncol=3, k=3, rule="RRR", period=1, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule RRR"),
    dict(name="n3_k3_LRL", ncol=3, k=3, rule="LRL", period=104, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule LRL"),
    dict(name="n3_k3_LRR", ncol=3, k=3, rule="LRR", period=104, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule LRR"),
    dict(name="n3_k3_RLL", ncol=3, k=3, rule="RLL", period=104, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule RLL"),
    dict(name="n3_k3_RLR", ncol=3, k=3, rule="RLR", period=104, cap=20000, grid=16384,
         total=19683, chunk=19683, note="three colours k=3, exhaustive, rule RLR"),
    # ---- three colours, k = 4, period 18, cap 20,000, grid 16384 ----
    dict(name="n3_k4_RRL", ncol=3, k=4, rule="RRL", period=18, cap=20000, grid=16384,
         total=43046721, chunk=6000000, note="three colours k=4, exhaustive, rule RRL"),
    dict(name="n3_k4_LLR", ncol=3, k=4, rule="LLR", period=18, cap=20000, grid=16384,
         total=43046721, chunk=6000000, note="three colours k=4, exhaustive, rule LLR"),
    # ---- four colours, k = 3, cap 5,000, grid 16384 (recovered 19 Dec 2026: cap
    #      5,000 reproduces the published RRRL row exactly, 260,142 certified) ----
    dict(name="n4_k3_RRRL", ncol=4, k=3, rule="RRRL", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RRRL, cap 200,000"),
    dict(name="n4_k3_LLLR", ncol=4, k=3, rule="LLLR", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LLLR, cap 200,000"),
    dict(name="n4_k3_RLRL", ncol=4, k=3, rule="RLRL", period=104, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RLRL, cap 200,000"),
    dict(name="n4_k3_LRLR", ncol=4, k=3, rule="LRLR", period=104, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LRLR, cap 200,000"),
    dict(name="n4_k3_RRLR", ncol=4, k=3, rule="RRLR", period=384, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RRLR, cap 200,000"),
    dict(name="n4_k3_LLRL", ncol=4, k=3, rule="LLRL", period=384, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LLRL, cap 200,000"),
    # ---- four colours, k = 3, the ten rules the earlier census skipped. Cap
    #      200,000, grid 16384. Period 52 is carried over from the RRRL screen
    #      and is never exercised here: no configuration of any of these ten
    #      families certifies at cap 200,000, so no period decided anything.
    #      Two of them, LLLL and RRRR, are non-travelling for every one of
    #      their 262,144 configurations; the other eight are still travelling
    #      when the cap hits.
    dict(name="n4_k3_LLLL", ncol=4, k=3, rule="LLLL", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LLLL, cap 200,000"),
    dict(name="n4_k3_RRRR", ncol=4, k=3, rule="RRRR", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RRRR, cap 200,000"),
    dict(name="n4_k3_LLRR", ncol=4, k=3, rule="LLRR", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LLRR, cap 200,000"),
    dict(name="n4_k3_RRLL", ncol=4, k=3, rule="RRLL", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RRLL, cap 200,000"),
    dict(name="n4_k3_LRLL", ncol=4, k=3, rule="LRLL", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LRLL, cap 200,000"),
    dict(name="n4_k3_RLRR", ncol=4, k=3, rule="RLRR", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RLRR, cap 200,000"),
    dict(name="n4_k3_LRRL", ncol=4, k=3, rule="LRRL", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LRRL, cap 200,000"),
    dict(name="n4_k3_RLLR", ncol=4, k=3, rule="RLLR", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RLLR, cap 200,000"),
    dict(name="n4_k3_LRRR", ncol=4, k=3, rule="LRRR", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule LRRR, cap 200,000"),
    dict(name="n4_k3_RLLL", ncol=4, k=3, rule="RLLL", period=52, cap=200000, grid=16384,
         total=262144, chunk=262144, note="four colours k=3, exhaustive, rule RLLL, cap 200,000"),
    # ---- five colours, k = 3, period 68, cap 20,000, grid 16384 ----
    dict(name="n5_k3_RRRRL", ncol=5, k=3, rule="RRRRL", period=68, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRRRL (period 68)"),
    dict(name="n5_k3_LLLLR", ncol=5, k=3, rule="LLLLR", period=68, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLLLR (period 68)"),
    # ---- five colours, k = 3, the thirty rules the earlier census skipped. Cap 20,000
    #      and grid 16384 as for RRRRL and LLLLR, chunked 250,000 to match their eight
    #      chunks. Period 1 for RRRRR and LLLLL, which never travel (measured in
    #      results/five_colour_cap_raise.txt); 104 for the other twenty-eight, the
    #      inherited value that file names as inherited. Nothing in these thirty
    #      families certifies at this cap, so no period decides any onset here. ----
    dict(name="n5_k3_RRRRR", ncol=5, k=3, rule="RRRRR", period=1, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRRRR"),
    dict(name="n5_k3_RRRLR", ncol=5, k=3, rule="RRRLR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRRLR"),
    dict(name="n5_k3_RRRLL", ncol=5, k=3, rule="RRRLL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRRLL"),
    dict(name="n5_k3_RRLRR", ncol=5, k=3, rule="RRLRR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRLRR"),
    dict(name="n5_k3_RRLRL", ncol=5, k=3, rule="RRLRL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRLRL"),
    dict(name="n5_k3_RRLLR", ncol=5, k=3, rule="RRLLR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRLLR"),
    dict(name="n5_k3_RRLLL", ncol=5, k=3, rule="RRLLL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RRLLL"),
    dict(name="n5_k3_RLRRR", ncol=5, k=3, rule="RLRRR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLRRR"),
    dict(name="n5_k3_RLRRL", ncol=5, k=3, rule="RLRRL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLRRL"),
    dict(name="n5_k3_RLRLR", ncol=5, k=3, rule="RLRLR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLRLR"),
    dict(name="n5_k3_RLRLL", ncol=5, k=3, rule="RLRLL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLRLL"),
    dict(name="n5_k3_RLLRR", ncol=5, k=3, rule="RLLRR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLLRR"),
    dict(name="n5_k3_RLLRL", ncol=5, k=3, rule="RLLRL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLLRL"),
    dict(name="n5_k3_RLLLR", ncol=5, k=3, rule="RLLLR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLLLR"),
    dict(name="n5_k3_RLLLL", ncol=5, k=3, rule="RLLLL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule RLLLL"),
    dict(name="n5_k3_LRRRR", ncol=5, k=3, rule="LRRRR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRRRR"),
    dict(name="n5_k3_LRRRL", ncol=5, k=3, rule="LRRRL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRRRL"),
    dict(name="n5_k3_LRRLR", ncol=5, k=3, rule="LRRLR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRRLR"),
    dict(name="n5_k3_LRRLL", ncol=5, k=3, rule="LRRLL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRRLL"),
    dict(name="n5_k3_LRLRR", ncol=5, k=3, rule="LRLRR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRLRR"),
    dict(name="n5_k3_LRLRL", ncol=5, k=3, rule="LRLRL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRLRL"),
    dict(name="n5_k3_LRLLR", ncol=5, k=3, rule="LRLLR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRLLR"),
    dict(name="n5_k3_LRLLL", ncol=5, k=3, rule="LRLLL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LRLLL"),
    dict(name="n5_k3_LLRRR", ncol=5, k=3, rule="LLRRR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLRRR"),
    dict(name="n5_k3_LLRRL", ncol=5, k=3, rule="LLRRL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLRRL"),
    dict(name="n5_k3_LLRLR", ncol=5, k=3, rule="LLRLR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLRLR"),
    dict(name="n5_k3_LLRLL", ncol=5, k=3, rule="LLRLL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLRLL"),
    dict(name="n5_k3_LLLRR", ncol=5, k=3, rule="LLLRR", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLLRR"),
    dict(name="n5_k3_LLLRL", ncol=5, k=3, rule="LLLRL", period=104, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLLRL"),
    dict(name="n5_k3_LLLLL", ncol=5, k=3, rule="LLLLL", period=1, cap=20000, grid=16384,
         total=1953125, chunk=250000, note="five colours k=3, exhaustive, rule LLLLL"),
]

BIN = os.path.join(ROOT, "build", "onset_a")


def chunks(d):
    n = (d["total"] + d["chunk"] - 1) // d["chunk"]
    out = []
    for i in range(n):
        lo = i * d["chunk"]
        hi = min((i + 1) * d["chunk"], d["total"])
        pre = os.path.join(OUT, d["name"], "c%03d" % i)
        out.append((i, lo, hi, pre))
    return out


def done(pre):
    """A chunk is finished only when its histogram, its summary AND its
    per-configuration records are on disk. The records are what make the
    certificates and the completion/drift histograms possible, so a chunk from
    an older run that has no records counts as unfinished."""
    return (os.path.exists(pre + "_hist.bin") and os.path.exists(pre + "_summary.txt")
            and os.path.exists(pre + "_records.csv"))


def hist_only(pre):
    return (os.path.exists(pre + "_hist.bin") and os.path.exists(pre + "_summary.txt")
            and not os.path.exists(pre + "_records.csv"))


def tail_cfgs(name):
    """sub-ranges written by tail.py, for a dataset whose ladder chunks were too
    slow to finish inside one call; they are part of the same enumeration."""
    d = os.path.join(OUT, name)
    tot = 0
    if not os.path.isdir(d):
        return 0
    for f in os.listdir(d):
        m = __import__("re").match(r"tail_(\d+)_(\d+)_hist\.bin$", f)
        if m:
            tot += int(m.group(2)) - int(m.group(1))
    return tot


def published_rows(name):
    """Configurations of one family that the committed index says are shipped.

    out/ is gitignored, so a fresh clone has no manifest and every family would
    otherwise read "not started" while the census is in fact published as release
    assets, apart from the two chunks that ship in data/. data/records_index.tsv is
    committed, so it is the state a reader can see without running anything.
    """
    if not os.path.isfile(INDEX):
        return 0
    rows = 0
    with open(INDEX) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 4 and parts[0] == name:
                rows += int(parts[3]) - 1  # rows counts the header line
    return rows


def status():
    man = {"datasets": []}
    for d in PLAN:
        ch = chunks(d)
        ndone = sum(1 for i, lo, hi, pre in ch if done(pre))
        nhist = sum(1 for i, lo, hi, pre in ch if done(pre) or hist_only(pre))
        cfgs = sum(hi - lo for i, lo, hi, pre in ch if done(pre)) + tail_cfgs(d["name"])
        pub = published_rows(d["name"])
        if pub >= d["total"]:
            cfgs, ndone = d["total"], len(ch)
        elif cfgs >= d["total"]:
            ndone = len(ch)
        man["datasets"].append(dict(name=d["name"], note=d["note"], rule=d["rule"],
                                    total=d["total"], chunks=len(ch), chunks_done=ndone,
                                    configs_done=cfgs, published=pub,
                                    complete=(ndone == len(ch))))
        if ndone == len(ch):
            state = ("COMPLETE, published in data/records_index.tsv" if pub >= d["total"]
                     else "COMPLETE, chunks in out/")
        elif nhist == len(ch):
            state = "HIST ONLY, no certificates"
        elif ndone:
            state = "in progress"
        elif pub:
            state = f"PARTIAL, {pub:,} configurations published"
        else:
            state = "not started"
        print(f"{d['name']:<14} {cfgs:>12,} / {d['total']:>12,} configs  "
              f"{ndone:>4}/{len(ch):<4} chunks  {state}")
    os.makedirs(OUT, exist_ok=True)
    with open(MANIFEST, "w") as f:
        json.dump(man, f, indent=1)
    return man


def run_one(only=None):
    for d in PLAN:
        if only and d["name"] not in only:
            continue
        for i, lo, hi, pre in chunks(d):
            if done(pre):
                continue
            os.makedirs(os.path.dirname(pre), exist_ok=True)
            cmd = [BIN, "enum", str(d["ncol"]), str(d["k"]), str(lo), str(hi),
                   str(d["cap"]), str(d["period"]), str(d["grid"]), pre, "0", "2", d["rule"]]
            t0 = time.time()
            r = subprocess.run(cmd, capture_output=True, text=True)
            dt = time.time() - t0
            print(f"{d['name']} chunk {i} [{lo},{hi}) {dt:.1f}s rc={r.returncode} {r.stdout.strip()}")
            if r.returncode != 0:
                print(r.stderr.strip()[:400])
                return 1
            status()
            return 0
    print("ladder complete")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] == "status":
        status()
    elif sys.argv[1] == "run":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        only = sys.argv[3:] or None
        for _ in range(n):
            if run_one(only) != 0:
                break
    else:
        print(__doc__)
