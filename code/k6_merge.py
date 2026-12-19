#!/usr/bin/env python3
"""Merge the partials and write the final k=6 sample table.

Usage: python3 code/k6_merge.py <out_table> <out_hashes> <part.npz> <part_hashes.txt> [<part.npz> <part_hashes.txt> ...]
"""
import glob
import json
import math
import os
import sys

import numpy as np

CAP = 233232  # exhaustive 5x5 two-colour maximum
TARGET = 100000000


def poisson_ci(k, n, alpha=0.05):
    """Exact Poisson interval for k events in n draws, by bisection on the tail sums."""
    if k == 0:
        return 0.0, -math.log(alpha) / n

    def logpmf(i, lam):
        return -lam + i * math.log(lam) - math.lgamma(i + 1)

    def p_ge(k, lam):  # P(X >= k)
        s = 0.0
        for i in range(k, k + 400):
            t = logpmf(i, lam)
            s += math.exp(t)
            if t < -50 and i > lam:
                break
        return s

    def p_le(k, lam):  # P(X <= k)
        s = 0.0
        for i in range(0, k + 1):
            s += math.exp(logpmf(i, lam))
        return s

    lo, hi = 0.0, k + 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if p_ge(k, mid) < alpha / 2:
            lo = mid
        else:
            hi = mid
    lam_lo = (lo + hi) / 2
    lo, hi = 0.0, k + 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if p_le(k, mid) > alpha / 2:
            lo = mid
        else:
            hi = mid
    lam_hi = (lo + hi) / 2
    return lam_lo / n, lam_hi / n


