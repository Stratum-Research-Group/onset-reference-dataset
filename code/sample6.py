#!/usr/bin/env python3
"""k = 6 two colours, sampled by design: 2^36 = 68,755,006,208 configurations.

Resumable by construction: the draws are cut into chunks of 200,000, each chunk
writes its own onset file, and a chunk is skipped once its file exists. A killed
run costs one chunk, never the whole sample. `status` prints the manifest.

Discipline, the same as the board sweep: quantiles, sample counts, the step budget
and the censored fraction are reported; no maximum is reported as a maximum, since
a draw from 2^36 bounds nothing but itself. The one maximum-shaped statement that
is allowed is the containment one: every 5 by 5 colouring sits inside the 6 by 6
box, so the k = 6 maximum is at least the exhaustive k = 5 maximum of 233,232, and
that is a fact about the boxes rather than about the sample.
"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "k6")
BIN = os.path.join(ROOT, "build", "onset_s")
CHUNK = 200000
CAP = 5000000
SEED = 20261214
PLAN = [
    dict(name="p50_6x6", W=6, H=6, dens=50, chunks=500, note="uniform over 2^36, density 50 per cent; 100,000,000 draws when complete"),
    dict(name="p25_6x6", W=6, H=6, dens=25, chunks=2, note="density 25 per cent"),
    dict(name="p75_6x6", W=6, H=6, dens=75, chunks=2, note="density 75 per cent"),
    dict(name="valid_5x5_p50", W=5, H=5, dens=50, chunks=1, note="sampler validation on the 5 by 5 box"),
]


def chunkfile(d, i):
    return os.path.join(OUT, d["name"], f"c{i:03d}_onsets.txt")


def run_chunk(d, i):
    os.makedirs(os.path.dirname(chunkfile(d, i)), exist_ok=True)
    tmp = chunkfile(d, i) + ".part"
    with open(tmp, "w") as fh:
        r = subprocess.run([BIN, str(d["W"]), str(d["H"]), str(d["dens"]), str(CHUNK),
                            str(SEED + i), str(CAP), "104", "finite", "4000000", "RL"],
                           stdout=fh, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        print("chunk failed:", r.stderr[:200]); os.remove(tmp); return False
    os.replace(tmp, chunkfile(d, i))
    print(f"{d['name']} chunk {i} done  {r.stderr.strip()}")
    return True


def load(d):
    ons, cens, nt = [], 0, 0
    for i in range(d["chunks"]):
        p = chunkfile(d, i)
        if not os.path.exists(p):
            continue
        for line in open(p):
            t = line.split()
            st = int(t[5])
            if st == 0: ons.append(int(t[3]))
            elif st == 1: cens += 1
            else: nt += 1
    return np.array(ons, dtype=float), cens, nt


def summarise(d):
    a, cens, nt = load(d)
    if len(a) == 0:
        return None
    rng = np.random.default_rng(SEED)
    boots = [np.median(rng.choice(a, len(a))) for _ in range(200)]
    return dict(name=d["name"], note=d["note"], box=f"{d['W']}x{d['H']}", density_pct=d["dens"],
                draws=int(len(a) + cens + nt), certified=int(len(a)), capped=cens, nontrav=nt,
                cap=CAP, median=float(np.median(a)), median_ci=[float(np.quantile(boots, .025)), float(np.quantile(boots, .975))],
                q25=float(np.quantile(a, .25)), q75=float(np.quantile(a, .75)),
                q90=float(np.quantile(a, .9)), q99=float(np.quantile(a, .99)),
                censored_fraction=round(cens / (len(a) + cens + nt), 5),
                largest_in_sample=int(a.max()), above_k5_maximum=int((a > 233232).sum()))


def status():
    man = []
    for d in PLAN:
        done = sum(1 for i in range(d["chunks"]) if os.path.exists(chunkfile(d, i)))
        s = summarise(d)
        man.append(dict(name=d["name"], note=d["note"], chunks=d["chunks"], chunks_done=done,
                        draws_planned=d["chunks"] * CHUNK,
                        draws_done=done * CHUNK, summary=s,
                        complete=(done == d["chunks"])))
        print(f"{d['name']:<16} {done}/{d['chunks']} chunks  {done*CHUNK:>9,} draws  "
              f"{'COMPLETE' if done == d['chunks'] else 'in progress'}")
        if s:
            print(f"    median {s['median']:.0f} ci [{s['median_ci'][0]:.0f},{s['median_ci'][1]:.0f}]  "
                  f"q90 {s['q90']:.0f}  q99 {s['q99']:.0f}  censored {s['censored_fraction']:.5f}  "
                  f"largest in sample {s['largest_in_sample']} (not a maximum)  above k5 max {s['above_k5_maximum']}")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    return man


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        status()
    elif cmd == "run":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        done = 0
        for d in PLAN:
            for i in range(d["chunks"]):
                if os.path.exists(chunkfile(d, i)):
                    continue
                if not run_chunk(d, i):
                    sys.exit(1)
                done += 1
                if done >= n:
                    status(); sys.exit(0)
        print("all chunks done"); status()
