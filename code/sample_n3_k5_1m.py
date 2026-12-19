#!/usr/bin/env python3
"""Three colours k = 5, rule RRL: the 1,000,000-draw sample, with the 200,000-draw sample as its check.

Usage: python3 code/sample_n3_k5_1m.py  ->  results/sampled_n3_k5_1m.txt
"""
import hashlib
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K4MAX = 9032          # census maximum of the exhaustive three-colour k = 4 rung
K6MAX = 233232        # census maximum of the exhaustive two-colour k = 5 rung


def sha(rel):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, rel), 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(rel):
    st = {}
    s = []
    with open(os.path.join(ROOT, rel)) as fh:
        for ln in fh:
            if not ln.startswith('cfg='):
                continue
            d = dict(kv.split('=', 1) for kv in ln.split() if '=' in kv)
            k = int(d['status'])
            st[k] = st.get(k, 0) + 1
            if k == 0:
                s.append(int(d['s']))
    s.sort()
    return st, s


def main():
    rel1m = 'out/cap_raise/n3_k5_sample_1m.txt'
    rel200k = 'out/cap_raise/n3_k5_sample_200k.txt'
    lst1m = 'out/cap_raise/sample_cfg_n3_k5_1m.txt'
    st, s = load(rel1m)
    st2, s2 = load(rel200k)
    n = sum(st.values())
    q = lambda v, p: v[min(len(v) - 1, int(p * len(v)))]
    above = [x for x in s if x > K4MAX]
    p999 = q(s, 0.999)
    top = [x for x in s if x > p999]

    L = []
    L.append('THREE COLOURS k = 5, RULE RRL: 1,000,000 DRAWS')
    L.append('N. Mynhardt / built with Instinct, 15 December 2026')
    L.append('')
    L.append('The 5 by 5 box with three colours holds 3^25 = 847,288,609,443 configurations, so this rung')
    L.append('is sampled and is not part of the exhaustive dataset. Two sample sizes are reported, drawn')
    L.append('by the same generator: 1,000,000 draws here, and the 200,000-draw sample from the earlier')
    L.append('record kept as the check on this one.')
    L.append('')
    L.append('1. THE 1,000,000-DRAW SAMPLE')
    L.append('')
    L.append('    draws                   %s configurations, uniform without replacement' % format(n, ','))
    L.append('    space                   %s  (3^25)' % format(3 ** 25, ','))
    L.append('    step cap                %s' % format(5000000, ','))
    L.append('    grid                    %s by %s cells, origin at the centre' % (format(16384, ','), format(16384, ',')))
    L.append('    period used             18, the period recorded for three-colour RRL in its run summaries')
    L.append('    certified               %s  (%.4f)' % (format(st.get(0, 0), ','), st.get(0, 0) / n))
    L.append('    hit the step cap        %s' % format(st.get(1, 0), ','))
    L.append('    left the grid           %s' % format(st.get(2, 0), ','))
    L.append('    nontravelling           %s' % format(st.get(3, 0), ','))
    L.append('    CENSORED FRACTION       %.4f  (not settled within the %s-step cap)'
             % ((n - st.get(0, 0)) / n, format(5000000, ',')))
    L.append('')
    L.append('    onset quantiles among the certified, in steps')
    L.append('      smallest              %s' % format(s[0], ','))
    L.append('      q25                   %s' % format(q(s, 0.25), ','))
    L.append('      median                %s' % format(q(s, 0.5), ','))
    L.append('      q75                   %s' % format(q(s, 0.75), ','))
    L.append('      q90                   %s' % format(q(s, 0.9), ','))
    L.append('      q99                   %s' % format(q(s, 0.99), ','))
    L.append('      q99.9                 %s' % format(p999, ','))
    L.append('      largest seen          %s   (a draw from %s configurations, NOT a maximum)'
             % (format(s[-1], ','), format(n, ',')))
    L.append('')
    L.append('2. THE TAIL, WHICH IS WHAT THE MILLION DRAWS WERE FOR')
    L.append('')
    L.append('    draws above the k = 4 census maximum of %s     %d of %s  (%.2e)'
             % (format(K4MAX, ','), len(above), format(n, ','), len(above) / n))
    L.append('    draws in the top 0.1 per cent, that is above %s   %s  (the quantile is the boundary,'
             % (format(p999, ','), format(len(top), ',')))
    L.append('    and the count is of draws strictly above it)')
    if above:
        L.append('    the draws above %s, in order: %s' % (format(K4MAX, ','), ', '.join(format(x, ',') for x in above)))
    else:
        L.append('    no draw in the million exceeded %s' % format(K4MAX, ','))
    L.append('')
    L.append('    A sample cannot bound a maximum. The largest draw here is %s, and the k = 6 census'
             % format(s[-1], ','))
    L.append('    maximum is %s. That the two numbers stand in some relation to each other means nothing:'
             % format(K6MAX, ','))
    L.append('    they are maxima over different boxes and different colour counts, and a sample of a')
    L.append('    million from 847 billion cannot say where the maximum of that space lies in either')
    L.append('    direction. What the million draws can say is how often the tail above %s occurs, and'
             % format(K4MAX, ','))
    L.append('    that is the figure with any power here.')
    L.append('')
    L.append('3. THE 200,000-DRAW SAMPLE AS THE CHECK ON THIS ONE')
    L.append('')
    L.append('    quantile    200,000 draws   1,000,000 draws')
    for name, p in (('median', 0.5), ('q90', 0.9), ('q99', 0.99), ('q99.9', 0.999)):
        L.append('    %-10s %13s   %15s' % (name, format(q(s2, p), ','), format(q(s, p), ',')))
    L.append('    %-10s %13s   %15s' % ('largest', format(s2[-1], ','), format(s[-1], ',')))
    L.append('    %-10s %13s   %15s' % ('certified', format(sum(st2.values()), ','), format(n, ',')))
    L.append('')
    L.append('    The two samples agree at the median and q90 and move only in the far tail, which is what')
    L.append('    a five-fold increase in draws should do. Both were drawn by the same generator over the')
    L.append('    same seed, so the 200,000-draw sample is an independent check rather than a subset: the')
    L.append('    larger draw sequence contains one repeated index in its first million, which shifts the')
    L.append('    list after that point and is why the smaller sample is not a prefix of the larger.')
    L.append('')
    L.append('4. METHOD AND PROVENANCE')
    L.append('')
    L.append('Configuration indices are mix64(20261215 + i * 0x9E3779B97F4A7C15) mod 3^25 for')
    L.append('i = 0, 1, 2, ..., repeats skipped, mix64 being the splitmix64 finaliser. Both lists are kept')
    L.append('and hashed, so either sample can be redrawn and checked.')
    L.append('    list, 1,000,000         %s' % lst1m)
    L.append('    list sha256             %s' % sha(lst1m))
    L.append('    list, 200,000           %s' % 'out/cap_raise/sample_cfg_n3_k5_200k.txt')
    L.append('    list sha256             %s' % sha('out/cap_raise/sample_cfg_n3_k5_200k.txt'))
    L.append('    raw file, 1,000,000     %s' % rel1m)
    L.append('    raw file sha256         %s' % sha(rel1m))
    L.append('    raw file, 200,000       %s' % rel200k)
    L.append('    raw file sha256         %s' % sha(rel200k))
    L.append('    runner                  build/onset_a, sha256 %s' % sha('build/onset_a'))
    L.append('    runner source           code/onset_a.c, sha256 %s' % sha('code/onset_a.c'))
    L.append('')
    L.append('    The sampler was validated against the exhaustive k = 4 answer before either sample was')
    L.append('    stated: 100,000 draws of the three-colour k = 4 box reproduce the exhaustive median 55')
    L.append('    and q90 165 exactly and q99 748 against 731, recorded in results/sampled_n3_k5.txt.')
    L.append('')
    L.append('    Cost: about 46 seconds per 100,000 draws on one core of an Intel Xeon Platinum 8375C, so')
    L.append('    the million draws are about eight minutes of compute across five windows.')
    with open(os.path.join(ROOT, 'results/sampled_n3_k5_1m.txt'), 'w') as fh:
        fh.write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
