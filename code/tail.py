#!/usr/bin/env python3
"""Run the remaining part of the two-colour k = 5 range in 500,000-configuration
sub-ranges, resumable by file name. Used when the machine is too slow for the
1,500,000 chunks of the ladder to finish inside one call."""
import os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "out", "n2_k5")
TOTAL, BASE = 33554432, 25500000
SUB = 500000
done = []
for f in os.listdir(D):
    m = re.match(r"tail_(\d+)_(\d+)_hist\.bin$", f)
    if m: done.append((int(m.group(1)), int(m.group(2))))
start = max([hi for lo, hi in done], default=BASE)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
print("resume at", start, "of", TOTAL)
for _ in range(n):
    if start >= TOTAL: print("done"); break
    hi = min(start + SUB, TOTAL)
    pre = os.path.join(D, f"tail_{start}_{hi}")
    r = subprocess.run([os.path.join(ROOT,"build","onset_a"),"enum","2","5",str(start),str(hi),
                        "5000000","104","4096",pre,"0","1","RL"], capture_output=True, text=True)
    print(f"[{start},{hi}) rc={r.returncode} {r.stdout.strip()}")
    if r.returncode != 0: print(r.stderr[:300]); break
    start = hi
print("now at", start, "remaining", TOTAL - start)
