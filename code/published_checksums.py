#!/usr/bin/env python3
"""Hash the published histograms, not a working copy of them.

`code/toolkit.py` writes results_checksums.json from the histograms it builds in
out/ during an analysis run, and those are headerless `s,count` files. The
histograms this repository actually publishes are written by
code/hist_from_records.py, which puts a six-line provenance header on every file
and names the first column `onset`. The two are different files with different
hashes, and the toolkit-era hashes were once recorded here under the published
filenames, which made a claim of byte-identity with the external repository look
verified when it was not.

This script hashes the files that ship:

    python3 code/published_checksums.py        # rewrites results/results_checksums.json

Nothing here recomputes a histogram; it reads results/hist_onset_<family>.csv and
records what is on disk. Run it after any histogram is rebuilt.
"""
import glob
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")


def read_hist(path):
    """Return bins, certified, na and max onset for one published histogram."""
    bins = certified = na = 0
    max_onset = None
    with open(path) as f:
        for line in f:
            if line.startswith("#") or line.startswith("onset,"):
                continue
            s, c = line.strip().split(",")
            c = int(c)
            bins += 1
            if s == "na":
                na = c
                continue
            certified += c
            if c and (max_onset is None or int(s) > max_onset):
                max_onset = int(s)
    return bins, certified, na, max_onset


def main():
    hashes, report = {}, {}
    for path in sorted(glob.glob(os.path.join(RESULTS, "hist_onset_*.csv"))):
        family = os.path.basename(path)[len("hist_onset_"):-len(".csv")]
        bins, certified, na, max_onset = read_hist(path)
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        hashes[family] = digest
        report[family] = {"bins": bins, "certified": certified, "na": na,
                          "max_onset": max_onset, "sha256_csv": digest}
    out = os.path.join(RESULTS, "results_checksums.json")
    with open(out, "w") as f:
        json.dump({"hashes": hashes, "results": report}, f, indent=1, sort_keys=True)
    print(f"{len(hashes)} histograms hashed into {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
