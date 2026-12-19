#!/usr/bin/env python3
"""Accumulate a slice of the k=6 chunk files into one partial.

Reads each file once: the same buffer is hashed and parsed, so the hash list and
the counts describe exactly the same bytes.

Usage: python3 code/k6_part.py <chunk_dir> <first> <last> <out.npz> <out_hashes>
  first, last are indices into the sorted chunk file list, [first, last).
"""
import glob
import hashlib
import io
import json
import os
import sys

import numpy as np
import pandas as pd


def main():
    chunk_dir, first, last, out_npz, out_hashes = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    files = sorted(glob.glob(os.path.join(chunk_dir, 'c*_onsets.txt')))[first:last]
    counts = np.zeros(1, dtype=np.int64)
    draws = 0
    status = {}
    hf = open(out_hashes, 'w')
    for path in files:
        with open(path, 'rb') as fh:
            data = fh.read()
        hf.write('%s  %s\n' % (hashlib.sha256(data).hexdigest(), os.path.basename(path)))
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
    hf.close()
    np.savez(out_npz, counts=counts, draws=np.int64(draws), status=json.dumps(status), nfiles=len(files))
    print('part %d:%d  files %d  draws %d  status %s' % (first, last, len(files), draws, status))


if __name__ == '__main__':
    main()
