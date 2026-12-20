#!/usr/bin/env python3
"""Replace boundary rows with the unbounded implementation's verdict.

Implementation A enumerates on a dense grid, so a configuration that wanders far
without ever certifying runs out of grid and is reported as status 2, boundary.
That is a property of the grid, not of the configuration. Implementation B has no
grid, so it can run the same configuration to the cap and say whether it settled.

For every row A marked boundary, this reads B's verdict at the same cap:

  B says capped    the row becomes status 1, cap, with B's onset, step count,
                   drift, final position and box, and na,na for the displacement
                   detector, exactly as A writes a capped row itself.
  B says certified the row cannot be written here: A's run stopped early, and the
                   displacement detector's period and displacement onset are not
                   computed by B. Such rows are counted and reported, not guessed.

Usage:
  python3 code/splice_cap.py <records.csv> <b_list_output.txt> <out.csv>
"""
import sys


def read_b(path):
    out = {}
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) != 14:
                continue
            out[int(p[0])] = dict(status=int(p[1]), s=int(p[2]), steps=int(p[3]),
                                  dispx=int(p[4]), dispy=int(p[5]), fx=int(p[6]), fy=int(p[7]),
                                  bx0=int(p[8]), by0=int(p[9]), bx1=int(p[10]), by1=int(p[11]))
    return out


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    rec, bfile, out = argv
    b = read_b(bfile)
    n_boundary = n_capped = n_cert = n_other = n_kept = 0
    with open(rec) as f, open(out, "w") as g:
        for line in f:
            if line.startswith("cfg,"):
                g.write(line)
                continue
            row = line.rstrip("\n").split(",")
            if len(row) < 15 or int(row[1]) != 2:
                n_kept += 1
                g.write(line)
                continue
            cfg = int(row[0])
            n_boundary += 1
            r = b.get(cfg)
            if r is None:
                n_other += 1
                g.write(line)
                continue
            if r["status"] == 1:
                n_capped += 1
                g.write("%d,1,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,na,na,cap\n" % (
                    cfg, r["s"], r["steps"], r["dispx"], r["dispy"], r["fx"], r["fy"],
                    r["bx0"], r["by0"], r["bx1"], r["by1"]))
            elif r["status"] == 0:
                n_cert += 1
                g.write(line)
            else:
                n_other += 1
                g.write(line)
    print("rows kept %d, boundary rows %d: capped %d, certified %d, unresolved %d"
          % (n_kept, n_boundary, n_capped, n_cert, n_other))
    if n_cert:
        print("STOP: %d boundary rows certify under the unbounded implementation; "
              "they need the displacement detector and are not written" % n_cert)
    return 1 if n_cert else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
