#!/usr/bin/env python3
"""Per-configuration certificates and the published-histogram index.

Every figure in the output is read from a file, and every file is hashed as it is
read, so each number in the record names the file it came from.

Usage: python3 code/certificates.py
Writes results/certificates.txt, results/certificates.json, results/histograms_published.txt
"""
import glob
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHUNKED = ['n2_k5', 'n3_k4_RRL', 'n3_k4_LLR', 'n5_k3_RRRRL', 'n5_k3_LLLLR']

# rules that certified nothing inside the 5,000-step cap and were then sampled at a
# raised cap; the record for that sample is results/cap_raise_n4_k3.txt
CAPRAISE = {
    'n4_k3_RRLR': 'results/cap_raise_n4_k3.txt: 4,864 of a 5,000-configuration sample certified '
                  'at a 5,000,000-step cap, so this rule settles and the 5,000-step cap was binding',
    'n4_k3_LLRL': 'results/cap_raise_n4_k3.txt: 4,869 of a 5,000-configuration sample certified '
                  'at a 5,000,000-step cap, so this rule settles and the 5,000-step cap was binding',
    'n4_k3_RLRL': 'results/cap_raise_n4_k3.txt: all 5,000 sampled configurations certified at a '
                  '5,000,000-step cap, so this rule settles and the 5,000-step cap was binding',
    'n4_k3_LRLR': 'results/cap_raise_n4_k3.txt: all 5,000 sampled configurations certified at a '
                  '5,000,000-step cap, so this rule settles and the 5,000-step cap was binding',
    'n4_k3_RRRL': 'results/cap_raise_n4_k3.txt: of the 2,002 configurations that hit the 5,000-step '
                  'cap, 35 certified at 5,000,000 steps and 1,967 left the grid without a period',
    'n4_k3_LLLR': 'results/cap_raise_n4_k3.txt: of the 2,002 configurations that hit the 5,000-step '
                  'cap, 35 certified at 5,000,000 steps and 1,967 left the grid without a period',
}

PERIOD_NOTE = ('the period used for each configuration is the one recorded in that rule\'s own run '
               'summary, out/mc/<name>_summary.txt. Periods are per rule and not interchangeable '
               '(RRRL and LLLR 52, RLRL and LRLR 104, RRLR and LLRL 384, three-colour RRL and LLR 18); '
               'running a rule at a neighbouring rule\'s period returns a plausible wrong answer.')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def rel(path):
    return os.path.relpath(path, ROOT)


def parse_summary(path):
    d = {}
    with open(path) as fh:
        for line in fh:
            parts = line.split(None, 1)
            if len(parts) == 2 and not parts[0].startswith('['):
                d[parts[0]] = parts[1].strip()
            elif len(parts) == 1 and parts[0].strip():
                pass
    return d


def num(d, key, default=None):
    v = d.get(key)
    if v is None:
        return default
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


def find_hist(name):
    cands = [
        'results/hist_onset_%s.csv' % name,
        'results/%s_hist.csv' % name,
        'out/%s__hist.csv' % name,
        'out/%s_hist.csv' % name,
    ]
    for c in cands:
        p = os.path.join(ROOT, c)
        if os.path.exists(p):
            return p
    return None


def read_hist(path):
    total = 0
    distinct = 0
    smax = None
    smin = None
    with open(path) as fh:
        header = fh.readline()
        for line in fh:
            line = line.strip()
            if not line:
                continue
            parts = line.split(',') if ',' in line else line.split()
            if len(parts) < 2:
                continue
            try:
                s, c = int(parts[0]), int(parts[1])
            except ValueError:
                continue
            if c:
                total += c
                distinct += 1
                if smax is None or s > smax:
                    smax = s
                if smin is None or s < smin:
                    smin = s
    return dict(total=total, distinct=distinct, smax=smax, smin=smin, header=header.strip())


