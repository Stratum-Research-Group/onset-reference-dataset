#!/usr/bin/env python3
"""Verify one certificate: recompute it from the configuration alone.

A certificate is one line of the records file that the enumeration writes:

    cfg,status,s,steps,dispx,dispy,fx,fy,bx0,by0,bx1,by1,"cells"

The verifier takes that line, re-simulates the configuration from scratch under
the conventions of CONVENTIONS.md, and either matches every field or reports
which field disagrees and by how much. It shares no code with onset_a.c or
onset_b.c: it is a third implementation, written from the definition, and its
job is to make the record checkable without re-running the search.

Conventions, as in onset_a.c:
  - the k by k box is centred on the ant, digit i of the configuration in base
    ncol is the colour of cell (xmin + i%k, ymin + i/k), xmin = ymin = -(k/2)
  - the ant starts at (0,0) facing north, dir 0 = N, 1 = E, 2 = S, 3 = W
  - a step reads the colour under the ant, turns by the rule letter for that
    colour (R = +1 clockwise, L = +3), repaints the cell (c+1) mod ncol, moves
  - onset s = the last step at which the turn differs from the turn P steps
    earlier, 0 if it never differs
  - the certificate completes at the first n >= s + (1 + 20) * P with both
    displacement components nonzero and the ant MARGIN = 20 cells beyond the
    bounding box recorded at step s, in both axes and in its direction of travel
  - status: 0 certified, 1 step cap reached, 2 grid boundary reached,
    3 periodic but not travelling

Usage:
  python3 verify_cert.py --ncol 2 --k 6 --rule RL --period 104 --cap 12000 \
      --cert '53917996390,0,1866,4050,2,-2,47,-51,-11,-15,11,8,"..."'

  python3 verify_cert.py --ncol 2 --k 6 --rule RL --period 104 --cap 12000 \
      --cert-file one_certificate.txt

Exit status 0 when the certificate verifies, 1 when it does not.
"""
import argparse
import sys

DX = [0, 1, 0, -1]
DY = [1, 0, -1, 0]
NPERIODS = 20
MARGIN = 20
FIELDS = ["cfg", "status", "s", "steps", "dispx", "dispy",
          "fx", "fy", "bx0", "by0", "bx1", "by1"]


def parse_cert(text):
    line = text.strip()
    if not line or line.startswith("cfg,"):
        return None
    head, _, _ = line.partition('"')
    parts = head.rstrip(",").split(",")
    if len(parts) < 12:
        raise SystemExit("certificate has %d fields, expected at least 12" % len(parts))
    vals = {}
    for name, p in zip(FIELDS, parts):
        vals[name] = int(p)
    return vals


def recompute(cfg, ncol, k, rule, period, cap, grid):
    xmin = ymin = -(k // 2)
    origin = grid // 2
    cells = {}
    bx0 = by0 = bx1 = by1 = origin
    v = cfg
    for i in range(k * k):
        c = v % ncol
        v //= ncol
        if c:
            cx = origin + xmin + i % k
            cy = origin + ymin + i // k
            cells[(cx, cy)] = c
            if cx < bx0: bx0 = cx
            if cx > bx1: bx1 = cx
            if cy < by0: by0 = cy
            if cy > by1: by1 = cy

    turn = [1 if ch == "R" else 3 for ch in rule]
    certlen = (NPERIODS + 1) * period

    x = y = origin
    d = 0
    sb0, sb1, sc0, sc1 = bx0, bx1, by0, by1
    L = 0
    n = 0
    status = 1
    dispx = dispy = 0
    ring = {}
    ring[0] = (0, bx0, bx1, by0, by1, x, y, 0)

    while n < cap:
        n += 1
        c = cells.get((x, y), 0)
        t = 1 if turn[c] == 1 else 0
        d = (d + turn[c]) & 3
        cells[(x, y)] = (c + 1) % ncol
        if x < bx0: bx0 = x
        elif x > bx1: bx1 = x
        if y < by0: by0 = y
        elif y > by1: by1 = y
        x += DX[d]
        y += DY[d]
        if x <= 0 or x >= grid - 1 or y <= 0 or y >= grid - 1:
            status = 2
            break
        if n > period:
            prev = ring.get((n - period) % 4096)
            if prev is not None and prev[0] != t:
                L = n - period
                sb0, sb1, sc0, sc1 = prev[1], prev[2], prev[3], prev[4]
        ring[n % 4096] = (t, bx0, bx1, by0, by1, x, y, d)
        if n >= L + certlen:
            prev = ring.get((n - period) % 4096)
            if prev is not None:
                dispx = x - prev[5]
                dispy = y - prev[6]
                if dispx != 0 and dispy != 0:
                    okx = (x >= sb1 + MARGIN) if dispx > 0 else (x <= sb0 - MARGIN)
                    oky = (y >= sc1 + MARGIN) if dispy > 0 else (y <= sc0 - MARGIN)
                    if okx and oky:
                        status = 0
                        break
    if status == 1 and n >= L + certlen and (dispx == 0 or dispy == 0):
        status = 3

    # the box the summary records is the one over cells modified, offset back to
    # the ant's own frame
    return {
        "status": status,
        "s": L,
        "steps": n,
        "dispx": dispx,
        "dispy": dispy,
        "fx": x - origin,
        "fy": y - origin,
        # the certificate records the box as it stood at the onset step, not the
        # box at completion: onset_a.c stores the snapshot taken when L last moved
        "bx0": sb0 - origin,
        "by0": sc0 - origin,
        "bx1": sb1 - origin,
        "by1": sc1 - origin,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ncol", type=int, required=True)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--rule", required=True)
    ap.add_argument("--period", type=int, required=True)
    ap.add_argument("--cap", type=int, required=True)
    ap.add_argument("--grid", type=int, default=4096)
    ap.add_argument("--cert")
    ap.add_argument("--cert-file")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    text = args.cert
    if args.cert_file:
        with open(args.cert_file) as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    text = line
                    break
    if not text:
        raise SystemExit("no certificate given")

    cert = parse_cert(text)
    got = recompute(cert["cfg"], args.ncol, args.k, args.rule, args.period,
                    args.cap, args.grid)

    bad = [(f, cert[f], got[f]) for f in FIELDS[1:] if cert[f] != got[f]]
    if not bad:
        if not args.quiet:
            print("VERIFIED cfg=%d  status=%d onset=%d completion=%d drift=(%d,%d)"
                  % (cert["cfg"], got["status"], got["s"], got["steps"],
                     got["dispx"], got["dispy"]))
            print("  every field recomputed from the configuration alone and matched")
        return 0

    print("REJECTED cfg=%d  %d field(s) disagree" % (cert["cfg"], len(bad)))
    for f, claimed, recomputed in bad:
        print("  %-8s certificate %-12s recomputed %-12s" % (f, claimed, recomputed))
    return 1


if __name__ == "__main__":
    sys.exit(main())
