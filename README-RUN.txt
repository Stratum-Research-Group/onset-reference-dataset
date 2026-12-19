ONSET REFERENCE DATASET: THE CENSUS CODE
How to build it, how to reproduce the reference numbers, and what is not built yet.
19 December 2026.

WHAT IS IN THIS PACKAGE
  code/onset_a.c        implementation A: dense grid, incremental ring, enumerates a family
  code/onset_b.c        implementation B: independent implementation, hash-grid trace
  code/onset_disp.py    the displacement-convention onset detector (a second definition, see below)
  code/compare_ab.py    the verifier: compares A's records against B's line by line
  code/certificates.py  collects per-dataset records into results/certificates.txt
  code/ladder.py        the declarative ladder: every family, chunked and resumable
  code/toolkit.py       sums chunk histograms into the published per-family histogram
  code/hist_to_csv.py   converts a binary histogram to the published CSV
  CONVENTIONS.md        the definitions every number here rests on
  expected/             the exact output of the reference commands, captured, not typed

  This package is code. The data it produces is not in it: the histograms, the
  per-configuration certificates and the chunk files stay in the repository.

BUILD
  gcc -O2 -o onset_a code/onset_a.c
  gcc -O2 -o onset_b code/onset_b.c

THE REFERENCE CONFIGURATION
  Two colours, k = 6, configuration 53917996390: the 6 by 6 box centred on the
  ant, 18 black cells, which is chunk 0 / j 0 of the seeded k = 6 sample. Every
  wider run is checked against these numbers. If a wider run does not reproduce
  them on this configuration, the wider run is wrong, not the reference.

  Run it:
    ./onset_a one 2 6 53917996390 12000 104 4096 0 RL
    ./onset_b one 2 6 53917996390 12000 104 0 RL
    python3 code/onset_disp.py 2 6 53917996390 12000 RL

  onset_a prints:
    cfg=53917996390 status=0 s=1866 steps=4050 disp=2,-2 fpos=47,-51 bbox=-11,-15,11,8 period=104
    cells [[-2,-3,1],[-1,-3,1],[2,-3,1],[-3,-2,1],[-1,-2,1],[1,-2,1],[-3,-1,1],[-1,-1,1],[1,-1,1],[2,-1,1],[1,0,1],[2,0,1],[-3,1,1],[-1,1,1],[0,1,1],[-2,2,1],[1,2,1],[2,2,1]]

  onset_b prints:
    b: configs=1 certified=1 onset_mismatch=0 bbox_mismatch=0
    53917996390 0 1866 4050 2 -2 -11 -15 11 8 1866 1

  onset_disp.py prints:
    cfg=53917996390 ncol=2 k=6 cap=12000 rule=RL
    period=104 onset=1968 drift=(2,-2) settled=yes

  Read as: onset 1866, completion 4050, period 104, drift (+2,-2), status 0
  (certified). The displacement onset is 1968.

  The last two fields of the onset_b line are its own re-check: 1866 is the
  recomputed onset and 1 says the bounding box was recomputed and matched. Both
  implementations agree on this configuration field for field, which is the point
  of having two.

TWO ONSET DEFINITIONS, AND WHY BOTH ARE HERE
  A and B define the onset on the TURN trace: the last step at which t[n] differs
  from t[n+P], P being the rule's highway period (104 for the classic two-colour
  rule). onset_disp.py defines it on the POSITION trace: search p in 1..200 over
  the last 1,200 steps, then walk back to the last index where the displacement
  relation fails. On the reference configuration the two give 1866 and 1968, a
  gap of 102, one period less two steps. Both find period 104 and drift (+2,-2).
  The gap is a property of the two definitions, not an error in either, and a
  histogram that mixes them is shifted by roughly one period. Keep them apart.

A WORKED VERIFICATION THAT TAKES A TENTH OF A SECOND
  ./onset_a enum 3 3 0 19683 20000 18 16384 /tmp/n3k3 0 0 RRL
  prints: certified=19683 cap=0 boundary=0 nontravel=0 smin=0 smax=3383 wall=0.10
  which is exactly the row recorded for three colours, k = 3, rule RRL in the
  repository's summary: 19,683 configurations, all certified, onset 0 to 3,383.
  This is the cheapest end-to-end check that the shipped code still produces the
  published numbers.

THE VERIFIER
  python3 code/compare_ab.py <k> <A-records.csv> <B-records.txt>

  One family at a time. A's per-configuration CSV has the configuration index in
  the first column, then the onset, completion, drift and bounding-box fields;
  B's per-configuration line output has the same values in its own order. The
  verifier reports how many configurations were compared and how many disagreed,
  printing the first three disagreements, and it also checks B's own recomputed
  onset and bounding box against the values B recorded.

  The two input files are the per-configuration records the family runs write into
  the repository's out/ tree. They are not in this package, so this command is not
  demonstrated here. What is demonstrated above is the agreement of the two
  implementations on the reference configuration, field for field.

RUNTIMES MEASURED ON THIS MACHINE (single core, today)
  reference configuration     onset_a 0.001 s, onset_b 0.009 s
  three colours k=3, RRL      19,683 configurations, 0.10 s wall, cap 20,000, grid 16,384
  For the full families, the repository's own record: two colours k = 5,
  33,554,432 configurations, 35 minutes of one core. The k = 6 two-colour sample
  of 100,000,000 draws is about 130 hours in Python at 4.65 ms a draw, or about
  50 seconds per 200,000-draw chunk in C.
  These are wall-clock numbers from one machine, not a benchmark.

WHAT IS NOT BUILT YET
  1. The exhaustive k = 6 cell. The 6 by 6 two-colour box holds 68,755,006,208
     colourings. That family is SAMPLED, never enumerated: 100,000,000 draws,
     seeded 20261214, density 50 per cent, and the sample is labelled as a sample
     everywhere it appears. There is no exhaustive k = 6 row and none may be
     quoted as one.

  2. Completion and drift histograms. The published histograms are ONSET
     histograms only (results/onset_hist_*.csv). The completion distribution and
     the drift distribution are not built for any family, although the write-up
     describes them as part of the published set.

  3. A single-certificate verifier with a corruption test. compare_ab.py compares
     the two implementations over a whole family, and certificates.py collects
     records; neither takes one certificate, re-derives it and rejects a
     deliberately corrupted one. That gate is open.

  4. A public repository. Nothing here is published. The code and the data live in
     the local repository only.

  5. One command that rebuilds the whole census. code/ladder.py owns five families
     (two colours k = 5, five colours k = 3 under two rules, three colours k = 4
     under two rules) and reports all five COMPLETE as of today. The two-colour
     k = 1..4 families, three colours k = 3, and the four-colour k = 3 rules were
     produced by separate scripts and are not in the ladder plan, so no single
     entry point rebuilds every row of the published table.

RUNNING A WHOLE FAMILY
  python3 code/ladder.py status      # what is done, what is pending, in plan order
  python3 code/ladder.py run 1       # run one pending chunk, then rewrite the manifest
  Each chunk writes its own histogram and summary, so a killed run costs the chunk
  in flight and nothing else. toolkit.py then sums the chunks.
