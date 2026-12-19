#!/usr/bin/env python3
"""Paired window comparison for the k = 6 open-plane sample.

Reads two per-rule CSVs written by k6_pair_sample at two step windows over the
same rule set, checks the pairing, and writes the transition table, the
per-window aggregates and a pilot onset histogram.

Usage:
  python3 k6_paired_window.py OUT.txt CSV_12K CSV_60K
"""
import sys
from collections import Counter

BINS = [(0, 100), (100, 1000), (1000, 2000), (2000, 4000), (4000, 8000),
        (8000, 10000), (10000, 10794), (10795, 10**9)]


def load(path):
    rows = []
    with open(path) as f:
        head = f.readline().strip().split(",")
        for line in f:
            v = line.strip().split(",")
            if len(v) != len(head):
                continue
            d = dict(zip(head, v))
            rows.append({k: int(d[k]) for k in head})
    return rows


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return None
    if n % 2:
        return float(s[n // 2])
    return 0.5 * (s[n // 2 - 1] + s[n // 2])


def quantile(xs, q):
    s = sorted(xs)
    if not s:
        return None
    i = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return s[i]


def agg(rows, label):
    n = len(rows)
    settled = [r for r in rows if r["settled"]]
    nonint = [r for r in rows if r["nonint"]]
    hw = [r for r in rows if r["highway"]]
    onsets = [r["onset"] for r in settled if r["onset"] >= 0]
    out = []
    out.append(f"  {label}")
    out.append(f"    rules                    {n}")
    out.append(f"    settled                  {len(settled)}  ({len(settled)/n:.4f})")
    out.append(f"    non-interacting          {len(nonint)}  ({len(nonint)/n:.4f})")
    out.append(f"    highway                  {len(hw)}  ({len(hw)/n:.4f})")
    out.append(f"    not settled              {n - len(settled)}  ({(n-len(settled))/n:.4f})")
    out.append(f"    median cells             {median([r['cells'] for r in rows])}")
    out.append(f"    median radius            {median([r['radius'] for r in rows])}")
    if onsets:
        out.append(f"    onset min / median / max {min(onsets)} / {quantile(onsets,0.5)} / {max(onsets)}")
        out.append(f"    onset 99th percentile    {quantile(onsets,0.99)}")
    out.append(f"    periods at the 200 cap   {sum(1 for r in settled if r['period'] == 200)}")
    return "\n".join(out)


def hist(rows, label):
    n = len(rows)
    lines = [f"  {label}"]
    counts = Counter()
    for r in rows:
        if not r["settled"] or r["onset"] < 0:
            counts["not settled"] += 1
            continue
        for lo, hi in BINS:
            if lo <= r["onset"] <= hi:
                counts[f"{lo}-{hi if hi < 10**9 else 'inf'}"] += 1
                break
    for lo, hi in BINS:
        key = f"{lo}-{hi if hi < 10**9 else 'inf'}"
        c = counts.get(key, 0)
        lines.append(f"    onset {key:>14}  {c:>6}  ({c/n:.4f})")
    c = counts.get("not settled", 0)
    lines.append(f"    {'not settled':>20}  {c:>6}  ({c/n:.4f})")
    return "\n".join(lines)


def main():
    out_path, p12, p60 = sys.argv[1], sys.argv[2], sys.argv[3]
    a, b = load(p12), load(p60)

    L = []
    L.append("k = 6 OPEN PLANE: PAIRED STEP-WINDOW SAMPLE, 12,000 AND 60,000 STEPS")
    L.append("=" * 74)
    L.append("")
    L.append("DESIGN")
    L.append(f"  rules        {len(a)} drawn systematically, rule = 12345 + 38221*i")
    L.append("  stride       38,221 is odd and not a multiple of 3, so it is coprime with")
    L.append("               191,102,976 = 2^18 x 3^6: the sample never repeats a rule and")
    L.append("               the last draw stays inside the space (191,079,124 < 191,102,976)")
    L.append("  pairing      both windows run the same rule list; the pairing check below")
    L.append("               compares the two rule columns element by element")
    L.append("  protocol     unchanged from the census: 6 colours, turn in N,L,U,R x next")
    L.append("               in 0..5, unbounded lattice all colour 0, ant at (0,0) facing")
    L.append("               East, period p = 1..200 searched over the last 1,200 steps,")
    L.append("               onset reported one below the last matching index")
    L.append("  window       12,000 steps is the census window; 60,000 is five times it")
    L.append("  excluded     rule 534,735 is not in this sample and is not part of this")
    L.append("               evidence; its single-rule cap raise stands on its own")
    L.append("")

    same = [x["rule"] for x in a] == [x["rule"] for x in b]
    L.append("PAIRING CHECK")
    L.append(f"  rule lists identical: {same}")
    L.append(f"  distinct rules in the sample: {len({x['rule'] for x in a})}")
    L.append("")

    L.append("PER-WINDOW AGGREGATES")
    L.append(agg(a, "12,000 steps"))
    L.append(agg(b, "60,000 steps"))
    L.append("")

    # paired transitions
    ia = {x["rule"]: x for x in a}
    ib = {x["rule"]: x for x in b}
    keys = [x["rule"] for x in a]
    stable = moved = broke = newly = neither = 0
    nonint_flip = 0
    hw_gain = hw_loss = 0
    newly_onsets = []
    moved_examples = []
    broke_examples = []
    for k in keys:
        x, y = ia[k], ib[k]
        s1, s2 = x["settled"] == 1, y["settled"] == 1
        if s1 and s2:
            if x["onset"] == y["onset"] and x["period"] == y["period"]:
                stable += 1
            else:
                moved += 1
                if len(moved_examples) < 8:
                    moved_examples.append((k, x["onset"], x["period"], y["onset"], y["period"]))
        elif s1 and not s2:
            broke += 1
            if len(broke_examples) < 8:
                broke_examples.append((k, x["onset"], x["period"]))
        elif not s1 and s2:
            newly += 1
            newly_onsets.append(y["onset"])
        else:
            neither += 1
        if x["nonint"] == 1 and y["nonint"] == 0:
            nonint_flip += 1
        if x["highway"] == 0 and y["highway"] == 1:
            hw_gain += 1
        if x["highway"] == 1 and y["highway"] == 0:
            hw_loss += 1

    n = len(keys)
    L.append("PAIRED TRANSITIONS, SAME RULE AT BOTH WINDOWS")
    L.append(f"  settled at both, same onset and period      {stable:>6}  ({stable/n:.4f})")
    L.append(f"  settled at both, onset or period moved      {moved:>6}  ({moved/n:.4f})")
    L.append(f"  settled at 12k, NOT settled at 60k          {broke:>6}  ({broke/n:.4f})")
    L.append(f"  NOT settled at 12k, settled at 60k          {newly:>6}  ({newly/n:.4f})")
    L.append(f"  not settled at either window                {neither:>6}  ({neither/n:.4f})")
    L.append(f"  non-interacting at 12k, interacting at 60k  {nonint_flip:>6}  ({nonint_flip/n:.4f})")
    L.append(f"  highway gained at 60k                       {hw_gain:>6}")
    L.append(f"  highway lost at 60k                         {hw_loss:>6}")
    L.append("")
    if moved_examples:
        L.append("  examples where the window moved the onset or period:")
        for k, o1, p1, o2, p2 in moved_examples:
            L.append(f"    rule {k:<10} onset {o1} -> {o2}, period {p1} -> {p2}")
    if broke_examples:
        L.append("  examples settled at 12k but not at 60k (the 12k period was a")
        L.append("  transient regularity that later broke):")
        for k, o1, p1 in broke_examples:
            L.append(f"    rule {k:<10} 12k onset {o1}, period {p1}")
    if newly_onsets:
        newly_onsets.sort()
        L.append(f"  onsets of the {newly} rules that settle only after 12,000 steps:")
        L.append(f"    min {newly_onsets[0]}, median {median(newly_onsets)}, "
                 f"max {newly_onsets[-1]}, above 10,794: {sum(1 for o in newly_onsets if o > 10794)}")
    L.append("")

    L.append("PILOT ONSET HISTOGRAM (settled rules only, count per bin)")
    L.append(hist(a, "12,000 steps"))
    L.append(hist(b, "60,000 steps"))
    L.append("")
    L.append("LIMITS")
    L.append("  - a systematic sample, not a random one: it bounds nothing outside itself")
    L.append("  - the period search is still capped at p <= 200, so a rule settling into a")
    L.append("    longer period reads as not settled at both windows")
    L.append("  - at 60,000 steps the onset scan can reach at most about 58,799, so that is")
    L.append("    the observation limit of the wider window, not a bound on the rule space")
    L.append("  - non-interacting is measured per window (distinct cells >= steps), so it is")
    L.append("    a window property, not a property of the rule")

    text = "\n".join(L) + "\n"
    with open(out_path, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
