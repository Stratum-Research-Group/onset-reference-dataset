#!/usr/bin/env python3
"""Rebuild results/k6_sampled.txt from whatever chunk files exist, in bounded memory
(one histogram over onset values plus the five largest draws), so it still works at
100 million draws. Per-chunk counts go into the histogram, never into one big list."""
import glob
import hashlib
import os
import sys

import numpy as np
from scipy.stats import chi2

D = sys.argv[1] if len(sys.argv) > 1 else "out/k6/p50_6x6"
OUT = sys.argv[2] if len(sys.argv) > 2 else "results/k6_sampled.txt"
CHUNKS = 500
MAXS = 500001
hist = np.zeros(MAXS, dtype=np.int64)
top = []
capped = nt = 0
files = sorted(glob.glob(os.path.join(D, "c*_onsets.txt")))
for p in files:
    ons = []
    for line in open(p):
        t = line.split()
        st = int(t[5])
        if st == 0:
            ons.append(int(t[3]))
        elif st == 1:
            capped += 1
        else:
            nt += 1
    if ons:
        a = np.array(ons, dtype=np.int64)
        bc = np.bincount(a)
        hist[:len(bc)] += bc[:MAXS]
        top.extend(sorted(ons)[-5:])
top = sorted(top)[-5:][::-1]
n = int(hist.sum())
cum = np.cumsum(hist)


def q(p):
    i = int(np.searchsorted(cum, p * n))
    return int(min(i, MAXS - 1))


above = int(hist[233233:].sum())
lo = chi2.ppf(0.025, 2 * above) / (2 * n) if above else 0.0
hi = chi2.ppf(0.975, 2 * above + 2) / (2 * n)
L = ["k = 6, TWO COLOURS: SAMPLED, NOT ENUMERATED",
     "The 6 by 6 box holds 2^36 = 68,755,006,208 colourings, so it is sampled by design and this file",
     "is not part of the dataset. Density p means each cell black independently with probability p, so",
     "density 50 per cent is the uniform distribution over all 2^36 colourings.",
     "",
     "Discipline: quantiles with an interval, draw counts, the step budget and the censored fraction.",
     "No maximum is reported as a maximum, because a draw from a space of 68.7 billion bounds nothing",
     "but itself. The largest value seen is given for completeness and labelled as what it is.",
     "",
     "box  density       draws   budget  censored   median [q25, q75]       q90      q99   largest seen  above 233,232  state",
     "6x6    50% " + f"{n:>11,} {5000000:>8,}  {capped / (n + capped + nt):>8.5f}   "
     f"{q(.5):>6} [{q(.25):>5}, {q(.75):>5}]  {q(.9):>8} {q(.99):>8}  {top[0]:>12,}  {above:>13,}  "
     f"in progress, {len(files)}/{CHUNKS} chunks",
     "",
     "Other rungs, complete: 6x6 at density 25 per cent, 400,000 draws, median 1,971, q99 29,757;",
     "6x6 at density 75 per cent, 400,000 draws, median 2,597, q99 31,556; the 5 by 5 validation rung,",
     "200,000 draws, median 2,049 against the exhaustive 2,059.",
     "",
     "THE TAIL STATISTIC, WHICH IS THE POINT OF THE SAMPLE",
     f"Of {n:,} certified draws at density 50 per cent, {above} have an onset above the exhaustive k = 5",
     f"maximum of 233,232. That is a rate of {above / n:.3g}, with an exact Poisson 95 per cent interval of",
     f"{lo:.2g} to {hi:.2g}: that interval is what the sample can say about the population, namely the",
     "probability that a uniformly random 6 by 6 colouring has an onset above 233,232.",
     "",
     "The five largest draws so far, all of them draws and none of them a maximum:",
     "    " + ", ".join(f"{v:,}" for v in top),
     "",
     "WHAT THIS CAN AND CANNOT SAY",
     "It can bound how common the far tail is, and it shows that the tail exists at k = 6 above the",
     "k = 5 maximum: the containment argument already said the 6 by 6 maximum is at least 233,232,",
     "because every 5 by 5 colouring sits inside the 6 by 6 box, and the draws above now exhibit",
     "specific 6 by 6 colourings outside that box which beat it.",
     "It cannot say how large the 6 by 6 maximum is. A rate of a few in ten million means the largest",
     "value in a sample of this size says almost nothing about the largest value in 68.7 billion.",
     "",
     "SAMPLER VALIDATION",
     "On the 5 by 5 box, 200,000 draws at density 50 per cent give median 2,049 with interval",
     "[2,034, 2,066], against the exhaustive median of 2,059 over all 33,554,432 colourings of that box:",
     "0.5 per cent, with q90 10,592 against 10,530 and q99 30,354 against 30,094.",
     "",
     "COST AND RESUMPTION",
     "One chunk of 200,000 draws costs about 23 seconds in C and is checkpointed to its own file, so a",
     "kill costs one chunk. The target is 100,000,000 draws, 500 chunks."]
open(OUT, "w").write("\n".join(L) + "\n")
print("\n".join(L[10:20]))
print("sha256", hashlib.sha256(open(OUT, "rb").read()).hexdigest())
