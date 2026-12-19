#!/usr/bin/env python3
"""Build the k=6 sample table from banked chunk files, streaming.

Reads each chunk file once: the bytes are hashed and parsed from the same
buffer, so the table and the hash list describe exactly the same files.

Usage: python3 code/k6_table_fast.py <chunk_dir> <out_table> <out_hashes>
"""
import glob
import hashlib
import io
import os
import sys

import numpy as np
import pandas as pd

CAP = 233232  # exhaustive 5x5 two-colour maximum


def main():
    chunk_dir, out_table, out_hashes = sys.argv[1], sys.argv[2], sys.argv[3]
    files = sorted(glob.glob(os.path.join(chunk_dir, 'c*_onsets.txt')))
    counts = np.zeros(1, dtype=np.int64)
    status = {}
    draws = 0
    hashes = []
    for i, path in enumerate(files):
        with open(path, 'rb') as fh:
            data = fh.read()
        hashes.append((os.path.basename(path), hashlib.sha256(data).hexdigest()))
        df = pd.read_csv(io.BytesIO(data), sep=r'\s+', header=None,
                         usecols=[3, 5], names=['onset', 'status'],
                         dtype={'onset': np.int64, 'status': np.int64})
        on = df['onset'].to_numpy()
        draws += on.size
        if on.max() >= counts.size:
            counts = np.concatenate([counts, np.zeros(on.max() + 1 - counts.size, dtype=np.int64)])
        counts += np.bincount(on, minlength=counts.size)
        st = df['status'].to_numpy()
        for v, c in zip(*np.unique(st, return_counts=True)):
            status[int(v)] = status.get(int(v), 0) + int(c)

    nz = np.nonzero(counts)[0]
    cum = np.cumsum(counts[nz])

    def quantile(q):
        target = q * draws
        k = int(np.searchsorted(cum, target))
        return int(nz[min(k, len(nz) - 1)])

    tail = nz[nz > CAP]
    tail_counts = counts[tail]
    lines = []
    lines.append('k = 6 two-colour sample, 6x6 box, rule RL')
    lines.append('')
    lines.append('chunk files read        %d' % len(files))
    lines.append('draws                   %d' % draws)
    lines.append('draws per chunk         %d' % (draws // len(files)))
    lines.append('distinct onsets         %d' % len(nz))
    lines.append('smallest onset          %d' % nz[0])
    lines.append('largest onset           %d' % nz[-1])
    lines.append('mean onset              %.3f' % (float((nz * counts[nz]).sum()) / draws))
    lines.append('median onset            %d' % quantile(0.50))
    lines.append('q90                     %d' % quantile(0.90))
    lines.append('q99                     %d' % quantile(0.99))
    lines.append('status counts           ' + ', '.join('%d:%d' % (k, v) for k, v in sorted(status.items())))
    lines.append('')
    lines.append('draws above the exhaustive 5x5 maximum %d: %d' % (CAP, int(tail_counts.sum())))
    if tail.size:
        order = np.argsort(-tail)
        for idx in order:
            v = int(tail[idx])
            lines.append('    onset %d   %d draw%s' % (v, int(tail_counts[idx]), '' if tail_counts[idx] == 1 else 's'))
    lines.append('')
    lines.append('Above k = 5 this bounds nothing but itself: the figures are quantiles of a')
    lines.append('sample of %d draws, not a maximum over the space of 6x6 configurations.' % draws)
    lines.append('')
    lines.append('chunk hash list         %s  (%d lines)' % (out_hashes, len(hashes)))
    with open(out_table, 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    with open(out_hashes, 'w') as fh:
        fh.write('# sha256 of each chunk file read to build %s\n' % os.path.basename(out_table))
        fh.write('# %d chunk files, %d draws\n' % (len(hashes), draws))
        for name, h in hashes:
            fh.write('%s  %s\n' % (h, name))
    print('\n'.join(lines))
    print()
    print('wrote %s and %s' % (out_table, out_hashes))


if __name__ == '__main__':
    main()
