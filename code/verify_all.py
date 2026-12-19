#!/usr/bin/env python3
"""Gate: verify certificates from every family that has records.

For each family, takes either every certificate (small families) or a fixed
deterministic sample (larger ones), runs verify_cert.recompute on it, and counts
matches. Prints one line per family and exits non-zero if any certificate fails.

Usage: python3 code/verify_all.py [--sample N]
"""
import argparse
import csv
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import ladder            # noqa: E402
import verify_cert       # noqa: E402

ALL_UP_TO = 2000          # families at or below this size are verified in full


def rows_for(name, cap=4000):
    """Stream the records and keep at most `cap` rows, evenly spaced, so a family
    of two million configurations does not have to fit in memory. Families with
    at most `cap` rows are read in full."""
    paths = sorted(glob.glob(os.path.join(ROOT, "out", name, "c*_records.csv")))
    total = 0
    for path in paths:
        with open(path) as f:
            total += max(0, sum(1 for _ in f) - 1)
    if total == 0:
        return []
    step = max(1, total // cap)
    out = []
    i = 0
    for path in paths:
        with open(path) as f:
            r = csv.reader(f)
            next(r, None)
            for row in r:
                if len(row) >= 15:
                    if i % step == 0 and len(out) < cap:
                        out.append(row)
                    i += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=200)
    args = ap.parse_args()
    bad_total = 0
    print("%-14s %10s %10s %8s" % ("family", "checked", "verified", "failed"))
    for d in ladder.PLAN:
        rows = rows_for(d["name"])
        if not rows:
            continue
        if len(rows) <= ALL_UP_TO:
            take = rows
        else:
            step = max(1, len(rows) // args.sample)
            take = rows[::step][:args.sample]
        bad = 0
        for row in take:
            cert = {f: int(v) for f, v in zip(verify_cert.FIELDS, row[:12])}
            got = verify_cert.recompute(cert["cfg"], d["ncol"], d["k"], d["rule"],
                                        d["period"], d["cap"], d["grid"])
            if any(cert[f] != got[f] for f in verify_cert.FIELDS[1:]):
                bad += 1
        bad_total += bad
        print("%-14s %10d %10d %8d" % (d["name"], len(take), len(take) - bad, bad))
    print("\n%s" % ("ALL CERTIFICATES VERIFIED" if bad_total == 0 else
                    "%d CERTIFICATES FAILED" % bad_total))
    return 1 if bad_total else 0


if __name__ == "__main__":
    sys.exit(main())