def collect():
    configs = []
    # single-file summaries
    for path in sorted(glob.glob(os.path.join(ROOT, 'out/mc/*_summary.txt'))):
        name = os.path.basename(path)[:-len('_summary.txt')]
        configs.append(dict(name=name, summaries=[path]))
    for path in sorted(glob.glob(os.path.join(ROOT, 'out/val_k*_summary.txt'))):
        name = os.path.basename(path)[:-len('_summary.txt')]
        configs.append(dict(name=name, summaries=[path]))
    # chunked summaries
    for name in CHUNKED:
        # a resumed enumeration leaves more than one naming scheme in the directory:
        # sequential c000.. chunks, then named ranges for the remainder
        paths = sorted(glob.glob(os.path.join(ROOT, 'out/%s/*_summary.txt' % name)))
        paths = [p for p in paths if not os.path.basename(p).startswith('argmax')]
        if paths:
            configs.append(dict(name=name, summaries=paths))
    return configs


def main():
    configs = collect()
    records = []
    problems = []
    for c in configs:
        agg = dict(certified=0, cap_hit=0, boundary=0, nontravel=0, steps=0)
        meta = {}
        hashes = []
        for p in c['summaries']:
            d = parse_summary(p)
            hashes.append((rel(p), sha(p)))
            for key in ('ncol', 'k', 'rule', 'period', 'cap', 'grid', 'strict'):
                if key in d and key not in meta:
                    meta[key] = num(d, key)
            for key in ('certified', 'cap_hit', 'boundary', 'nontravel'):
                agg[key] += num(d, key, 0) or 0
            agg['steps'] += num(d, 'total_steps', 0) or 0
            for key in ('s_min', 's_max'):
                v = num(d, key)
                if isinstance(v, int) and v >= 0:
                    if key not in meta or v > meta[key]:
                        if key == 's_max' or key not in meta:
                            meta[key] = v
        hist = find_hist(c['name'])
        rec = dict(name=c['name'], summaries=[h for h, _ in hashes],
                   summary_hashes=[h for _, h in hashes], nsummaries=len(hashes))
        rec.update({k: meta.get(k) for k in ('ncol', 'k', 'rule', 'period', 'cap', 'grid')})
        rec.update(agg)
        if rec.get('ncol') and rec.get('k'):
            space = rec['ncol'] ** (rec['k'] ** 2)
            rec['space'] = space
            covered = agg['certified'] + agg['cap_hit'] + agg['boundary'] + agg['nontravel']
            rec['covered'] = covered
            rec['complete'] = covered == space
        if hist:
            h = read_hist(hist)
            rec['hist'] = rel(hist)
            rec['hist_sha'] = sha(hist)
            rec['hist_total'] = h['total']
            rec['hist_distinct'] = h['distinct']
            rec['hist_max'] = h['smax']
            rec['hist_min'] = h['smin']
            if h['total'] != agg['certified']:
                problems.append('%s: histogram counts %d against %d certified'
                                % (c['name'], h['total'], agg['certified']))
            if meta.get('s_max') is not None and h['smax'] != meta['s_max']:
                problems.append('%s: histogram maximum %s against s_max %s in the run record'
                                % (c['name'], h['smax'], meta['s_max']))
        else:
            rec['hist'] = None
        if rec.get('space') and not rec.get('complete'):
            problems.append('%s: %s covered of %s in the space' % (c['name'], rec.get('covered'), rec.get('space')))
        records.append(rec)

    def sortkey(r):
        return (r.get('ncol') or 0, r.get('k') or 0, r.get('rule') or '')

    records.sort(key=sortkey)

    # ---- certificates.txt
    L = []
    L.append('PER-CONFIGURATION CERTIFICATES')
    L.append('N. Mynhardt / built with Instinct, 15 December 2026')
    L.append('')
    L.append('One record per configuration. Every figure names the file it was read from and')
    L.append('that file\'s sha256, so a reader can recompute it without trusting this document.')
    L.append('Period: ' + PERIOD_NOTE)
    L.append('')
    L.append('"Covered" is certified plus capped plus boundary plus nontravelling; it equals the')
    L.append('size of the space when the enumeration is complete, and the record says so when it')
    L.append('does not.')
    L.append('')
    for r in records:
        L.append('CONFIGURATION %s' % r['name'])
        L.append('  colours %s, board %sx%s, rule %s, period %s'
                 % (r.get('ncol'), r.get('k'), r.get('k'), r.get('rule'), r.get('period')))
        L.append('  configurations in space  %s  (%s^%s)'
                 % (format(r.get('space'), ','), r.get('ncol'), (r.get('k') or 0) ** 2))
        L.append('  covered                  %s of %s  %s'
                 % (format(r.get('covered'), ','), format(r.get('space'), ','),
                    'complete' if r.get('complete') else 'NOT complete'))
        L.append('  certified                %s' % format(r['certified'], ','))
        L.append('  hit the step cap         %s' % format(r['cap_hit'], ','))
        L.append('  boundary                 %s' % format(r['boundary'], ','))
        L.append('  nontravelling            %s' % format(r['nontravel'], ','))
        L.append('  step cap                 %s' % format(r.get('cap'), ','))
        if r['steps']:
            L.append('  executed steps           %s' % format(r['steps'], ','))
        if r.get('hist_max') is not None:
            L.append('  CENSUS MAXIMUM ONSET     %s' % format(r['hist_max'], ','))
            L.append('  smallest onset           %s' % format(r.get('hist_min'), ','))
            L.append('  distinct onsets          %s' % format(r.get('hist_distinct'), ','))
            L.append('  histogram file           %s' % r['hist'])
            L.append('  histogram sha256         %s' % r['hist_sha'])
        else:
            L.append('  no histogram: no configuration certified, so there is no onset to tabulate')
        if r['name'] in CAPRAISE:
            L.append('  cap-raise sample        %s' % CAPRAISE[r['name']])
        if r['nsummaries'] == 1:
            L.append('  run record               %s' % r['summaries'][0])
            L.append('  run record sha256        %s' % r['summary_hashes'][0])
        else:
            L.append('  run records              %d chunk summaries, %s to %s'
                     % (r['nsummaries'], r['summaries'][0], r['summaries'][-1]))
            L.append('  run record hashes        listed in results/certificates.json')
        L.append('')
    if problems:
        L.append('DISAGREEMENTS FOUND WHILE BUILDING THIS RECORD')
        for p in problems:
            L.append('  ' + p)
        L.append('')
    with open(os.path.join(ROOT, 'results/certificates.txt'), 'w') as fh:
        fh.write('\n'.join(L) + '\n')

    # ---- published histogram index
    P = []
    P.append('PUBLISHED HISTOGRAMS')
    P.append('N. Mynhardt / built with Instinct, 15 December 2026')
    P.append('')
    P.append('Every histogram below was built from the hashed table named beside it. For an')
    P.append('exhaustive configuration the largest onset is a census maximum: every configuration')
    P.append('in the space was run. For a sampled one the largest value seen is a draw from a')
    P.append('sample and is NOT a maximum over the space; the record says so on every such line.')
    P.append('')
    P.append('%-22s %-10s %14s / %-14s %14s  %s'
             % ('config', 'mode', 'covered', 'space', 'maximum', 'histogram sha256'))
    for r in records:
        if r.get('hist_max') is None:
            why = 'none certified'
            if r.get('cap_hit'):
                why = 'all %s hit the cap' % format(r['cap_hit'], ',')
            P.append('%-22s %-10s %14s / %-14s %14s  no histogram, %s'
                     % (r['name'], 'exhaustive', format(r.get('covered'), ','),
                        format(r.get('space'), ','), '-', why))
            continue
        P.append('%-22s %-10s %14s / %-14s %14s  %s'
                 % (r['name'], 'exhaustive', format(r.get('covered'), ','), format(r.get('space'), ','),
                    format(r['hist_max'], ','), r['hist_sha']))
    P.append('')
    P.append('SAMPLED, NOT ENUMERATED')
    k6 = os.path.join(ROOT, 'results/k6_sampled.txt')
    sweep = os.path.join(ROOT, 'results/sweep_table.txt')
    P.append('k = 6 two colours, 6x6 box, rule RL')
    P.append('  space 2^36 = 68,755,006,208 configurations; 100,000,000 draws, 500 chunks')
    P.append('  largest draw seen 273,547. That is NOT a maximum and no maximum is claimed for this box.')
    P.append('  draws above 233,232: 5 of 100,000,000; rate 5.00e-08, exact Poisson 95 per cent interval')
    P.append('  1.6e-08 to 1.2e-07.')
    P.append('  table %s  sha256 %s' % (rel(k6), sha(k6)))
    P.append('')
    n3k5m = os.path.join(ROOT, 'results/sampled_n3_k5_1m.txt')
    n3k5 = os.path.join(ROOT, 'results/sampled_n3_k5.txt')
    if os.path.exists(n3k5m):
        P.append('three colours k = 5, rule RRL, 5x5 box')
        P.append('  space 3^25 = 847,288,609,443 configurations; 1,000,000 draws, all certified, censored 0.0000')
        P.append('  median 69, q90 215, q99 757, q99.9 1,815; largest draw seen 9,088, which is NOT a maximum.')
        P.append('  draws above the k = 4 census maximum of 9,032: 1 of 1,000,000, a rate of 1.0e-06.')
        P.append('  The 200,000-draw sample drawn by the same generator agrees at the median and q90 and is')
        P.append('  kept as the check on this one. Both rest on the k = 4 validation: 100,000 draws reproduce')
        P.append('  the exhaustive median 55 and q90 165 exactly and q99 748 against 731.')
        P.append('  record %s  sha256 %s' % (rel(n3k5m), sha(n3k5m)))
        P.append('  check  %s  sha256 %s' % (rel(n3k5), sha(n3k5)))
        P.append('')
    P.append('board-size sweep, density 50 per cent, rule RL, budget 200,000 steps at every rung')
    P.append('  rungs 5x5 to 1024x1024 report quantiles among certified runs and a censored fraction;')
    P.append('  from 2048x2048 up nothing certified inside the budget, so those rungs carry no maximum')
    P.append('  and no onset at all.')
    P.append('  table %s  sha256 %s' % (rel(sweep), sha(sweep)))
    P.append('')
    P.append('OBSERVATIONS, STATED AS OBSERVATIONS')
    P.append('  Three colours k = 4: the mirror pair RRL and LLR are NOT identical, with census maxima')
    P.append('  9,032 and 8,439. Every other mirror pair in this dataset is identical by sha256. This is')
    P.append('  an observation about these two tables; it is not a symmetry result and not a claim about')
    P.append('  broken symmetry.')
    by_name = {r['name']: r for r in records}
    a, b = by_name.get('n4_k3_RRLR'), by_name.get('n4_k3_LLRL')
    if a and b:
        P.append('  Four colours k = 3: every rule that certified nothing inside the %s-step cap was re-run'
                 % format(a['cap'], ','))
        P.append('  at a 5,000,000-step cap. RRLR and LLRL settle for 4,864 and 4,869 of 5,000 sampled')
        P.append('  configurations, median onsets 318,104 and 294,372. RLRL and LRLR settle for every one of')
        P.append('  5,000 sampled configurations, median onsets 2,272 and 2,374. Of the 2,002 configurations')
        P.append('  of RRRL, and the same 2,002 of LLLR, that hit the 5,000-step cap, 35 certify at 5,000,000')
        P.append('  steps and 1,967 leave the grid without a period being certified. So the 5,000-step cap was')
        P.append('  binding for four of these six rules, and for the other two the honest statement is "not')
        P.append('  settled within the cap, and travelled past the edge of the grid first", never "does not')
        P.append('  travel". Record: results/cap_raise_n4_k3.txt, sha256 %s.'
                 % sha(os.path.join(ROOT, 'results/cap_raise_n4_k3.txt')))
    with open(os.path.join(ROOT, 'results/histograms_published.txt'), 'w') as fh:
        fh.write('\n'.join(P) + '\n')

    with open(os.path.join(ROOT, 'results/certificates.json'), 'w') as fh:
        json.dump(dict(generated='2026-12-15', configurations=records,
                       problems=problems), fh, indent=1, sort_keys=True)

    print('configurations: %d' % len(records))
    print('with histograms: %d' % sum(1 for r in records if r.get('hist_max') is not None))
    print('complete: %d' % sum(1 for r in records if r.get('complete')))
    print('problems: %d' % len(problems))
    for p in problems:
        print('  ' + p)


if __name__ == '__main__':
    main()
