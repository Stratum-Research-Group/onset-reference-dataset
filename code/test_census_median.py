#!/usr/bin/env python3
"""Regression test for the median fields of the k = 6 open-plane census.

The shipped census computes its two medians as

    med = 0.5 * (all[count/2 - 1] + all[count/2])

which is right for an even count, wrong for an odd count, and out of bounds for
count = 1 (it reads all[-1]).

This test builds the census from source, runs it on small blocks, and compares
every scalar field against an independent Python simulation of the same
protocol. It fails on the shipped source for count = 1 and for any odd count,
and passes once the median is computed properly.

Usage:
  python3 test_census_median.py                      # build from the gates zip
  python3 test_census_median.py --source FILE.c      # build from a source file
  python3 test_census_median.py --patched            # apply the median fix first
Exit status 0 if every case passes, 1 otherwise.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

DX = [1, 0, -1, 0]
DY = [0, 1, 0, -1]
DEFAULT_ZIP = "/downloads/wvns-20261216-0005-k6-gates.zip"
ZIP_MEMBER = "code/k6census_openplane.c"

FIX_OLD = """    double med_cells = 0.5 * (all_nvis[count/2 - 1] + all_nvis[count/2]);
    double med_rad   = 0.5 * (all_maxr[count/2 - 1] + all_maxr[count/2]);"""
FIX_NEW = """    double med_cells = median_u16(all_nvis, count);
    double med_rad   = median_u16(all_maxr, count);"""
FIX_HELPER = """static double median_u16(const uint16_t *a, long n) {
    if (n <= 0) return 0.0;
    if (n & 1) return (double)a[n / 2];
    return 0.5 * ((double)a[n / 2 - 1] + (double)a[n / 2]);
}

int main(int argc, char **argv) {"""


def decode(rule):
    turn, nxt = [], []
    rem = rule
    for _ in range(6):
        dig = rem % 24
        rem //= 24
        turn.append(dig // 6)
        nxt.append(dig % 6)
    return turn, nxt


def simulate(rule, T=12000, win=1200, pmax=200):
    """Independent implementation of the census protocol for one rule."""
    turn, nxt = decode(rule)
    cells = {}
    x = y = d = 0
    maxr = 0
    px = [0] * (T + 1)
    py = [0] * (T + 1)
    for step in range(1, T + 1):
        c = cells.get((x, y), 0)
        cells[(x, y)] = nxt[c]
        d = (d + turn[c]) & 3
        x += DX[d]
        y += DY[d]
        px[step] = x
        py[step] = y
        maxr = max(maxr, abs(x), abs(y))
    nvis = len(cells)
    nonint = nvis >= T
    per = 0
    odx = ody = 0
    base = T - win
    for p in range(1, min(pmax, win // 3 - 1) + 1):
        ddx = px[T] - px[T - p]
        ddy = py[T] - py[T - p]
        i = T - p
        ok = True
        while i > base:
            if px[i] - px[i - p] != ddx or py[i] - py[i - p] != ddy:
                ok = False
                break
            i -= 1
        if ok:
            per, odx, ody = p, ddx, ddy
            break
    onset = -1
    if per > 0:
        fs = T - per
        while fs >= per and px[fs] - px[fs - per] == odx and py[fs] - py[fs - per] == ody:
            fs -= 1
        onset = fs
    highway = per > 0 and (odx != 0 or ody != 0) and not nonint
    return dict(cells=nvis, radius=maxr, period=per, onset=onset,
                dx=odx, dy=ody, settled=per > 0, nonint=nonint, highway=highway)


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return None
    if n % 2:
        return float(s[n // 2])
    return 0.5 * (s[n // 2 - 1] + s[n // 2])


def expected(start, count):
    per_rule = [simulate(start + i) for i in range(count)]
    hw = [r for r in per_rule if r["highway"]]
    onsets = [r["onset"] for r in hw]
    periods = [r["period"] for r in hw]
    best_onset = max(onsets) if onsets else -1
    best_period = max(periods) if periods else -1
    arg_onset = -1
    arg_period = -1
    for i, r in enumerate(per_rule):
        if r["highway"] and r["onset"] == best_onset and arg_onset < 0:
            arg_onset = start + i
        if r["highway"] and r["period"] == best_period and arg_period < 0:
            arg_period = start + i
    return dict(
        non_interacting_count=sum(1 for r in per_rule if r["nonint"]),
        settled_count=sum(1 for r in per_rule if r["settled"]),
        highway_count=len(hw),
        median_cells=median([r["cells"] for r in per_rule]),
        median_radius=median([r["radius"] for r in per_rule]),
        max_highway_onset_within_12k=best_onset,
        argmax_highway_onset_rule=arg_onset,
        max_highway_period_le_200=best_period,
        argmax_highway_period_rule=arg_period,
    )


def prepare_source(args, tmp):
    if args.source:
        src = args.source
        text = open(src).read()
    else:
        with zipfile.ZipFile(DEFAULT_ZIP) as z:
            text = z.read(ZIP_MEMBER).decode()
        src = "(zip member %s)" % ZIP_MEMBER
    if args.patched:
        if FIX_OLD not in text:
            sys.exit("patch target not found in %s; the source has changed" % src)
        text = text.replace(FIX_OLD, FIX_NEW)
        text = text.replace("int main(int argc, char **argv) {", FIX_HELPER, 1)
    out = os.path.join(tmp, "census_under_test.c")
    with open(out, "w") as f:
        f.write(text)
    return out, src


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source")
    ap.add_argument("--patched", action="store_true")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="census_median_test.")
    try:
        src_path, src_label = prepare_source(args, tmp)
        binary = os.path.join(tmp, "census")
        build = subprocess.run(["gcc", "-O3", "-fopenmp", "-o", binary, src_path],
                               capture_output=True, text=True)
        if build.returncode != 0:
            print("BUILD FAILED\n" + build.stderr)
            return 1

        cases = [(534735, 1), (534735, 3), (534735, 4), (100000000, 2)]
        print("source: %s%s" % (src_label, "  [median patched]" if args.patched else ""))
        print("protocol: 12,000 steps, win 1,200, p <= 200\n")
        failures = 0
        for start, count in cases:
            out = subprocess.run([binary, "--threads", "1", "--start", str(start),
                                  "--count", str(count)], capture_output=True, text=True)
            if out.returncode != 0:
                print("case start=%d count=%d: RUN FAILED %s" % (start, count, out.stderr))
                failures += 1
                continue
            got = json.loads(out.stdout)
            exp = expected(start, count)
            bad = []
            for k, v in exp.items():
                g = got.get(k)
                if isinstance(v, float):
                    if g is None or abs(g - v) > 1e-9:
                        bad.append((k, g, v))
                elif g != v:
                    bad.append((k, g, v))
            head = "case start=%d count=%d: " % (start, count)
            if bad:
                failures += 1
                print(head + "FAIL")
                for k, g, v in bad:
                    print("   %-32s census %-12s independent %-12s" % (k, g, v))
            else:
                print(head + "PASS")
        print("\n%d of %d cases failed" % (failures, len(cases)))
        return 1 if failures else 0
    finally:
        if not args.keep:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
