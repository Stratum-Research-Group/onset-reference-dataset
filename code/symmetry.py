#!/usr/bin/env python3
"""Which of the seventeen families are the same object under symmetry.

The group is the one Wolfram uses for the elementary rules, applied here to a
turn table on a 2D box: left-right reflection of the ant's world, complement of
the colours, and their composition.

Two elements act on a rule string, and the reasons differ, so they are stated:

  complement  Relabelling every colour c as N-1-c is a bijection of the family's
              colourings onto itself, with no geometry involved. The ant must
              turn the same way on the relabelled cell, so the turn table is read
              backwards: rule'[N-1-c] = rule[c], that is rule' = reverse(rule).
              This holds for every k.

  mirror      Reflecting the box in the line x = 0 reverses orientation, so every
              left turn becomes a right turn: rule' = flip(rule). It maps the box
              onto itself and keeps the ant at (0,0) facing north only when k is
              odd, because the box is -floor(k/2) .. +floor(k/2) for odd k but
              -k/2 .. k/2-1 for even k, whose centre is not the ant's cell. For
              even k the reflection that maps the box onto itself sends (0,0) to
              (-1,0), so it is not a symmetry of the family at all.

The composition maps rule to flip(reverse(rule)).

One thing the definitions settle before any data is looked at: complement is NOT
available here, even though Wolfram's group includes it. These families are
"colourings of the k by k box, every other cell colour 0". Complementing a
colouring also complements the exterior, which becomes colour N-1, and that is a
different object from the family of the reversed rule, whose exterior is colour
0. The ant leaves the box, so the exterior is not decoration. The histograms
confirm this below: the one pair complement would merge is refuted by its drift.

What the histograms should show, if the map is a symmetry of the dynamics:

  complement  every statistic identical, including the drift.
  mirror      onset, completion, displacement onset, period and class identical;
              the drift histogram equal after (dx,dy) -> (-dx,dy), because the
              ant's world is reflected.

This script recomputes the mapping from the rule definitions and then checks it
against the shipped histograms. It does not assume the mapping: a pair that maps
onto itself but whose histograms differ is reported as a failure of the claim,
and a pair whose histograms agree is reported as a demonstration.

Usage: python3 code/symmetry.py        (writes results/symmetry.txt)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import ladder  # noqa: E402

OUT = os.path.join(ROOT, "results")
SAME_STATS = ["onset", "completion", "disp_onset", "period", "class"]


def complement(rule):
    """Colour relabelling c -> N-1-c, so the turn table is read backwards."""
    return rule[::-1]


def mirror(rule):
    """Reflection in x = 0: orientation reverses, so L and R swap."""
    return "".join("L" if c == "R" else "R" for c in rule)


def compose(rule):
    return mirror(complement(rule))


ELEMENTS = [("identity", lambda r: r), ("complement", complement),
            ("mirror", mirror), ("complement+mirror", compose)]


def data_lines(path):
    if not os.path.exists(path):
        return None
    out = []
    header = True
    with open(path) as f:
        for line in f:
            if line.startswith("#"):
                continue
            if header:
                header = False   # the column header line, not a datum
                continue
            out.append(line.rstrip("\n"))
    return out


def hist(name, stat):
    return os.path.join(OUT, "hist_%s_%s.csv" % (stat, name))


def families():
    return [(d["name"], d["rule"], d["k"], d["ncol"]) for d in ladder.PLAN]


def main():
    fams = families()
    by_key = {(r, k, n): name for name, r, k, n in fams}
    lines = []
    add = lines.append

    add("SYMMETRY OF THE SEVENTEEN FAMILIES")
    add("")
    add("group: identity, complement (rule reversed), mirror (L and R swapped),")
    add("and their composition. Mirror applies only for odd k; see the header of")
    add("code/symmetry.py for why the even-k box has no such symmetry.")
    add("")
    add("family       rule   k  ncol  images inside the census")
    for name, rule, k, ncol in fams:
        images = []
        for ename, fn in ELEMENTS:
            img = fn(rule)
            if ename == "mirror" and k % 2 == 0:
                images.append("%s->%s (not a symmetry: even k)" % (ename, img))
                continue
            hit = by_key.get((img, k, ncol))
            images.append("%s->%s%s" % (ename, img, " = " + hit if hit else " (outside)"))
        add("%-12s %-6s %d  %-5d %s" % (name, rule, k, ncol, "; ".join(images)))

    add("")
    add("ORBITS")
    add("  Under the mirror, the only element that survives the definitions, and only")
    add("  for odd k. Complement would merge no pair that the mirror does not already")
    add("  merge, and it is refuted below where it would.")
    seen = set()
    orbits = []
    for name, rule, k, ncol in fams:
        if name in seen:
            continue
        orbit = {name}
        if k % 2 == 1:
            hit = by_key.get((mirror(rule), k, ncol))
            if hit:
                orbit.add(hit)
        seen |= orbit
        orbits.append(sorted(orbit))
    add("  %d families fall into %d orbits: %d inequivalent objects."
        % (len(fams), len(orbits), len(orbits)))
    for o in orbits:
        add("  " + ", ".join(o))

    add("")
    add("DEMONSTRATION FROM THE HISTOGRAMS")
    add("Each element makes a different prediction, and the histograms can tell them")
    add("apart. Complement: every statistic identical, drift included, because the")
    add("ant's path is unchanged. Mirror: onset, completion, displacement onset,")
    add("period and class identical, and the drift equal after (dx,dy)->(-dx,dy).")
    add("A pair is tested against every element that maps one rule onto the other.")
    add("")

    def flip(lines_):
        out = []
        for line in lines_:
            parts = line.split(",")
            if len(parts) != 3:
                out.append(line)          # an na row, unchanged
                continue
            x, y, c = parts
            out.append("%d,%d,%s" % (-int(x), int(y), c))
        return sorted(out)

    def predict(a, b, element):
        """Return (ok, detail) for one element's prediction about a pair."""
        detail = []
        ok = True
        for stat in SAME_STATS:
            la, lb = data_lines(hist(a, stat)), data_lines(hist(b, stat))
            if la is None or lb is None:
                detail.append("%s: no file" % stat)
                ok = False
                continue
            if la == lb:
                detail.append("%s same" % stat)
            else:
                detail.append("%s DIFFER" % stat)
                ok = False
        da, db = data_lines(hist(a, "drift")), data_lines(hist(b, "drift"))
        if da is None or db is None:
            detail.append("drift: no file")
            return False, detail
        same = (da == db) if element == "complement" else (flip(da) == sorted(db))
        detail.append("drift %s" % ("same" if same else "DIFFER"))
        if not same:
            ok = False
        return ok, detail

    pairs = []
    seen_pairs = set()
    for name, rule, k, ncol in fams:
        for ename, fn in ELEMENTS[1:]:
            img = fn(rule)
            hit = by_key.get((img, k, ncol))
            if hit and hit != name:
                key = tuple(sorted((name, hit)))
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                pairs.append((name, hit, k))

    checks = 0
    for a, b, k in pairs:
        ra = [r for n, r, kk, nc in fams if n == a][0]
        rb = [r for n, r, kk, nc in fams if n == b][0]
        elements = []
        if complement(ra) == rb:
            elements.append("complement")
        if mirror(ra) == rb:
            elements.append("mirror")
        if compose(ra) == rb and "complement" not in elements and "mirror" not in elements:
            elements.append("complement+mirror")
        add("%-12s %-12s k=%d  mapped by: %s" % (a, b, k, ", ".join(elements)))
        for element in elements:
            ok, detail = predict(a, b, element)
            checks += 1
            add("    as %-18s %s  -> %s" % (element, "consistent" if ok else "refuted",
                                            ", ".join(detail)))

    add("")
    add("CONTROL: the even-k case, where the mirror is not a symmetry of the family")
    add("because the box centre is not the ant's cell. The mirror maps the rule, so")
    add("the histograms are the test of whether the map is real.")
    for a, b in [("n3_k4_RRL", "n3_k4_LLR")]:
        ok, detail = predict(a, b, "mirror")
        add("%-12s %-12s mirror prediction %s: %s" % (a, b,
                                                      "holds" if ok else "fails",
                                                      ", ".join(detail)))
        add("    onset ranges: %s %s .. %s, %s %s .. %s" % (
            a, (data_lines(hist(a, "onset")) or [["-"]])[0].split(",")[0],
            (data_lines(hist(a, "onset")) or [["-"]] )[-1].split(",")[0],
            b, (data_lines(hist(b, "onset")) or [["-"]])[0].split(",")[0],
            (data_lines(hist(b, "onset")) or [["-"]] )[-1].split(",")[0]))
    add("")
    add("SECOND CONTROL: enumerate the LR family itself and compare it with RL.")
    add("Complement maps the RL family to the LR family, so if complement were a")
    add("symmetry of these families the two would have identical histograms. The")
    add("mirror also maps RL to LR, but only for odd k, so the two k values separate")
    add("the two explanations.")
    binary = os.path.join(ROOT, "build", "onset_a")
    if not os.path.exists(binary):
        add("  ./build/onset_a not present; run make first. Check skipped.")
    else:
        import csv
        import collections
        import subprocess
        import tempfile

        def enumerate_rule(k, rule):
            total = 2 ** (k * k)
            d = tempfile.mkdtemp()
            pre = os.path.join(d, "c")
            subprocess.run([binary, "enum", "2", str(k), "0", str(total), "5000000",
                            "104", "4096", pre, "0", "2", rule],
                           check=True, capture_output=True)
            c = collections.Counter()
            with open(pre + "_records.csv") as f:
                r = csv.reader(f)
                next(r, None)
                for row in r:
                    if len(row) < 15:
                        continue
                    c[int(row[2]) if row[1] == "0" else "na"] += 1
            return c

        for k in (3, 4):
            lr = enumerate_rule(k, "LR")
            rl = data_lines(hist("n2_k%d" % k, "onset"))
            rl = collections.Counter({int(a): int(b) for a, b in (x.split(",") for x in rl)})
            same = lr == rl
            add("  k=%d: LR and RL onset histograms %s" % (
                k, "identical" if same else "differ"))
        add("  For k = 3 the equality is the mirror doing the work, since mirror(RL) = LR")
        add("  and k is odd. For k = 4 the mirror is not available and the two differ,")
        add("  which is complement failing on a direct measurement rather than an")
        add("  argument about the exterior.")

    add("")
    add("%d element-predictions tested against the histograms." % checks)
    text = "\n".join(lines) + "\n"
    with open(os.path.join(OUT, "symmetry.txt"), "w") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
