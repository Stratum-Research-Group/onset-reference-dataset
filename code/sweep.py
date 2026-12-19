#!/usr/bin/env python3
"""Board-size sweep, ascending by board area, one rung at a time.

This is the sampled half and it is not part of the dataset. Each rung draws random
two-colour colourings at a stated density, runs the same certificate as everything
else with a stated step budget, and reports the median and upper quantiles of the
onset with a bootstrap interval, plus the fraction of runs that hit the budget.
A maximum is not reported above k = 5: a draw from a space of 2^area bounds nothing
but itself. Rungs at k <= 5 are also enumerated exhaustively, and the sampler is
validated against those numbers (see results/sweep_validation.txt).
"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "sweep")
BIN = os.path.join(ROOT, "build", "onset_s")
RUNGS = [(1,1),(2,2),(3,3),(4,4),(5,5),(6,6),(8,8),(16,16),(32,32),(64,64),
         (128,128),(256,256),(512,512),(1024,1024),(2048,2048),(4096,4096),
         (8192,8192),(10000,10000),(10000,1000000)]
CAP = 200000
DENS = 50
SEED = 20261214

def samples_for(area):
    if area <= 256: return 2000
    if area <= 4096: return 2000
    if area <= 65536: return 1000
    if area <= 1048576: return 500
    if area <= 16777216: return 200
    return 50

def quant(a, q):
    return float(np.quantile(a, q)) if len(a) else None

def run_rung(W, H):
    area = W * H
    ns = samples_for(area)
    mode = "finite" if area <= 4000000 else "hash"
    cmd = [BIN, str(W), str(H), str(DENS), str(ns), str(SEED), str(CAP), "104", mode, "4000000", "RL"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    ons, capped, nontrav = [], 0, 0
    for line in r.stdout.splitlines():
        p = line.split()
        st = int(p[5])
        if st == 0: ons.append(int(p[3]))
        elif st == 1: capped += 1
        else: nontrav += 1
    ons = np.array(ons, dtype=float)
    rng = np.random.default_rng(SEED)
    boots = [np.median(rng.choice(ons, len(ons))) for _ in range(200)] if len(ons) > 1 else []
    rec = dict(W=W, H=H, area=area, density_pct=DENS, samples=ns, cap=CAP, mode=mode,
               certified=int(len(ons)), capped=int(capped), nontravelling=int(nontrav),
               median=quant(ons, .5), q25=quant(ons, .25), q75=quant(ons, .75),
               q90=quant(ons, .9), q99=quant(ons, .99),
               median_ci=[float(np.quantile(boots, .025)), float(np.quantile(boots, .975))] if boots else None,
               censored_fraction=round(capped / ns, 4),
               max_of_sample=(int(ons.max()) if len(ons) else None))
    with open(os.path.join(OUT, f"rung_{W}x{H}.json"), "w") as f:
        json.dump(rec, f, indent=1)
    return rec

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    done = 0
    for W, H in RUNGS:
        p = os.path.join(OUT, f"rung_{W}x{H}.json")
        if os.path.exists(p):
            continue
        rec = run_rung(W, H)
        print(f"{W}x{H:<8} area {rec['area']:>12,}  samples {rec['samples']:>5}  "
              f"certified {rec['certified']:>5}  censored {rec['censored_fraction']:.3f}  "
              f"median {rec['median']}  q90 {rec['q90']}  q99 {rec['q99']}")
        done += 1
        if done >= n:
            break
    if done == 0:
        print("sweep complete")
