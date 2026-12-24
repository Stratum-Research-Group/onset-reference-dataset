ONSET REFERENCE DATASET: COVERAGE, SCHEMA AND WHAT IS STILL OUTSTANDING
19 December 2026, revised 25 December 2026. This file states coverage exactly. Where something is not
finished it says so and gives the measured number, not an estimate dressed up.
Every family carries the step cap it was measured at: a family that certifies
nothing is empty AT THAT CAP, not empty.

1. WHAT IS EXHAUSTIVE, AND AT WHAT CAP

  Twenty-seven families, every colouring of the k by k box enumerated, no draws.
  127,853,860 configurations in total.

    family       rule  configurations         cap   certified  not cert.  files  onset hist sha256

    n2_k1        RL              2     5000000           2           0          1  9ad0aef5032e637b
    n2_k2        RL             16     5000000          16           0          1  bb6235776d337ea5
    n2_k3        RL            512     5000000         512           0          1  b9ff2f6382d1480b
    n2_k4        RL          65536     5000000       65536           0          1  f8085fcf05637a7d
    n2_k5        RL       33554432     5000000    33554432           0         26  19316143505a9596
    n3_k3_RRL    RRL         19683       20000       19683           0          1  587f796ec6153454
    n3_k3_LLR    LLR         19683       20000       19683           0          1  6746331384bd1e3f
    n3_k4_RRL    RRL      43046721       20000    43046721           0          8  1b26b079ff3261f7
    n3_k4_LLR    LLR      43046721       20000    43046721           0          8  e13d0e0fb8f183ce
    n4_k3_RRRL   RRRL       262144      200000      260177        1967          1  012726c5e1e3b9dc
    n4_k3_LLLR   LLLR       262144      200000      260177        1967          1  efd3241f64e17358
    n4_k3_RLRL   RLRL       262144        5000      158720      103424          1  05aaef012f3e6202
    n4_k3_LRLR   LRLR       262144        5000      158720      103424          1  4969cd69f58849f0
    n4_k3_RRLR   RRLR       262144      200000      104004      158140          1  3a404859c02915ec
    n4_k3_LLRL   LLRL       262144      200000      104004      158140          1  9ce28b683de27d1b
    n4_k3_LLLL   LLLL       262144      200000           0      262144          1  614d8049aa9426e0
    n4_k3_RRRR   RRRR       262144      200000           0      262144          1  b0a788f57b03a962
    n4_k3_LLRR   LLRR       262144      200000           0      262144          1  9e6575ba809e7912
    n4_k3_RRLL   RRLL       262144      200000           0      262144          1  b942bf04d0e407ec
    n4_k3_LRLL   LRLL       262144      200000           0      262144          1  1d5d972624391dfa
    n4_k3_RLRR   RLRR       262144      200000           0      262144          1  c4197923ed43c6ed
    n4_k3_LRRL   LRRL       262144      200000           0      262144          1  5b3cfac163638cc5
    n4_k3_RLLR   RLLR       262144      200000           0      262144          1  9676259950ae9254
    n4_k3_LRRR   LRRR       262144      200000           0      262144          1  9948493200939deb
    n4_k3_RLLL   RLLL       262144      200000           0      262144          1  127d27e1479430a1
    n5_k3_RRRRL  RRRRL     1953125       20000     1953125           0          8  d647e3cafb3ac999
    n5_k3_LLLLR  LLLLR     1953125       20000     1953125           0          8  40ea75046d17893f

  Two of them were first measured at a 5,000-step cap, and the sentence they
  carried was about the cap rather than about the rule: n4_k3_RRLR and
  n4_k3_LLRL were run at cap 5,000, every one of their 262,144 configurations
  capped, and the onset undefined for all of them. There is no highway within
  5,000 steps for any configuration of either family, and a family that
  certifies nothing at a cap is empty at that cap, not empty. A probe of 1,000
  configurations per family at a 1,000,000-step cap found 743 and 763 of 1,000
  certifying, rising to 972 and 979 at 5,000,000, so the zeros were the cap.
  Both families have now been re-run at cap 200,000, period 384 and grid 16384
  unchanged: 104,004 of 262,144 certify in each, 158,140 cap out in each, and
  the two rows above read 104,004 certified and 158,140 not at 200,000 in place
  of 0 and 262,144 at 5,000.

  Ten more families were added on 20 December 2026, the ten n4_k3 rules the
  earlier census did not carry, each at a 200,000-step cap: n4_k3_LLLL, RRRR,
  LLRR, RRLL, LRLL, RLRR, LRRL, RLLR, LRRR, RLLL. Every one of their 2,621,440
  configurations is enumerated, nothing sampled. None of them certifies at the
  cap, and the split matters: LLLL and RRRR are non-travelling for all 262,144
  configurations, the ant never leaves a bounded region, so there is no
  travelling row to test and the zero is a property of the rule. The other
  eight are still travelling when the cap hits - 262,144 capped configurations
  each, none certified, none at the grid boundary - so their sentence is no
  highway within 200,000 steps, which is a statement about the cap as much as
  about the rule. LRRR and RLLL were seen travelling past 200,000 in the
  1,000,000-step probe; that probe stands beside the census as a separate,
  labelled observation and is not the cap.

  Records: 80 files, 127,853,860 data rows, 7,174,092,959 bytes uncompressed,
  1,082,082,900 bytes compressed, largest single compressed file 37,569,200 bytes
  (data/n3_k4_RRL.c005.csv.gz). These are the totals in data/records_index.tsv at
  this commit. The totals printed in the 19 December version of this file,
  7,200,317,321 and 1,089,083,185, were taken before the box-null change (c5fd71e)
  and the cap raise (c9c1531) rewrote sixteen and two record files respectively. Every file's row count, raw bytes, compressed bytes
  and both SHA-256 values are in data/records_index.tsv.

  Where the record files are, exactly: they are NOT in git history. A repository
  carrying them would be about 1.1 GB to clone, so the tree carries the code that
  produces them, their hashes and their index, and the files themselves are
  published as release assets by .github/workflows/records.yml. That workflow
  re-enumerates every chunk from the committed code, checks each chunk's row count
  and uncompressed SHA-256 against data/records_index.tsv, verifies every
  certificate it produced, and only then attaches the files to a release at
  https://github.com/Stratum-Research-Group/onset-reference-dataset/releases ,
  with data/records_index_release.tsv beside them giving the SHA-256 of each asset
  as published. A reader fetches and checks the whole set with one command,
  `sh code/fetch_records.sh`. Until that workflow has been run there is no asset
  to download and the index is the manifest of what the run will produce.

