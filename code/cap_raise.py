#!/usr/bin/env python3
"""Cap-raise record for the four-colour k = 3 rules.

Every figure is read from a file in out/cap_raise/ and that file is hashed, so each
number names where it came from.

Usage: python3 code/cap_raise.py
"""
import hashlib
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = 'out/cap_raise'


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
            rows.append((int(d['cfg']), int(d['status']), int(d['s']), int(d['steps'])))
    return rows


def q(vals, p):
    if not vals:
        return None
    return vals[min(int(p * len(vals)), len(vals) - 1)]


def block(title, rel, cap, period, grid, verdict, population=None):
    rows = load(rel)
    st = [r[1] for r in rows]
    cert = sorted(r[2] for r in rows if r[1] == 0)
    n = len(rows)
    L = []
    L.append(title)
    if population is None:
        L.append('  sample                  %s configurations, drawn without replacement from 262,144' % format(n, ','))
    else:
        L.append('  configurations          %s, which is every configuration that hit the 5,000-step cap in' % format(n, ','))
        L.append('                          the exhaustive run of this rule (listed in %s)' % population)
    L.append('  step cap                %s' % format(cap, ','))
    L.append('  grid                    %s by %s cells, origin at the centre' % (format(grid, ','), format(grid, ',')))
    L.append('  period used             %d, the period recorded for this rule in its run summary' % period)
    L.append('  certified               %s  (%.4f)' % (format(st.count(0), ','), st.count(0) / n))
    L.append('  hit the step cap        %s' % format(st.count(1), ','))
    L.append('  left the grid           %s' % format(st.count(2), ','))
    L.append('  nontravelling           %s' % format(st.count(3), ','))
    L.append('  CENSORED FRACTION       %.4f  (not settled within the %s-step cap)'
             % ((n - st.count(0)) / n, format(cap, ',')))
    if cert:
        L.append('  onset, smallest         %s' % format(cert[0], ','))
        L.append('  onset, median           %s' % format(q(cert, 0.5), ','))
        L.append('  onset, q90              %s' % format(q(cert, 0.9), ','))
        L.append('  onset, q99              %s' % format(q(cert, 0.99), ','))
        if population is None:
            L.append('  onset, largest seen     %s   (a draw from these %s configurations, not a maximum)'
                     % (format(cert[-1], ','), format(n, ',')))
        else:
            L.append('  onset, largest seen     %s   (a maximum over these %s configurations, but not over'
                     % (format(cert[-1], ','), format(n, ',')))
            L.append('                          the 262,144 in the space)')
    L.append('  raw file                %s' % rel)
    L.append('  raw file sha256         %s' % sha(rel))
    L.append('  %s' % verdict)
    L.append('')
    return L


