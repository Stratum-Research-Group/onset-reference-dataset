#!/usr/bin/env python3
"""Merge the enumerator's chunk outputs, then run the analytic toolkit
(PCA, exact Sobol first/second order, exact mutual information, exact Morris
elementary effects, k-means) over the configuration spaces.

Every table is written to out/ as text; pca_output.txt holds the PCA tables.
Fixed seeds: k-means seed 20261214.
"""
import glob
import hashlib
import json
import os
import sys

import numpy as np

OUT = "out"


def read_stats(path):
    d = {}
    for line in open(path):
        p = line.split()
        if not p:
            continue
        key = p[0]
        if key in ("ncol", "k", "D", "NB", "npairs", "cnt"):
            d[key] = int(p[1])
        elif key in ("sum_s", "sum_s2", "sum_s3"):
            d[key] = float(p[1])
        else:
            d[key] = np.array([float(x) for x in p[1:]])
    return d


def merge_stats(paths):
    acc = None
    for p in paths:
        s = read_stats(p)
        if acc is None:
            acc = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in s.items()}
        else:
            for k, v in s.items():
                if k in ("ncol", "k", "D", "NB", "npairs"):
                    continue
                acc[k] = acc[k] + v
    return acc


def hist_csv(bins, path):
    with open(path, "w") as f:
        f.write("s,count\n")
        for s in np.nonzero(bins)[0]:
            f.write(f"{int(s)},{int(bins[s])}\n")
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load_hist(path, cap):
    a = np.fromfile(path, dtype=np.uint64)
    return a


def sobol_tables(st):
    D, NCOL, cnt = st["D"], st["ncol"], st["cnt"]
    mean = st["sum_s"] / cnt
    V = st["sum_s2"] / cnt - mean * mean
    fo_sum = st["fo_sum"].reshape(D, NCOL)
    fo_cnt = st["fo_cnt"].reshape(D, NCOL)
    S1 = np.zeros(D)
    for i in range(D):
        v = 0.0
        for lv in range(NCOL):
            if fo_cnt[i, lv]:
                m = fo_sum[i, lv] / fo_cnt[i, lv]
                v += fo_cnt[i, lv] / cnt * (m - mean) ** 2
        S1[i] = v / V if V > 0 else 0.0
    pairs = []
    po_sum = st["po_sum"].reshape(-1, NCOL, NCOL)
    po_cnt = st["po_cnt"].reshape(-1, NCOL, NCOL)
    p = 0
    for i in range(D):
        for j in range(i + 1, D):
            v = 0.0
            for a in range(NCOL):
                for b in range(NCOL):
                    if po_cnt[p, a, b]:
                        m = po_sum[p, a, b] / po_cnt[p, a, b]
                        v += po_cnt[p, a, b] / cnt * (m - mean) ** 2
            Sij = v / V if V > 0 else 0.0
            pairs.append((i, j, Sij, Sij - S1[i] - S1[j]))
            p += 1
    return mean, V, S1, pairs


def mi_table(st):
    D, NCOL, NB, cnt = st["D"], st["ncol"], st["NB"], st["cnt"]
    c = st["mi_cnt"].reshape(D, NCOL, NB).astype(float)
    pv = c.sum(axis=2, keepdims=True) / cnt
    pb = c.sum(axis=1, keepdims=True) / cnt
    with np.errstate(divide="ignore", invalid="ignore"):
        term = c / cnt * np.log2((c / cnt) / (pv * pb))
    term = np.nan_to_num(term, nan=0.0, posinf=0.0, neginf=0.0)
    return term.sum(axis=(1, 2)), pb.squeeze(axis=1)


def pca_table(st):
    D, cnt = st["D"], st["cnt"]
    F = st["sum_f"] / cnt
    C = st["sum_ff"].reshape(D, D) / cnt - np.outer(F, F)
    w, v = np.linalg.eigh(C)
    idx = np.argsort(w)[::-1]
    w = w[idx]
    v = v[:, idx]
    tot = w.sum()
    return w, v, tot, F