2. WHAT IS NOT DONE YET

  Nothing in the enumeration. All twenty-seven families are enumerated, all of
  them have their records in data/ and their six histograms rebuilt from those
  records, and the sweep of the ten families added at cap 200,000 on 20 December
  2026 is finished and stated in section 3: 2,621,440 rows, 0 failed, 0 skipped.
  The two raised from cap 5,000 to 200,000 are swept too: 524,288 rows, 0 failed,
  0 skipped.

3. WHAT HAS ACTUALLY BEEN VERIFIED

  The verifier is code/verify_c.c, a separate implementation written from the
  definition, with its own generation-stamp grid and trace ring. It recomputes
  the onset, completion, drift, box, period and displacement onset, and it
  enforces na in both directions.

  Every row in the census is swept: 127,853,860 of 127,853,860 rows verified, 0
  failed, 0 skipped. Measured verifier wall time, summed over the runs as each
  chunk finished: about 3,121 s on one core for the seventeen original families,
  of which 130 s is the fourteen smaller families, 2,496 s is two colours k = 5
  and 495 s is the two three colour k = 4 families.

  The ten n4_k3 families at cap 200,000 were swept last, between 00:16 and 15:52
  SAST on 20 December 2026: 2,621,440 rows in 166 chunks, 7,499 s of verifier
  time on one core. Per family that is 32.7 s per 15,000 rows for LRLL and 33.0
  for RLRR, 37.0 to 38.8 for the six between them, and 57.3 and 60.4 for LLLL
  and RRRR, whose rows are non-travelling and so run the full cap without the
  early exit a certificate allows. The
  verifier cannot resume, so a chunked run is one power cut away from an
  unverifiable claim; every chunk's configuration range, row count, result and
  wall time is therefore in results/sweep_n4_k3_cap200000.tsv, and the sum of the
  chunks is the family. Checked from that file: each family's chunks tile
  0..262,143 exactly once, no overlap and no gap, 262,144 rows each, every chunk
  reporting failed 0 and skipped 0.

  The two families raised from cap 5,000 to 200,000, n4_k3_RRLR and
  n4_k3_LLRL, were swept after that change: 524,288 rows in 16 chunks of 32,768,
  every chunk reporting verified with 0 failed and 0 skipped, 793 s of verifier
  time on one core. Each family's eight chunks tile 0..262,143 exactly once, no
  overlap and no gap.

  The published assets have been fetched and checked from outside as well: on
  25 December 2026 all 80 files were downloaded from release records-20261221-2017 and
  each was checked twice, the SHA-256 as published against
  data/records_index_release.tsv and the SHA-256 of the decompressed records against
  data/records_index.tsv. 80 of 80 matched on both, 0 bad, 1,082,082,900 bytes. Two
  spot checks against the verifier were then run on the files as shipped: n3_k3_RRL,
  19,683 rows, verified 19,683, failed 0, skipped 0; and the first 500 rows of
  n4_k3_RRLR at period 384 and cap 200,000, verified 500, failed 0, skipped 0, which is
  one of the two families whose cap was raised.

  There is no sampled verification anywhere in this census, and no family is
  partially verified: a family is swept row by row or it is named as not swept,
  and none is named.

  The box change has been re-swept in full. The box columns were made null on
  rows without a certificate (see CONVENTIONS.md), which changed the bytes of the
  sixteen record files that hold such rows. All sixteen have now been swept again
  under the new rule, reading the shipped data/ files rather than the working
  copies: 4,194,304 of 4,194,304 rows verified, 0 failed, 0 skipped, in 116
  chunks whose ranges, row counts, results and wall times are in
  results/resweep_n4_k3_cap200000.tsv, which carries one extra line for a
  15,000-row duplicate test chunk of RRRL run before its full pass. The sixteen
  families each tile 0..262,143 exactly once, no overlap and no gap. One verifier did all sixteen, built
  byte-identically from code/verify_c.c at the commit that made the change, so
  the sixteen files are one consistent set and not a mixture of before and
  after.

