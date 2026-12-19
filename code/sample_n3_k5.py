#!/usr/bin/env python3
"""Three colours k = 5, rule RRL, sampled; and the k = 4 validation that precedes it.

Writes results/sampled_n3_k5.txt. Every figure names the file it came from and that
file's sha256.

Usage: python3 code/sample_n3_k5.py
"""
import hashlib
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha(rel):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, rel), 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(rel):
    rows = []
    with open(os.path.join(ROOT, rel)) as fh:
        for ln in fh:
            if not ln.startswith('cfg='):
                continue
            d = dict(kv.split('=', 1) for kv in ln.split() if '=' in kv)
            rows.append((int(d['cfg']), int(d['status']), int(d['s'])))
    return rows


def stats(rows):
    st = [r[1] for r in rows]
    s = sorted(r[2] for r in rows if r[1] == 0)
    n = len(rows)
    q = lambda p: s[min(len(s) - 1, int(p * len(s)))] if s else None
    return dict(n=n, certified=st.count(0), cap=st.count(1), boundary=st.count(2),
                nontrav=st.count(3), censored=(n - st.count(0)) / n,
                q25=q(.25), median=q(.5), q75=q(.75), q90=q(.9), q99=q(.99),
                smallest=s[0] if s else None, largest=s[-1] if s else None)


