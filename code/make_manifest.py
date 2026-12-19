#!/usr/bin/env python3
"""Write the dataset manifest: every file, its row count, its sha256, the schema
version, and the exact command that produced it.

A reader takes one file from results/ or out/, looks it up here, and knows what
made it, how many rows it has and what it should hash to.

Outputs:
  results/dataset_manifest.txt   human readable, one block per family
  results/dataset_manifest.json  the same, machine readable

Usage: python3 code/make_manifest.py
"""
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import ladder  # noqa: E402

SCHEMA = 2
RESULTS = os.path.join(ROOT, "results")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rows(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def main():
    man = {"schema": SCHEMA, "generated_by": "code/make_manifest.py",
           "onset_definition": "turn convention, last step at which t[n] differs from t[n+P]",
           "families": []}
    lines = ["ONSET REFERENCE DATASET MANIFEST",
             "schema %d. Every file below is listed with its row count, its sha256," % SCHEMA,
             "and the exact command that produced it. Row counts include the header line.",
             ""]
    for d in ladder.PLAN:
        chunks = sorted(glob.glob(os.path.join(ROOT, "out", d["name"], "c*_records.csv")))
        fam = {"name": d["name"], "ncol": d["ncol"], "k": d["k"], "rule": d["rule"],
               "period": d["period"], "cap": d["cap"], "grid": d["grid"],
               "total": d["total"], "note": d["note"], "chunks": [], "histograms": []}
        lines.append("FAMILY %s  ncol %d k %d rule %s period %d cap %d grid %d"
                     % (d["name"], d["ncol"], d["k"], d["rule"], d["period"], d["cap"], d["grid"]))
        lines.append("  %s" % d["note"])
        counted = 0
        wall = 0.0
        for rec in chunks:
            pre = rec[:-len("_records.csv")]
            summ = pre + "_summary.txt"
            n = rows(rec)
            counted += n - 1
            cmd = ("%s enum %d %d %d %d %d %d %d %s 0 2 %s"
                   % ("build/onset_a", d["ncol"], d["k"],
                      int(os.path.basename(pre)[1:]) * d["chunk"],
                      min((int(os.path.basename(pre)[1:]) + 1) * d["chunk"], d["total"]),
                      d["cap"], d["period"], d["grid"], pre, d["rule"]))
            entry = {"path": os.path.relpath(rec, ROOT), "rows": n, "sha256": sha(rec),
                     "command": cmd}
            fam["chunks"].append(entry)
            lines.append("  %-42s rows %8d  sha256 %s" % (entry["path"], n, entry["sha256"][:16] + "..."))
            if os.path.exists(summ):
                for line in open(summ):
                    if line.startswith("wall_s "):
                        wall += float(line.split()[1])
        fam["configs_counted"] = counted
        fam["wall_s"] = round(wall, 2)
        fam["complete"] = counted == d["total"]
        lines.append("  configurations counted %d of %d%s"
                     % (counted, d["total"], "" if counted == d["total"] else "  ** PARTIAL **"))
        lines.append("  measured wall time %.2f s over %d chunk(s)" % (wall, len(chunks)))
        for h in sorted(glob.glob(os.path.join(RESULTS, "hist_*_%s.csv" % d["name"]))):
            entry = {"path": os.path.relpath(h, ROOT), "rows": rows(h), "sha256": sha(h),
                     "command": "python3 code/hist_from_records.py %s" % d["name"]}
            fam["histograms"].append(entry)
            lines.append("  %-42s rows %8d  sha256 %s" % (entry["path"], entry["rows"], entry["sha256"][:16] + "..."))
        lines.append("")
        man["families"].append(fam)

    with open(os.path.join(RESULTS, "dataset_manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(RESULTS, "dataset_manifest.txt"), "w") as f:
        f.write(txt)
    print(txt[:1500])
    print("...")
    print("written: results/dataset_manifest.txt, results/dataset_manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