4. THE SAMPLE, AND WHY IT IS NOT THE CENSUS

  results/certificates_sample.csv holds 210 certificate rows, eight per family
  across the twenty-seven families, drawn by position from the records, with the rule
  written out in results/certificates_sample_rule.txt. It exists so a reader can check,
  without downloading a gigabyte, that the published files decode to certificates the
  verifier accepts; it is drawn from the same files the release publishes, and it was
  re-drawn from those files on 25 December 2026. The version it replaces was the
  15 December draw, made before the cap raise, and its n4_k3_RRLR and n4_k3_LLRL rows
  read a cap of 5,000 and no certificate. It establishes nothing about the rows it does
  not contain. Every count in this file comes
  from the records themselves, which hold every configuration in the family.

5. SYMMETRY: HOW MANY OF THE SEVENTEEN ARE THE SAME OBJECT

  Wolfram's 256 elementary rules reduce to 88 under left-right reflection and
  colour complement. The same question for these families has a different
  answer, and the definitions settle most of it before any data is looked at.

  Complement is not available. These families are colourings of the k by k box
  with every other cell colour 0. Complementing a colouring also complements the
  exterior, which becomes colour N-1, and that is a different object from the
  family of the reversed rule, whose exterior is colour 0. The ant leaves the
  box, so the exterior is not decoration. The histograms agree: the one pair
  complement would merge, n4_k3_RLRL and n4_k3_LRLR, has identical onset,
  completion, displacement onset, period and class histograms but a different
  drift histogram, which is what a mirror does and what a complement does not.

  Mirror survives, but only for odd k. Reflecting in x = 0 reverses orientation,
  so L and R swap, and it maps the box onto itself while keeping the ant's cell
  only when k is odd: the box is -floor(k/2) .. floor(k/2) for odd k but
  -k/2 .. k/2-1 for even k, whose centre is not the ant's cell. For even k the
  reflection that maps the box onto itself sends (0,0) to (-1,0).

  Orbits under the mirror: twelve among the seventeen original families, plus
  five pairs among the ten added at cap 200,000 that are listed but not tested.
  Twenty-seven families, seventeen inequivalent objects if those five pairs
  hold.

    family        rule    maps to
    n2_k1         RL      itself (mirror gives LR, not enumerated)
    n2_k2         RL      itself (k even, and the mirror gives LR, not enumerated)
    n2_k3         RL      itself (mirror gives LR, not enumerated)
    n2_k4         RL      itself (k even, and the mirror gives LR, not enumerated)
    n2_k5         RL      itself (mirror gives LR, not enumerated)
    n3_k3_RRL     RRL     n3_k3_LLR, under the mirror
    n3_k3_LLR     LLR     n3_k3_RRL, under the mirror
    n3_k4_RRL     RRL     itself (k even: the mirror is not a symmetry here)
    n3_k4_LLR     LLR     itself (k even: the mirror is not a symmetry here)
    n4_k3_RRRL    RRRL    n4_k3_LLLR, under the mirror
    n4_k3_LLLR    LLLR    n4_k3_RRRL, under the mirror
    n4_k3_RLRL    RLRL    n4_k3_LRLR, under the mirror
    n4_k3_LRLR    LRLR    n4_k3_RLRL, under the mirror
    n4_k3_RRLR    RRLR    n4_k3_LLRL, under the mirror
    n4_k3_LLRL    LLRL    n4_k3_RRLR, under the mirror
    n5_k3_RRRRL   RRRRL   n5_k3_LLLLR, under the mirror
    n5_k3_LLLLR   LLLLR   n5_k3_RRRRL, under the mirror
    n4_k3_LLLL    LLLL    n4_k3_RRRR, under the mirror (not tested)
    n4_k3_RRRR    RRRR    n4_k3_LLLL, under the mirror (not tested)
    n4_k3_LLRR    LLRR    n4_k3_RRLL, under the mirror (not tested)
    n4_k3_RRLL    RRLL    n4_k3_LLRR, under the mirror (not tested)
    n4_k3_LRLL    LRLL    n4_k3_RLRR, under the mirror (not tested)
    n4_k3_RLRR    RLRR    n4_k3_LRLL, under the mirror (not tested)
    n4_k3_LRRL    LRRL    n4_k3_RLLR, under the mirror (not tested)
    n4_k3_RLLR    RLLR    n4_k3_LRRL, under the mirror (not tested)
    n4_k3_LRRR    LRRR    n4_k3_RLLL, under the mirror (not tested)
    n4_k3_RLLL    RLLL    n4_k3_LRRR, under the mirror (not tested)

  The five pairs added on 20 December 2026 are listed as pairs only and are not
  measured, and no onset-based test can measure them: every one of their 262,144
  configurations has no onset step, so the onset histogram is na throughout and
  the comparison below has nothing to compare on them. The mirror is neither
  shown nor refuted for those five. Settling them needs an observable that exists
  at the cap, the extent of the bounded region or the step at which the ant stops
  travelling, and that run has not been made. Until it is, read those five as a
  statement about the definitions and not as a measurement.

  Demonstrated, not assumed. For each of the four odd-k pairs the onset,
  completion, displacement onset, period and class histograms are identical, and
  the drift histogram of one equals the other after (dx,dy) -> (-dx,dy). For the
  even-k pair the same test fails: n3_k4_RRL runs 0 .. 9,032 and n3_k4_LLR
  0 .. 8,439, so the mirror is not a symmetry there and the two are genuinely
  distinct objects. `python3 code/symmetry.py` recomputes the mapping from the
  rule definitions and repeats every check, writing results/symmetry.txt.

  A second measurement, on the rule pair itself rather than on a pair inside the
  census: the LR family was enumerated at k = 3 and k = 4 and compared with RL.
  At k = 3 the onset histograms are identical; at k = 4 they differ, 0 .. 87,588
  against 0 .. 119,673. The k = 3 equality is the mirror at work, because
  mirror(RL) = LR and k is odd. At k = 4 the mirror is unavailable and complement
  fails on a direct measurement, not only on the argument about the exterior.

  The counts are unchanged by any of this. The census still holds 127,853,860
  configurations in twenty-seven families; what the symmetry says is that the
  seventeen families examined in this section describe twelve distinct objects,
  and the ten added at cap 200,000 are listed as five pairs that the mirror does
  not yet demonstrate.
