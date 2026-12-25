#!/usr/bin/env python3
"""A stated sample of certificates, drawn from the published record files.

Run it where the record files are: the release assets unpacked into data/ (the
repository itself carries data/records_index.tsv, the manifest, and only the two
chunks that ship in data/).

The rule, in full: for each family, order its chunks by chunk number and
concatenate their data rows (the header line of each chunk is dropped). With n
data rows in the family, take the rows at positions floor(i * (n - 1) / 7) for
i = 0..7, that is the first row, the last row and six evenly spaced rows
between them. Eight rows per family, chosen by position alone, no randomness.

Writes results/certificates_sample.csv (family, position, certificate line) and
results/certificates_sample_rule.txt (the rule above, with the counts it used).

    python3 code/sample_certificates.py
"""
import gzip
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "data", "records_index.tsv")
OUT = os.path.join(ROOT, "results", "certificates_sample.csv")
RULE = os.path.join(ROOT, "results", "certificates_sample_rule.txt")
TAKE = 8


def families():
    """family -> [(chunk_number, path, data_rows)] in chunk order."""
    fam = {}
    with open(INDEX) as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 8:
                continue
            name, chunk, path, rows = parts[0], parts[1], parts[2], int(parts[3])
            num = int(chunk.lstrip("c"))
            fam.setdefault(name, []).append((num, os.path.join(ROOT, path), rows - 1))
    for name in fam:
        fam[name].sort()
    return fam


def main():
    fam = families()
    rows_out = []
    rule = ["The sampling rule, in full.", "",
            "For each family, the chunks are ordered by chunk number and their data rows",
            "concatenated, each chunk's header line dropped. With n data rows in the",
            "family, the sample is the rows at positions floor(i * (n - 1) / 7) for",
            "i = 0..7: the first row, the last row, and six evenly spaced rows between",
            "them. Eight rows per family, chosen by position alone, no randomness.", "",
            "This is a sample. It is not a census and it establishes nothing about the",
            "rows it does not contain; the exhaustive claim rests on the records files",
            "themselves, which hold every configuration.", "",
            "family       data rows  positions taken"]
    for name in sorted(fam):
        chunks = fam[name]
        n = sum(c[2] for c in chunks)
        targets = sorted({(i * (n - 1)) // (TAKE - 1) for i in range(TAKE)})
        got = {}
        base = 0
        for num, path, cnt in chunks:
            want = [t for t in targets if base <= t < base + cnt]
            if not want:
                base += cnt
                continue
            with gzip.open(path, "rt") as f:
                f.readline()
                for j, line in enumerate(f):
                    pos = base + j
                    if pos in want:
                        got[pos] = line.rstrip("\n")
                        if len(got) == len(want) + len([t for t in targets if t < base]):
                            break
            base += cnt
        for t in targets:
            if t in got:
                rows_out.append((name, t, got[t]))
        rule.append("%-12s %10d  %s" % (name, n, ",".join(str(t) for t in targets)))

    with open(OUT, "w") as f:
        f.write("family,position,certificate\n")
        for name, pos, line in rows_out:
            f.write("%s,%d,%s\n" % (name, pos, line))
    with open(RULE, "w") as f:
        f.write("\n".join(rule) + "\n")
    print("%d rows from %d families -> %s" % (len(rows_out), len(fam), OUT))
    print("rule -> %s" % RULE)


if __name__ == "__main__":
    sys.exit(main())