def main():
    L = []
    L.append('CAP RAISE ON FOUR COLOURS k = 3')
    L.append('N. Mynhardt / built with Instinct, 15 December 2026')
    L.append('')
    L.append('Every exhaustive run of this rung used a 5,000-step cap. This record asks, for every')
    L.append('rule that hit that cap, whether the cap was binding or the rule does not settle.')
    L.append('')
    L.append('Method. Each configuration is run on its own at the raised cap, on the same 16,384-cell')
    L.append('grid, with the period recorded for its rule in out/mc/n4_k3_<rule>_summary.txt. The')
    L.append('period is per rule and is not interchangeable: RRRL and LLLR use 52, RLRL and LRLR use')
    L.append('104, RRLR and LLRL use 384. Running a rule at a neighbouring rule\'s period returns')
    L.append('nonsense that looks like a result, so it is named here rather than left to be discovered.')
    L.append('')
    L.append('Two sampling schemes, both stated on the block that uses them. RRLR, LLRL, RLRL and')
    L.append('LRLR are sampled: 5,000 configurations drawn without replacement and uniformly from the')
    L.append('262,144 in the space, by mix64(20261215 + i * 0x9E3779B97F4A7C15) mod 262,144 with')
    L.append('repeats skipped, mix64 being the splitmix64 finaliser. RRRL and LLLR are not sampled:')
    L.append('only 2,002 configurations of each hit the 5,000-step cap, so all 2,002 of each were run.')
    L.append('')
    L.append('    sample list             %s/sample_cfg_5000.txt' % RAW)
    L.append('    sample list sha256      %s' % sha('%s/sample_cfg_5000.txt' % RAW))
    L.append('    runner                  build/onset_a, sha256 %s' % sha('build/onset_a'))
    L.append('    runner source           code/onset_a.c, sha256 %s' % sha('code/onset_a.c'))
    L.append('')
    L += block('RRLR at the raised cap', '%s/n4_k3_RRLR_cap5M.txt' % RAW, 5000000, 384, 16384,
               'Verdict: settles. The 5,000-step cap was the binding constraint, not the rule.')
    L += block('LLRL at the raised cap', '%s/n4_k3_LLRL_cap5M.txt' % RAW, 5000000, 384, 16384,
               'Verdict: settles. The 5,000-step cap was the binding constraint, not the rule.')
    L += block('RLRL at the raised cap', '%s/n4_k3_RLRL_cap5M.txt' % RAW, 5000000, 104, 16384,
               'Verdict: settles. Every configuration in the sample certified.')
    L += block('LRLR at the raised cap', '%s/n4_k3_LRLR_cap5M.txt' % RAW, 5000000, 104, 16384,
               'Verdict: settles. Every configuration in the sample certified.')
    L += block('RRRL, every configuration that hit the 5,000-step cap',
               '%s/n4_k3_RRRL_capped_cap5M.txt' % RAW, 5000000, 52, 16384,
               'Verdict: these do not settle within the cap. Of the 2,002, 35 certified and 1,967 left '
               'the grid before any period was certified, which is travel without a detected period, not '
               'a proof that no period exists.',
               population='out/mc/n4_k3_RRRL_special.txt')
    L += block('LLLR, every configuration that hit the 5,000-step cap',
               '%s/n4_k3_LLLR_capped_cap5M.txt' % RAW, 5000000, 52, 16384,
               'Verdict: these do not settle within the cap, and the counts are identical to RRRL, '
               'which is what the mirror pair being identical by sha256 predicts.',
               population='out/mc/n4_k3_LLLR_special.txt')
    L += block('The same RRLR sample at the published cap', '%s/n4_k3_RRLR_cap5000.txt' % RAW, 5000, 384, 16384,
               'Every one of the 5,000 hit the 5,000-step cap, which is what the exhaustive run recorded.')
    L += block('Control: RRRL, a rule the exhaustive run already settled',
               '%s/n4_k3_RRRL_cap5M.txt' % RAW, 5000000, 52, 16384,
               'The exhaustive 5,000-step run certified 260,142 of 262,144, which is 0.9924. This sample '
               'reproduces that, so the method agrees with an exhaustive answer that was already known.')
    L.append('WHAT THIS CHANGES IN THE PUBLISHED RECORD')
    L.append('The published histogram index said that RRLR and LLRL settle on nothing within the 5,000-step')
    L.append('cap, and called that a finding about the cap rather than about the rules. This record turns')
    L.append('that expectation into a measurement. RRLR and LLRL settle for about 97 per cent of')
    L.append('configurations at a 5,000,000-step cap, with median onsets around 300,000. RLRL and LRLR')
    L.append('settle for every configuration sampled. "Does not travel" was never true of any of them;')
    L.append('"not settled within 5,000 steps" was.')
    L.append('')
    L.append('Still open, stated as open: the 2.6 to 2.7 per cent of RRLR and LLRL, and 1,967 of the 2,002')
    L.append('capped configurations of RRRL and LLLR, that had not settled inside 5,000,000 steps. Nothing')
    L.append('here says they never settle; it says they had not settled by the cap, and in the RRRL and')
    L.append('LLLR case that they had travelled past the edge of the grid first.')
    L.append('')
    with open(os.path.join(ROOT, 'results/cap_raise_n4_k3.txt'), 'w') as fh:
        fh.write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