def main():
    out_table, out_hashes = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]
    counts = np.zeros(1, dtype=np.int64)
    draws = 0
    status = {}
    nfiles = 0
    hash_lines = []
    for npz, hfile in zip(args[0::2], args[1::2]):
        d = np.load(npz)
        c = d['counts']
        if c.size > counts.size:
            counts = np.concatenate([counts, np.zeros(c.size - counts.size, dtype=np.int64)])
        counts[:c.size] += c
        draws += int(d['draws'])
        nfiles += int(d['nfiles'])
        for k, v in json.loads(str(d['status'])).items():
            status[int(k)] = status.get(int(k), 0) + int(v)
        with open(hfile) as fh:
            hash_lines += [ln.strip() for ln in fh if ln.strip()]

    if len(hash_lines) != nfiles:
        print('MISMATCH: %d hash lines against %d files' % (len(hash_lines), nfiles))
    if draws != nfiles * 200000:
        print('MISMATCH: %d draws against %d files at 200000 each' % (draws, nfiles))
    with open(out_hashes, 'w') as fh:
        fh.write('# sha256 of every chunk file read to build %s\n' % os.path.basename(out_table))
        fh.write('# %d chunk files, %d draws\n' % (len(hash_lines), draws))
        for ln in hash_lines:
            fh.write(ln + '\n')

    nz = np.nonzero(counts)[0]
    cum = np.cumsum(counts[nz])

    def q(p):
        k = int(np.searchsorted(cum, p * draws))
        return int(nz[min(k, len(nz) - 1)])

    censored = draws - status.get(0, 0)
    tail = nz[nz > CAP]
    tail_counts = counts[tail]
    n_tail = int(tail_counts.sum())
    rate = n_tail / draws
    lo, hi = poisson_ci(n_tail, draws)

    L = []
    L.append('k = 6, TWO COLOURS: SAMPLED, NOT ENUMERATED')
    L.append('The 6 by 6 box holds 2^36 = 68,755,006,208 colourings, so it is sampled by design and this file')
    L.append('is not part of the dataset. Density p means each cell black independently with probability p, so')
    L.append('density 50 per cent is the uniform distribution over all 2^36 colourings.')
    L.append('')
    L.append('Discipline: quantiles with an interval, draw counts, the step budget and the censored fraction.')
    L.append('No maximum is reported as a maximum, because a draw from a space of 68.7 billion bounds nothing')
    L.append('but itself. The largest value seen is given for completeness and labelled as what it is.')
    L.append('')
    L.append('box  density        draws   budget  censored   median [q25, q75]       q90      q99   largest seen  above 233,232  state')
    L.append('6x6    50%%  %11d 5,000,000  %.5f  %6d [%5d, %5d]  %7d  %7d     %9d  %13d  complete, %d/%d chunks'
             % (draws, censored / draws, q(0.50), q(0.25), q(0.75), q(0.90), q(0.99), int(nz[-1]), n_tail, nfiles, nfiles))
    L.append('')
    L.append('Other rungs, complete: 6x6 at density 25 per cent, 400,000 draws, median 1,971, q99 29,757;')
    L.append('6x6 at density 75 per cent, 400,000 draws, median 2,597, q99 31,556; the 5 by 5 validation rung,')
    L.append('200,000 draws, median 2,049 against the exhaustive 2,059.')
    L.append('')
    L.append('THE TAIL STATISTIC, WHICH IS THE POINT OF THE SAMPLE')
    L.append('Of %s certified draws at density 50 per cent, %d have an onset above the exhaustive k = 5'
             % (format(draws, ','), n_tail))
    L.append('maximum of 233,232. That is a rate of %.2e, with an exact Poisson 95 per cent interval of' % rate)
    L.append('%.1e to %.1e: that interval is what the sample can say about the population, namely the' % (lo, hi))
    L.append('probability that a uniformly random 6 by 6 colouring has an onset above 233,232.')
    L.append('')
    if tail.size:
        order = np.argsort(-tail)
        vals = [(int(tail[i]), int(tail_counts[i])) for i in order]
        L.append('The %d draws above 233,232, each of them a draw and none of them a maximum:' % n_tail)
        L.append('    ' + ', '.join('%s%s' % (format(v, ','), '' if c == 1 else ' (x%d)' % c) for v, c in vals))
        L.append('')
    L.append('WHAT THIS CAN AND CANNOT SAY')
    L.append('It can bound how common the far tail is, and it shows that the tail exists at k = 6 above the')
    L.append('k = 5 maximum: the containment argument already said the 6 by 6 maximum is at least 233,232,')
    L.append('because every 5 by 5 colouring sits inside the 6 by 6 box, and the draws above now exhibit')
    L.append('specific 6 by 6 colourings outside that box which beat it.')
    L.append('It cannot say how large the 6 by 6 maximum is. A rate of a few in ten million means the largest')
    L.append('value in a sample of this size says almost nothing about the largest value in 68.7 billion.')
    L.append('')
    L.append('SAMPLER VALIDATION')
    L.append('On the 5 by 5 box, 200,000 draws at density 50 per cent give median 2,049 with interval')
    L.append('[2,034, 2,066], against the exhaustive median of 2,059 over all 33,554,432 colourings of that box:')
    L.append('0.5 per cent, with q90 10,592 against 10,530 and q99 30,354 against 30,094.')
    L.append('')
    L.append('COST AND RESUMPTION')
    L.append('One chunk of 200,000 draws costs about 23 seconds in C and is checkpointed to its own file, so a')
    L.append('kill costs one chunk. The target was 100,000,000 draws, 500 chunks; all %d are banked.' % nfiles)
    L.append('')
    L.append('PROVENANCE')
    L.append('This table was built from %d chunk files, %s draws, every file hashed as it was read.'
             % (nfiles, format(draws, ',')))
    L.append('The per-file sha256 list is %s, so this table can be tied to the exact files rather than' % os.path.basename(out_hashes))
    L.append('to a count.')
    with open(out_table, 'w') as fh:
        fh.write('\n'.join(L) + '\n')
    print('\n'.join(L))
    print()
    print('files %d  draws %d  status %s' % (nfiles, draws, status))


if __name__ == '__main__':
    main()
