#!/usr/bin/env python3
"""Export one small PNG per run of the onset dataset, plus an index.

Reads the run outputs that are already on disk and plots them. It recomputes nothing:
every number drawn here is read from a file whose name appears in the index. A run whose
output is not on disk in a plottable form gets no PNG and a line in the index saying why.

Only certified draws are plotted. A run that hit its step cap, or left the grid, has no
onset, and its last mismatch or exit step is not an onset, so those rows are dropped and
the number dropped is written into the index next to the figure.

Usage:
    python3 code/export_run_pngs.py                 # everything
    python3 code/export_run_pngs.py --skip-k6       # skip the 100,000,000-draw sample
    python3 code/export_run_pngs.py --k6-max-chunks 25
    python3 code/export_run_pngs.py --outdir figs/runs
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMMARY = 'results/summary_all.txt'
SWEEP_TABLE = 'results/sweep_table.txt'
FIG = dict(figsize=(6.0, 3.6), dpi=110)


def rel(p):
    return os.path.relpath(p, ROOT)


def find_hist(name):
    for c in ('results/hist_onset_%s.csv' % name, 'results/%s_hist.csv' % name,
              'out/%s__hist.csv' % name, 'out/%s_hist.csv' % name):
        p = os.path.join(ROOT, c)
        if os.path.exists(p):
            return p
    return None


def read_hist(path):
    """(onset, count) pairs from a histogram CSV. Accepts comma or whitespace."""
    rows = []
    with open(path) as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln or ln.startswith('s,'):
                continue
            parts = ln.split(',') if ',' in ln else ln.split()
            if len(parts) < 2:
                continue
            try:
                s, c = int(parts[0]), int(parts[1])
            except ValueError:
                continue
            if c and s >= 0:
                rows.append((s, c))
    rows.sort()
    return rows


def _status_from_line(ln):
    """Status of one per-draw line, or None when the line does not carry one."""
    if ' onset ' in ln:
        tail = ln.split(' status ')
        if len(tail) < 2:
            return None
        try:
            return int(tail[1].split()[0])
        except (IndexError, ValueError):
            return None
    if ' s=' in ln:
        tail = ln.split('status=')
        if len(tail) < 2:
            return None
        try:
            return int(tail[1].split()[0])
        except (IndexError, ValueError):
            return None
    return None


def read_draws(path, limit=None):
    """Certified onsets from a per-draw file.

    Returns (values, dropped). A row is dropped when it did not certify, or when it has no
    status field at all, or when its onset is negative: none of those is an onset.
    """
    vals = []
    dropped = 0
    with open(path) as fh:
        for ln in fh:
            if limit is not None and len(vals) >= limit:
                break
            if ' onset ' in ln:
                try:
                    s = int(ln.split(' onset ')[1].split()[0])
                except (IndexError, ValueError):
                    dropped += 1
                    continue
            elif ' s=' in ln:
                try:
                    s = int(ln.split(' s=')[1].split()[0])
                except (IndexError, ValueError):
                    dropped += 1
                    continue
            else:
                continue
            st = _status_from_line(ln)
            if st != 0 or s < 0:
                dropped += 1
                continue
            vals.append(s)
    return vals, dropped


def bar_plot(rows, path, title, xlabel, ylabel, note):
    fig, ax = plt.subplots(**FIG)
    xs = [r[0] for r in rows]
    ys = [r[1] for r in rows]
    if len(xs) <= 400:
        ax.bar(xs, ys, width=max(1.0, (xs[-1] - xs[0]) / max(len(xs), 1) * 0.8))
    else:
        ax.step(xs, ys, where='mid')
    ax.set_yscale('log')
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=8)
    if note:
        ax.annotate(note, xy=(0.99, 0.95), xycoords='axes fraction', ha='right', va='top',
                    fontsize=7, color='0.25')
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def hist_from_draws(vals):
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    return sorted(counts.items())


def summary_order():
    names = []
    with open(os.path.join(ROOT, SUMMARY)) as fh:
        for i, ln in enumerate(fh):
            if i < 2:
                continue
            parts = ln.split()
            if parts:
                names.append(parts[0])
    return names


def sweep_rungs():
    """Rung records from out/sweep/*.json, else rebuilt from results/sweep_table.txt."""
    rungs = []
    for p in glob.glob(os.path.join(ROOT, 'out/sweep/rung_*.json')):
        with open(p) as fh:
            r = json.load(fh)
        r['_source'] = rel(p)
        # the rung files carry no kind field; every one of them is a sampled rung, and the
        # name has to match what the table fallback produces or the two paths disagree
        r['kind'] = r.get('kind') or 'sampled'
        rungs.append(r)
    if rungs:
        rungs.sort(key=lambda r: (r.get('area') or 0, r.get('kind') or ''))
        return rungs, 'out/sweep/*.json'

    table = os.path.join(ROOT, SWEEP_TABLE)
    if not os.path.exists(table):
        return [], None
    with open(table) as fh:
        for ln in fh:
            parts = ln.split()
            if len(parts) < 6 or 'x' not in parts[0]:
                continue
            if parts[2] == 'exhaustive':
                # the five 1x1..5x5 exhaustive rows are the two-colour enumerations that are
                # already plotted as val_k1..val_k5; they are not sweep rungs
                continue
            try:
                w, h = (int(x) for x in parts[0].split('x'))
                area = int(parts[1].replace(',', ''))
                samples = None if parts[3] == 'n/a' else int(parts[3].replace(',', ''))
                censored = float(parts[4])
            except ValueError:
                continue
            if len(parts) >= 10 and parts[5] != 'none':
                q = [None if p == '-' else int(p.replace(',', '')) for p in parts[5:10]]
                # the table records the sampled count and the censored fraction, not the
                # certified count, so this is derived and the index says so
                certified = 0 if not samples else int(round(samples * (1.0 - censored)))
                rungs.append(dict(W=w, H=h, area=area, kind=parts[2], samples=samples,
                                  censored_fraction=censored, median=q[0], q25=q[1], q75=q[2],
                                  q90=q[3], q99=q[4], certified=certified, certified_derived=True,
                                  _source='%s (rebuilt from the table; the certified count is derived '
                                           'from the sampled count and the censored fraction, because '
                                           'the table does not record it)' % SWEEP_TABLE))
            else:
                # an uncertified rung: six fields ending in "none", no quantiles at all
                rungs.append(dict(W=w, H=h, area=area, kind=parts[2], samples=samples,
                                  censored_fraction=censored, median=None, q25=None, q75=None,
                                  q90=None, q99=None, certified=0, certified_derived=False,
                                  _source='%s (rebuilt from the table; this rung carries no '
                                           'quantiles, only a censored fraction)' % SWEEP_TABLE))
    return rungs, SWEEP_TABLE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--outdir', default='figs/runs')
    ap.add_argument('--skip-k6', action='store_true', help='skip the 100,000,000-draw k=6 sample')
    ap.add_argument('--k6-max-chunks', type=int, default=0, help='use only the first N k=6 chunk files')
    args = ap.parse_args()
    outdir = os.path.join(ROOT, args.outdir)
    os.makedirs(outdir, exist_ok=True)

    index = []
    made = 0
    dropped_total = 0

    # ---- 1. exhaustive configurations, in the order of the results table
    for name in summary_order():
        hist = find_hist(name)
        png = '%s.png' % name
        if hist is None:
            index.append((name, '-', 'not plotted: no histogram on disk for this configuration', ''))
            continue
        rows = read_hist(hist)
        if not rows:
            index.append((name, '-', 'not plotted: %s holds no onset (nothing certified in this '
                          'configuration)' % rel(hist), ''))
            continue
        total = sum(c for _, c in rows)
        top = rows[-1][0]
        bar_plot(rows, os.path.join(outdir, png), '%s  exhaustive' % name,
                 'onset (steps)', 'configurations',
                 '%s configurations\ncensus maximum %s' % (format(total, ','), format(top, ',')))
        index.append((name, png, 'onset histogram, exhaustive; every configuration in the space '
                      'is in it, so nothing was dropped',
                      '%s (%s configurations, census maximum %s)'
                      % (rel(hist), format(total, ','), format(top, ','))))
        made += 1

    # ---- 2. sampled runs whose per-draw onsets are on disk
    sampled = [
        ('n3_k4_validation_100k', 'out/cap_raise/val_n3_k4_100k.txt',
         'three colours k = 4, 100,000 draws, sampler validation'),
        ('n3_k5_sample_200k', 'out/cap_raise/n3_k5_sample_200k.txt',
         'three colours k = 5, 200,000 draws'),
        ('n3_k5_sample_1m', 'out/cap_raise/n3_k5_sample_1m.txt',
         'three colours k = 5, 1,000,000 draws'),
        ('n4_k3_RRLR_cap5M', 'out/cap_raise/n4_k3_RRLR_cap5M.txt',
         'four colours k = 3 rule RRLR, 5,000 draws at a 5,000,000-step cap'),
        ('n4_k3_LLRL_cap5M', 'out/cap_raise/n4_k3_LLRL_cap5M.txt',
         'four colours k = 3 rule LLRL, 5,000 draws at a 5,000,000-step cap'),
        ('n4_k3_RLRL_cap5M', 'out/cap_raise/n4_k3_RLRL_cap5M.txt',
         'four colours k = 3 rule RLRL, 5,000 draws at a 5,000,000-step cap'),
        ('n4_k3_LRLR_cap5M', 'out/cap_raise/n4_k3_LRLR_cap5M.txt',
         'four colours k = 3 rule LRLR, 5,000 draws at a 5,000,000-step cap'),
        ('n4_k3_RRRL_capped_cap5M', 'out/cap_raise/n4_k3_RRRL_capped_cap5M.txt',
         'four colours k = 3 rule RRRL, the 2,002 configurations that hit the 5,000-step cap'),
        ('n4_k3_LLLR_capped_cap5M', 'out/cap_raise/n4_k3_LLLR_capped_cap5M.txt',
         'four colours k = 3 rule LLLR, the 2,002 configurations that hit the 5,000-step cap'),
    ]
    for name, src, desc in sampled:
        path = os.path.join(ROOT, src)
        png = '%s.png' % name
        if not os.path.exists(path):
            index.append((name, '-', 'not plotted: %s is not on disk' % src, ''))
            continue
        vals, dropped = read_draws(path)
        dropped_total += dropped
        if not vals:
            index.append((name, '-', 'not plotted: no certified onset in %s (%d rows dropped)'
                          % (src, dropped), ''))
            continue
        rows = hist_from_draws(vals)
        bar_plot(rows, os.path.join(outdir, png), '%s  sampled' % name,
                 'onset (steps)', 'draws',
                 '%s certified draws\nlargest seen %s (not a maximum)'
                 % (format(len(vals), ','), format(rows[-1][0], ',')))
        index.append((name, png, 'onset histogram, %s; %d row%s dropped as uncertified'
                      % (desc, dropped, '' if dropped == 1 else 's'),
                      '%s (%s certified draws, %d dropped, largest seen %s, not a maximum)'
                      % (src, format(len(vals), ','), dropped, format(rows[-1][0], ','))))
        made += 1

    # ---- 3. the k = 6 sample, from its chunk files
    if not args.skip_k6:
        all_chunks = sorted(glob.glob(os.path.join(ROOT, 'out/k6/p50_6x6/c*_onsets.txt')))
        if not all_chunks:
            index.append(('k6_2col_6x6_sampled', '-',
                          'not plotted: out/k6/p50_6x6/ is not on disk, and the 100,000,000-draw '
                          'sample exists only as those chunk files', ''))
        else:
            chunks = all_chunks[:args.k6_max_chunks] if args.k6_max_chunks else all_chunks
            cache = os.path.join(outdir, '.k6_cache.npz')
            counts = np.zeros(1, dtype=np.int64)
            done = 0
            dropped_k6 = 0
            if os.path.exists(cache):
                d = np.load(cache)
                if int(d['total']) == len(chunks):
                    counts = d['counts'].copy()
                    done = int(d['done'])
                    dropped_k6 = int(d['dropped'])
                    print('resuming the k = 6 figure at chunk %d of %d' % (done, len(chunks)))
                else:
                    print('ignoring a cache built for %d chunks, this run has %d'
                          % (int(d['total']), len(chunks)))
                    os.remove(cache)
            if done < len(chunks):
                print('reading %d chunk files for the k = 6 figure; it reads every byte, so it '
                      'takes a few minutes' % (len(chunks) - done))
                try:
                    import io
                    import pandas as pd
                except ImportError:
                    pd = None
                for i in range(done, len(chunks)):
                    on = None
                    drop = 0
                    if pd is not None:
                        try:
                            with open(chunks[i], 'rb') as fh:
                                data = fh.read()
                            df = pd.read_csv(io.BytesIO(data), sep=r'\s+', header=None,
                                             usecols=[3, 5], names=['onset', 'status'],
                                             dtype={'onset': np.int64, 'status': np.int64})
                            keep = (df['status'].to_numpy() == 0) & (df['onset'].to_numpy() >= 0)
                            drop = int((~keep).sum())
                            on = df['onset'].to_numpy()[keep]
                        except Exception:
                            on = None
                    if on is None:
                        vals, drop = read_draws(chunks[i])
                        on = np.array(vals, dtype=np.int64)
                    dropped_k6 += drop
                    if on.size:
                        if on.max() >= counts.size:
                            counts = np.concatenate([counts, np.zeros(on.max() + 1 - counts.size,
                                                                     dtype=np.int64)])
                        counts += np.bincount(on, minlength=counts.size)
                    done = i + 1
                    if done % 25 == 0 or done == len(chunks):
                        np.savez(cache, counts=counts, done=done, total=len(chunks),
                                 dropped=dropped_k6)
                        print('  %d of %d chunks' % (done, len(chunks)))
                        sys.stdout.flush()
            dropped_total += dropped_k6
            nz = np.nonzero(counts)[0]
            rows = [(int(v), int(counts[v])) for v in nz]
            if rows:
                bar_plot(rows, os.path.join(outdir, 'k6_2col_6x6_sampled.png'),
                         'k6_2col_6x6_sampled', 'onset (steps)', 'draws',
                         '%s certified draws\nlargest seen %s (not a maximum)'
                         % (format(int(counts.sum()), ','), format(rows[-1][0], ',')))
                index.append(('k6_2col_6x6_sampled', 'k6_2col_6x6_sampled.png',
                              'onset histogram, two colours k = 6, sampled; %d row%s dropped as '
                              'uncertified' % (dropped_k6, '' if dropped_k6 == 1 else 's'),
                              'out/k6/p50_6x6/*_onsets.txt (%s certified draws over %d chunks, '
                              '%d dropped, largest seen %s, not a maximum)'
                              % (format(int(counts.sum()), ','), len(chunks), dropped_k6,
                                 format(rows[-1][0], ','))))
                made += 1
            if done >= len(chunks) and os.path.exists(cache):
                os.remove(cache)

    # ---- 4. board-size sweep, one figure per rung
    rungs, src_desc = sweep_rungs()
    if not rungs:
        index.append(('sweep', '-', 'not plotted: neither out/sweep/*.json nor %s is on disk, so '
                      'the rungs cannot be read' % SWEEP_TABLE, ''))
    for r in rungs:
        name = 'sweep_%sx%s_%s' % (r['W'], r['H'], r.get('kind') or 'rung')
        png = '%s.png' % name
        if r.get('certified'):
            fig, ax = plt.subplots(**FIG)
            labels = ['q25', 'median', 'q75', 'q90', 'q99']
            vals = [r.get('q25'), r.get('median'), r.get('q75'), r.get('q90'), r.get('q99')]
            ax.plot(range(5), vals, 'o-')
            ax.set_xticks(range(5))
            ax.set_xticklabels(labels, fontsize=8)
            ax.set_yscale('log')
            ax.set_ylabel('onset (steps)')
            ax.set_title('%s  %s certified of %s sampled'
                         % (name, format(r['certified'], ','), format(r.get('samples') or 0, ',')),
                         fontsize=9)
            ax.tick_params(labelsize=8)
            fig.tight_layout()
            fig.savefig(os.path.join(outdir, png))
            plt.close(fig)
            index.append((name, png, 'onset quantiles, board-size sweep rung',
                          '%s (%s certified, censored %.3f)'
                          % (r['_source'], format(r['certified'], ','), r.get('censored_fraction') or 0)))
        else:
            fig, ax = plt.subplots(**FIG)
            ax.axis('off')
            ax.text(0.5, 0.5, 'no configuration certified inside the budget\n%s sampled, censored fraction %s'
                    % (format(r.get('samples') or 0, ','), r.get('censored_fraction')),
                    ha='center', va='center', fontsize=9)
            ax.set_title(name, fontsize=9)
            fig.tight_layout()
            fig.savefig(os.path.join(outdir, png))
            plt.close(fig)
            index.append((name, png, 'nothing to plot: no configuration certified in this rung',
                          '%s (0 certified, censored fraction %s)'
                          % (r['_source'], r.get('censored_fraction'))))
        made += 1

    # ---- 5. runs whose output cannot carry an onset histogram
    for p in sorted(glob.glob(os.path.join(ROOT, 'out/cap_raise/mc5/raw_k3_*.txt'))):
        index.append((os.path.basename(p)[:-4], '-',
                      'not plotted: this run records steps and period, not an onset; nearly every '
                      'draw ran the full cap without settling', rel(p)))
    for name in ('k3_LRLRL_20k', 'k3_RLRLR_20k'):
        p = os.path.join(ROOT, 'out/cap_raise/mc5/%s.txt' % name)
        if os.path.exists(p):
            index.append((name, '-',
                          'not plotted: 5 and 6 settling events respectively, too few for a '
                          'histogram; the onsets are listed in results/five_colour_cap_raise.txt',
                          rel(p)))

    # ---- index
    lines = []
    lines.append('RUN FIGURES')
    lines.append('')
    lines.append('One PNG per run, in the order of the results table (results/summary_all.txt) for the')
    lines.append('exhaustive configurations, then the sampled runs, then the board-size sweep.')
    lines.append('')
    lines.append('What a PNG shows: the number of configurations or draws at each onset, on a log count')
    lines.append('axis, read straight from the file named on its line. Nothing is smoothed, binned or')
    lines.append('recomputed, and no run is drawn from a model of itself.')
    lines.append('')
    lines.append('Only certified draws are in a figure. A run that hit its step cap, or left the grid,')
    lines.append('has no onset, so those rows are dropped before plotting and the number dropped is')
    lines.append('printed on the run\'s line below. A dropped row is not a zero: it is a run that did')
    lines.append('not settle inside the budget.')
    lines.append('')
    lines.append('What a PNG does not show: how the run was produced, whether the sampler is right, or')
    lines.append('anything about configurations that were not in the run. For an exhaustive run the')
    lines.append('right-hand end is a census maximum; for a sampled run it is the largest certified draw')
    lines.append('in that sample and it bounds nothing.')
    lines.append('')
    lines.append('%-28s %-34s %s' % ('run', 'png', 'source, and what it holds'))
    for name, png, desc, src in index:
        lines.append('%-28s %-34s %s' % (name, png, (desc + ('. ' + src if src else '')).strip()))
    lines.append('')
    lines.append('Figures written: %d in %s. The full set is 58 when the nine per-draw logs under'
                 % (made, args.outdir))
    lines.append('out/cap_raise/ are present; a copy without them writes 49, because those nine figures')
    lines.append('need those logs and nothing else can stand in for them.')
    lines.append('%d uncertified rows dropped across the sampled figures.' % dropped_total)
    with open(os.path.join(outdir, 'INDEX.txt'), 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    print('\n%d figures written to %s; %d uncertified rows dropped'
          % (made, args.outdir, dropped_total))


if __name__ == '__main__':
    main()
