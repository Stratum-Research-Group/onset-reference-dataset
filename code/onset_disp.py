#!/usr/bin/env python3
"""Displacement-convention onset for one configuration.

This is the second onset definition used in this programme, kept separate on
purpose. The certificate implementations (onset_a.c, onset_b.c) define the onset
on the TURN trace: s = last step at which t[n] differs from t[n+P], with P the
rule's highway period. This script defines it on the POSITION trace instead:
search a period p in 1..pmax over the last `win` steps, take the p whose
displacement relation holds across that window, then walk backwards to the last
index at which the relation fails.

The two definitions agree on the period and the drift and differ in the onset by
about one period. On the reference configuration (two colours, k = 6, config
53917996390) the turn convention gives 1866 and this one gives 1968, a gap of
102, which is one period less two steps.

Conventions are the same as onset_a.c: the k by k box is centred on the ant, the
ant starts at (0,0) facing north, a step reads the colour under the ant, turns by
the rule for that colour, repaints the cell with colour (c+1) mod ncol and moves
one cell forward. Configuration index: digit i in base ncol is the colour of cell
(xmin + i%k, ymin + i/k) with xmin = ymin = -(k/2).

Usage:
  python3 onset_disp.py <ncol> <k> <cfg> [cap] [rule] [win] [pmax]

  python3 onset_disp.py 2 6 53917996390 12000 RL
"""
import sys

DX = [0, 1, 0, -1]     # 0 = north, then clockwise
DY = [1, 0, -1, 0]


def cells_of(ncol, k, cfg):
    xmin = ymin = -(k // 2)
    cells = {}
    c = cfg
    for i in range(k * k):
        v = c % ncol
        c //= ncol
        if v:
            cells[(xmin + i % k, ymin + i // k)] = v
    return cells


def run(ncol, k, cfg, cap=12000, rule="RL", win=1200, pmax=200):
    turn = []
    for ch in rule:
        turn.append(1 if ch == "R" else 3)
    if len(turn) != ncol:
        raise SystemExit("rule string must have one letter per colour")
    grid = cells_of(ncol, k, cfg)
    x = y = d = 0
    px = [0] * (cap + 1)
    py = [0] * (cap + 1)
    for n in range(1, cap + 1):
        c = grid.get((x, y), 0)
        d = (d + turn[c]) & 3
        grid[(x, y)] = (c + 1) % ncol
        x += DX[d]
        y += DY[d]
        px[n] = x
        py[n] = y
    per = 0
    odx = ody = 0
    base = cap - win
    for p in range(1, min(pmax, win // 3 - 1) + 1):
        dx = px[cap] - px[cap - p]
        dy = py[cap] - py[cap - p]
        i = cap - p
        ok = True
        while i > base:
            if px[i] - px[i - p] != dx or py[i] - py[i - p] != dy:
                ok = False
                break
            i -= 1
        if ok:
            per, odx, ody = p, dx, dy
            break
    onset = -1
    if per:
        fs = cap - per
        while fs >= per and px[fs] - px[fs - per] == odx and py[fs] - py[fs - per] == ody:
            fs -= 1
        onset = fs
    return per, onset, odx, ody


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    ncol = int(sys.argv[1])
    k = int(sys.argv[2])
    cfg = int(sys.argv[3])
    cap = int(sys.argv[4]) if len(sys.argv) > 4 else 12000
    rule = sys.argv[5] if len(sys.argv) > 5 else "RL"
    win = int(sys.argv[6]) if len(sys.argv) > 6 else 1200
    pmax = int(sys.argv[7]) if len(sys.argv) > 7 else 200
    per, onset, dx, dy = run(ncol, k, cfg, cap, rule, win, pmax)
    print("cfg=%d ncol=%d k=%d cap=%d rule=%s" % (cfg, ncol, k, cap, rule))
    print("period=%d onset=%d drift=(%d,%d) settled=%s"
          % (per, onset, dx, dy, "yes" if per else "no"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