def cellname(i, k):
    xmin = -(k // 2)
    return f"({xmin + i % k},{xmin + i // k})"


def analyse(name, statpaths, k, outfile):
    st = merge_stats(statpaths)
    mean, V, S1, pairs = sobol_tables(st)
    mi, pbin = mi_table(st)
    w, v, tot, F = pca_table(st)
    lines = []
    lines.append(f"DATASET {name}   configurations {st['cnt']}   cells {k*k}   colours {st['ncol']}")
    lines.append(f"mean onset {mean:.3f}   variance {V:.3f}   sd {V**0.5:.3f}")
    lines.append("")
    lines.append("PCA over the configuration space (features = cell colour, scaled to [0,1])")
    lines.append("component  eigenvalue  share  cumulative   largest loadings (cell:loading)")
    cum = 0.0
    for c in range(min(8, len(w))):
        cum += w[c] / tot
        order = np.argsort(-np.abs(v[:, c]))[:5]
        load = ", ".join(f"{cellname(i, k)}:{v[i, c]:+.3f}" for i in order)
        lines.append(f"{c+1:9d}  {w[c]:10.4f}  {w[c]/tot:5.3f}  {cum:10.3f}   {load}")
    lines.append("")
    lines.append("Sobol, exact over the whole population (variance of the conditional mean / total)")
    order = np.argsort(-S1)
    lines.append("first order, top 10 cells:")
    for i in order[:10]:
        lines.append(f"  cell {cellname(int(i), k)}  S1 {S1[i]:.5f}")
    lines.append(f"  sum of first-order indices {S1.sum():.4f}")
    lines.append("second order, top 10 pairs by interaction (S_ij - S_i - S_j):")
    pairs.sort(key=lambda t: -t[3])
    for i, j, Sij, inter in pairs[:10]:
        lines.append(f"  cells {cellname(i, k)} x {cellname(j, k)}  S_ij {Sij:.5f}  interaction {inter:+.5f}")
    lines.append("")
    lines.append("Mutual information with the onset bin (bits), top 10 cells")
    order = np.argsort(-mi)
    for i in order[:10]:
        lines.append(f"  cell {cellname(int(i), k)}  MI {mi[i]:.5f}")
    lines.append(f"  onset-bin entropy {-(pbin[pbin>0]*np.log2(pbin[pbin>0])).sum():.4f} bits over {len(pbin)} bins")
    txt = "\n".join(lines) + "\n"
    with open(f"{OUT}/{outfile}", "w") as f:
        f.write(txt)
    return txt


def morris_exact(csvpath, k, ncol, outfile, name):
    """Exact one-at-a-time elementary effects over the full population, from the
    per-configuration records of an exhaustive pass."""
    import csv as _csv
    s = {}
    with open(csvpath) as f:
        r = _csv.reader(f)
        next(r)
        for row in r:
            s[int(row[0])] = int(row[2])
    keys = np.array(sorted(s))
    vals = np.array([s[c] for c in keys], dtype=np.float64)
    D = k * k
    lines = [f"MORRIS (exact one-at-a-time over the full population)  dataset {name}",
             "cell  mean_EE  mean_abs_EE  sd_EE  n"]
    for i in range(D):
        # for two colours: pairs (cfg without bit i, cfg with bit i)
        lo = keys & ~(1 << i)
        hi = keys | (1 << i)
        sel = (keys & (1 << i)) != 0
        idx = {c: j for j, c in enumerate(keys)}
        ee = []
        for c in keys[sel]:
            other = c & ~(1 << i)
            if other in idx:
                ee.append(vals[idx[c]] - vals[idx[other]])
        ee = np.array(ee, dtype=np.float64)
        lines.append(f"{cellname(i,k):>8s}  {ee.mean():9.3f}  {np.abs(ee).mean():10.3f}  {ee.std():9.3f}  {len(ee)}")
    with open(f"{OUT}/{outfile}", "w") as f:
        f.write("\n".join(lines) + "\n")
    return "\n".join(lines)


def kmeans_report(csvpath, k, outfile, name, ncomp=6, kk=8, seed=20261214):
    import csv as _csv
    s = {}
    with open(csvpath) as f:
        r = _csv.reader(f)
        next(r)
        for row in r:
            s[int(row[0])] = int(row[2])
    keys = np.array(sorted(s))
    X = np.array([[(c >> i) & 1 for i in range(k * k)] for c in keys], dtype=np.float64)
    y = np.array([s[c] for c in keys], dtype=np.float64)
    Xc = X - X.mean(axis=0)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    Z = Xc @ Vt[:ncomp].T
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(10):
        cent = Z[rng.choice(len(Z), kk, replace=False)]
        for _ in range(50):
            d = ((Z[:, None, :] - cent[None, :, :]) ** 2).sum(axis=2)
            lab = d.argmin(axis=1)
            new = np.array([Z[lab == c].mean(axis=0) if (lab == c).any() else cent[c] for c in range(kk)])
            if np.allclose(new, cent):
                break
            cent = new
        inertia = ((Z - cent[lab]) ** 2).sum()
        if best is None or inertia < best[0]:
            best = (inertia, lab.copy(), cent.copy())
    inertia, lab, cent = best
    lines = [f"K-MEANS (k={kk}, on the first {ncomp} principal components, seed {seed})  dataset {name}",
             f"total inertia {inertia:.1f}",
             "cluster  n     onset_mean  onset_median  onset_max  black_cells_mean  centroid_top3"]
    for c in range(kk):
        m = lab == c
        if not m.any():
            continue
        order = np.argsort(-np.abs(cent[c]))[:3]
        top = ", ".join(f"PC{int(o)+1}:{cent[c][o]:+.2f}" for o in order)
        lines.append(f"{c:7d}  {m.sum():6d}  {y[m].mean():10.1f}  {np.median(y[m]):12.1f}  {y[m].max():9.0f}  "
                     f"{X[m].sum(axis=1).mean():16.2f}  {top}")
    with open(f"{OUT}/{outfile}", "w") as f:
        f.write("\n".join(lines) + "\n")
    return "\n".join(lines)


if __name__ == "__main__":
    report = {}
    # --- two colours, exhaustive, k = 1..4 (complete); k = 5 partial
    hashes = {}
    for k in (1, 2, 3, 4):
        bins = load_hist(f"{OUT}/val_k{k}_hist.bin", 5000000)
        h = hist_csv(bins, f"{OUT}/onset_hist_n2_k{k}.csv")
        hashes[f"n2_k{k}"] = h
        report[f"n2_k{k}"] = {"total": int(bins.sum()), "bins": int((bins > 0).sum()),
                             "sha256_csv": h, "max_onset": int(np.nonzero(bins)[0].max()) if bins.any() else None}
    k5parts = sorted(glob.glob(f"{OUT}/k5/c*_hist.bin"))
    if k5parts:
        acc = np.zeros(5000001, dtype=np.uint64)
        for p in k5parts:
            acc += load_hist(p, 5000000)
        h = hist_csv(acc, f"{OUT}/onset_hist_n2_k5_partial.csv")
        report["n2_k5_partial"] = {"chunks": [os.path.basename(p) for p in k5parts],
                                   "configs": int(acc.sum()), "max_onset_so_far": int(np.nonzero(acc)[0].max()),
                                   "sha256_csv": h}
    # --- multi-colour
    mc = {}
    for path in sorted(glob.glob(f"{OUT}/mc/*_hist.bin")):
        base = os.path.basename(path)[:-8]
        bins = load_hist(path, 20000)
        h = hist_csv(bins, f"{OUT}/{base}_hist.csv")
        hashes[base] = h
        mc[base] = {"total": int(bins.sum()), "sha256_csv": h,
                    "max_onset": int(np.nonzero(bins)[0].max()) if bins.any() else None}
    report["multicolour"] = mc

    # --- toolkit
    parts = []
    parts.append(analyse("two colours, k=4, rule RL, exhaustive 65536", [f"{OUT}/val_k4_stats.txt"], 4, "tables_analysis_n2_k4.txt"))
    parts.append(analyse("three colours, k=3, rule RRL, exhaustive 19683", [f"{OUT}/mc/n3_k3_RRL_stats.txt"], 3, "tables_analysis_n3_k3_RRL.txt"))
    parts.append(analyse("four colours, k=3, rule RRRL, exhaustive 262144", [f"{OUT}/mc/n4_k3_RRRL_stats.txt"], 3, "tables_analysis_n4_k3_RRRL.txt"))
    parts.append(analyse("four colours, k=3, rule RLRL, exhaustive 262144", [f"{OUT}/mc/n4_k3_RLRL_stats.txt"], 3, "tables_analysis_n4_k3_RLRL.txt"))
    with open(f"{OUT}/pca_output.txt", "w") as f:
        f.write("\n\n".join(parts))
    m = morris_exact(f"{OUT}/val_k4_records.csv", 4, 2, "tables_morris_n2_k4.txt", "two colours k=4")
    km = kmeans_report(f"{OUT}/val_k4_records.csv", 4, "tables_kmeans_n2_k4.txt", "two colours k=4")
    with open(f"{OUT}/tables_sobol_morris.txt", "w") as f:
        f.write(parts[0].split("Mutual information")[0])
        f.write("\n\n" + m + "\n")
    with open(f"{OUT}/tables_mi_kmeans.txt", "w") as f:
        for p in parts:
            f.write(p[p.find("Mutual information"):] + "\n\n")
        f.write(km + "\n")
    with open(f"{OUT}/results_checksums.json", "w") as f:
        json.dump({"hashes": hashes, "results": report}, f, indent=1, sort_keys=True)
    print(json.dumps(report, indent=1, sort_keys=True)[:4000])