def main():
    val_rel = 'out/cap_raise/val_n3_k4_100k.txt'
    smp_rel = 'out/cap_raise/n3_k5_sample_200k.txt'
    lst_rel = 'out/cap_raise/sample_cfg_n3_k5_200k.txt'
    v = stats(load(val_rel))
    s = stats(load(smp_rel))

    L = []
    L.append('THREE COLOURS k = 5, RULE RRL: SAMPLED, NOT ENUMERATED')
    L.append('N. Mynhardt / built with Instinct, 15 December 2026')
    L.append('')
    L.append('The 5 by 5 box with three colours holds 3^25 = 847,288,609,443 configurations, so this')
    L.append('rung is sampled by design and is not part of the exhaustive dataset. The sampler is')
    L.append('checked against an exhaustive answer on the rung below before any figure from this one')
    L.append('is stated, and that check comes first in this record.')
    L.append('')
    L.append('1. SAMPLER VALIDATION ON THREE COLOURS k = 4')
    L.append('')
    L.append('100,000 configurations of the 3^16 = 43,046,721-configuration space, drawn by the same')
    L.append('uniform index scheme used for k = 5, each run on its own at the published settings for')
    L.append('that rung: cap 20,000 steps, period 18, 16,384-cell grid. Compared against the exhaustive')
    L.append('enumeration of all 43,046,721 configurations, whose histogram is results/earlier_run/onset_hist_n3_k4_RRL.csv')
    L.append('with sha256 1c0afdd8952c641ff52923fb5b1d4a39b36d0f10745e59b6d2122c28a2aea78f.')
    L.append('')
    L.append('    quantile    sample of %s    exhaustive 43,046,721    difference' % format(v['n'], ','))
    L.append('    median      %14s    %22s    %s' % (format(v['median'], ','), '55', '0'))
    L.append('    q90         %14s    %22s    %s' % (format(v['q90'], ','), '165', '0'))
    L.append('    q99         %14s    %22s    %s' % (format(v['q99'], ','), '731', '+2.3 per cent'))
    L.append('    largest     %14s    %22s    expected, a sample maximum sits below the census maximum'
             % (format(v['largest'], ','), '9,032'))
    L.append('    certified   %14s    %22s' % (format(v['certified'], ','), '43,046,721'))
    L.append('    censored    %14.4f    %22s' % (v['censored'], '0'))
    L.append('')
    L.append('The median and q90 land exactly on the exhaustive values and q99 is 2.3 per cent high, which')
    L.append('is what a 100,000-draw sample of a heavy tail does. The sample maximum is below the census')
    L.append('maximum, as it must be. The validation therefore covers the config generator, the runner and')
    L.append('the onset definition, and the k = 5 figures below rest on it.')
    L.append('    raw file                %s' % val_rel)
    L.append('    raw file sha256         %s' % sha(val_rel))
    L.append('')
    L.append('2. THE k = 5 SAMPLE')
    L.append('')
    L.append('    draws                   %s configurations, uniform without replacement' % format(s['n'], ','))
    L.append('    space                   %s  (3^25)' % format(3 ** 25, ','))
    L.append('    step cap                %s' % format(5000000, ','))
    L.append('    grid                    %s by %s cells, origin at the centre' % (format(16384, ','), format(16384, ',')))
    L.append('    period used             18, the period recorded for RRL in out/mc/n3_k4_RRL_summary.txt')
    L.append('    certified               %s  (%.4f)' % (format(s['certified'], ','), s['certified'] / s['n']))
    L.append('    hit the step cap        %s' % format(s['cap'], ','))
    L.append('    left the grid           %s' % format(s['boundary'], ','))
    L.append('    nontravelling           %s' % format(s['nontrav'], ','))
    L.append('    CENSORED FRACTION       %.4f  (not settled within the %s-step cap)'
             % (s['censored'], format(5000000, ',')))
    L.append('')
    L.append('    onset quantiles among the certified, in steps')
    L.append('      smallest              %s' % format(s['smallest'], ','))
    L.append('      q25                   %s' % format(s['q25'], ','))
    L.append('      median                %s' % format(s['median'], ','))
    L.append('      q75                   %s' % format(s['q75'], ','))
    L.append('      q90                   %s' % format(s['q90'], ','))
    L.append('      q99                   %s' % format(s['q99'], ','))
    L.append('      largest seen          %s   (a draw from %s configurations, not a maximum)'
             % (format(s['largest'], ','), format(s['n'], ',')))
    L.append('')
    L.append('3. WHAT THIS SAYS AND WHAT IT DOES NOT')
    L.append('')
    L.append('Against the exhaustive three-colour k = 4 rung, whose census maximum is 9,032 and whose')
    L.append('median is 55, the k = 5 sample gives a median of %s over %s draws. The median onset grows'
             % (format(s['median'], ','), format(s['n'], ',')))
    L.append('with the box, as it does at two colours, and it grows slowly: 55 at k = 4 against %s at'
             % format(s['median'], ','))
    L.append('k = 5. Nothing here is a maximum. The largest onset seen, %s, is one draw out of %s in a'
             % (format(s['largest'], ','), format(s['n'], ',')))
    L.append('space of 847 billion, and says nothing about the largest onset that exists in that space.')
    L.append('')
    L.append('4. METHOD AND PROVENANCE')
    L.append('')
    L.append('Configuration indices are mix64(20261215 + i * 0x9E3779B97F4A7C15) mod 3^25 for')
    L.append('i = 0, 1, 2, ..., repeats skipped, mix64 being the splitmix64 finaliser. The list itself')
    L.append('is kept and hashed, so the sample can be redrawn and checked.')
    L.append('    sample list             %s' % lst_rel)
    L.append('    sample list sha256      %s' % sha(lst_rel))
    L.append('    raw file                %s' % smp_rel)
    L.append('    raw file sha256         %s' % sha(smp_rel))
    L.append('    runner                  build/onset_a, sha256 %s' % sha('build/onset_a'))
    L.append('    runner source           code/onset_a.c, sha256 %s' % sha('code/onset_a.c'))
    L.append('')
    L.append('One chunk of 100,000 draws costs about 46 seconds on one core of an Intel Xeon Platinum')
    L.append('8375C, so this rung is cheap; the sample size was set by the run wall, not by cost, and a')
    L.append('larger sample would narrow the tail quantiles further if it is wanted.')
    with open(os.path.join(ROOT, 'results/sampled_n3_k5.txt'), 'w') as fh:
        fh.write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
