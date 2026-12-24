<p align="center">
  <img src="assets/onset_reference_dataset_logo.jpg" alt="Onset Reference Dataset — Stratum Research Group" width="700" />
</p>

# Onset Reference Dataset

**Exhaustive Langton-Ant Highway Onset Census, Certificates & Verification Harness**  
*Developed and maintained by **Stratum Research Group**.*

[![C](https://img.shields.io/badge/C-C11%20%7C%20Dual%20Implementations-00599C.svg)](code/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](code/)
[![Dataset](https://img.shields.io/badge/Records-127%2C853%2C860%20certified-2ea44f.svg)](https://github.com/Stratum-Research-Group/onset-reference-dataset/releases)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENCE)
[![Organization](https://img.shields.io/badge/Owner-Stratum%20Research%20Group-black.svg)](https://github.com/Stratum-Research-Group/onset-reference-dataset)

---

## Overview

Two halves, and the front of this file says which is which.

**The dataset** is exhaustive, and exhaustive only over a stated finite family: every colouring of
the k by k box, for two colours up to k = 5, three colours up to k = 4, four colours up to k = 3,
five colours up to k = 3. Every configuration in each of those families is enumerated. Nothing
sampled is in it, and nothing sampled shares a table with it.

**The experiments** are sampled, live in their own files, and are a signpost rather than a result:
the board-size sweep from 1 by 1 to 10,000 by 1,000,000, and the 6 by 6 box for two colours. They
say how far the ground has been walked and where the edge is. A maximum from a sample is never
reported as a maximum, because a draw from a space of 2^area bounds nothing but itself.

The conventions are in `CONVENTIONS.md`: the k by k box centred on the ant, the ant at the origin
facing north, one turn per colour, onset as the last mismatch of the turn trace with lag P, and the
certificate as 20 verified periods plus a 20-cell escape margin. For two colours the rule is the
classic `RL` and P = 104; the multi-colour rules and their periods are printed with every result.
**Multi-colour here means a turn table on a 2D box.** It is not the same object as the 3D
24-rotations-per-colour lattice used elsewhere in this programme, and the two must not be mixed.

## The dataset: coverage, family by family

| family | rule | configurations | certified | onset range | max onset | histogram (SHA-256, first 16) |
|---|---|---:|---:|---|---:|---|
| two colours, k = 1 | RL | 2 | 2 | 9,977 .. 9,978 | 9,978 | `hist_onset_n2_k1.csv` `9ad0aef5032e637b` |
| two colours, k = 2 | RL | 16 | 16 | 275 .. 11,386 | 11,386 | `hist_onset_n2_k2.csv` `bb6235776d337ea5` |
| two colours, k = 3 | RL | 512 | 512 | 200 .. 43,264 | 43,264 | `hist_onset_n2_k3.csv` `b9ff2f6382d1480b` |
| two colours, k = 4 | RL | 65,536 | 65,536 | 155 .. 119,673 | 119,673 | `hist_onset_n2_k4.csv` `f8085fcf05637a7d` |
| two colours, k = 5 | RL | 33,554,432 | 33,554,432 | 32 .. 233,232 | 233,232 | `hist_onset_n2_k5.csv` `19316143505a9596` |
| three colours, k = 3 | RRL | 19,683 | 19,683 | 0 .. 3,383 | 3,383 | `hist_onset_n3_k3_RRL.csv` `587f796ec6153454` |
| three colours, k = 3 | LLR | 19,683 | 19,683 | 0 .. 3,383 | 3,383 | `hist_onset_n3_k3_LLR.csv` `6746331384bd1e3f` |
| three colours, k = 4 | RRL | 43,046,721 | 43,046,721 | 0 .. 9,032 | 9,032 | `hist_onset_n3_k4_RRL.csv` `1b26b079ff3261f7` |
| three colours, k = 4 | LLR | 43,046,721 | 43,046,721 | 0 .. 8,439 | 8,439 | `hist_onset_n3_k4_LLR.csv` `e13d0e0fb8f183ce` |
| four colours, k = 3 | RRRL | 262,144 | 260,177 (1,967 capped) | 0 .. 5,472 | 5,472 | `hist_onset_n4_k3_RRRL.csv` `012726c5e1e3b9dc` |
| four colours, k = 3 | LLLR | 262,144 | 260,177 (1,967 capped) | 0 .. 5,472 | 5,472 | `hist_onset_n4_k3_LLLR.csv` `efd3241f64e17358` |
| four colours, k = 3 | RLRL | 262,144 | 158,720 (103,424 capped) | 200 .. 2,804 | 2,804 | `hist_onset_n4_k3_RLRL.csv` `05aaef012f3e6202` |
| four colours, k = 3 | LRLR | 262,144 | 158,720 (103,424 capped) | 200 .. 2,804 | 2,804 | `hist_onset_n4_k3_LRLR.csv` `4969cd69f58849f0` |
| four colours, k = 3 | RRLR | 262,144 | 104,004 (158,140 capped) | 205 .. 191,932 | 191,932 | `hist_onset_n4_k3_RRLR.csv` `3a404859c02915ec` |
| four colours, k = 3 | LLRL | 262,144 | 104,004 (158,140 capped) | 205 .. 191,932 | 191,932 | `hist_onset_n4_k3_LLRL.csv` `9ce28b683de27d1b` |
| four colours, k = 3 | LLLL | 262,144 | 0 (262,144 non-travelling) | none within the step cap | - | `hist_onset_n4_k3_LLLL.csv` `614d8049aa9426e0` |
| four colours, k = 3 | RRRR | 262,144 | 0 (262,144 non-travelling) | none within the step cap | - | `hist_onset_n4_k3_RRRR.csv` `b0a788f57b03a962` |
| four colours, k = 3 | LLRR | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_LLRR.csv` `9e6575ba809e7912` |
| four colours, k = 3 | RRLL | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_RRLL.csv` `b942bf04d0e407ec` |
| four colours, k = 3 | LRLL | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_LRLL.csv` `1d5d972624391dfa` |
| four colours, k = 3 | RLRR | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_RLRR.csv` `c4197923ed43c6ed` |
| four colours, k = 3 | LRRL | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_LRRL.csv` `5b3cfac163638cc5` |
| four colours, k = 3 | RLLR | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_RLLR.csv` `9676259950ae9254` |
| four colours, k = 3 | LRRR | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_LRRR.csv` `9948493200939deb` |
| four colours, k = 3 | RLLL | 262,144 | 0 (262,144 capped) | none within the step cap | - | `hist_onset_n4_k3_RLLL.csv` `127d27e1479430a1` |
| five colours, k = 3 | RRRRL | 1,953,125 | 1,953,125 | 0 .. 14,151 | 14,151 | `hist_onset_n5_k3_RRRRL.csv` `d647e3cafb3ac999` |
| five colours, k = 3 | LLLLR | 1,953,125 | 1,953,125 | 0 .. 14,151 | 14,151 | `hist_onset_n5_k3_LLLLR.csv` `40ea75046d17893f` |

Every hash above is of `results/<file>`, computed with `sha256sum`. These are the current
histograms, rebuilt from the records in `data/`. `results/earlier_run/onset_hist_*.csv` is the earlier run, kept for the two
three-colour k = 4 families so the rebuilt values above can be compared against it.

Full SHA-256 values of the current histograms are in `results/results_checksums.json`, regenerated
from the files above by `code/published_checksums.py`. `results/checksums_five_colour.txt` and
`results/checksums_three_colour_k4.txt` are 14 December snapshots and name the files as they were
then, `results/onset_hist_*.csv`. The per-family split into certified, capped and non-travelling is
the certified column above and, family by family, `README-COVERAGE.txt`; `results/summary_all.txt`
is the 20 December snapshot and carries the pre-raise figures for the six four-colour families it
lists. The manifest of the published chunks is `data/records_index.tsv`.

Where those numbers come from, row by row. Every row is backed by the records in `data/`: the onset
range and maximum are read from the histograms in `results/`, and every histogram was rebuilt from
the same records by `code/hist_from_records.py`, whose row counts and SHA-256 are in
`data/records_index.tsv`. There are no exceptions left. The two three-colour k = 4 rows used to be the exception: their
records were absent and their histograms came from an earlier run. Both are now committed, eight
chunks each, and rebuilt from those chunks. The four-colour rows carry the cap they
were measured at, 200,000 steps. RRRL and LLLR read 3,899 in an earlier version of this file, which
was the 20,000-step run; the 200,000-step rebuild finds onsets to 5,472 and certifies 260,177 of
262,144.

The three- and four-colour screens at k = 1 and 2, all eight and all sixteen rules at cap 20,000,
are not census families and carry no records. They are in `results/summary_all.txt` and are
reported there as screens.

Where a rule never produces a highway the histogram is empty and the result is a cap: those rows
say "no highway within the step cap", which is a bound and not a proof.

### The two-colour ladder reproduces an independent enumeration exactly

`evanmack45/langtons-ant-highway` enumerates the same boxes for two colours. All five of its
committed histograms are reproduced here **row for row**: for k = 1, 2, 3, 4 and 5 the numeric rows
are identical, down to the last onset and its count. The files are not byte-identical and this file
does not claim they are: every histogram here carries a six-line provenance header and names its
first column `onset`, where the external files have no header and name it `s`. Strip both and the
bytes agree. `results/external_two_colour_check.txt` records the two SHA-256 values for each k side
by side, so the difference can be checked in one command rather than taken on trust. The k = 5
maximum of 233,232 sits at configuration 31,064,692, certifies at step 235,418, and the total over
the whole box is 216,439,582,470 executed steps, all three identical to that repository's figures.
Two implementations written to different designs produced them
(`code/onset_a.c` dense grid with a ring of per-step boxes, `code/onset_b.c` sparse hash grid with
the onset and the box recomputed from the stored trace), and they agree on every field for every
configuration up to k = 4.

Note what the two "total" numbers mean, because they differ and both are in the record:
216,439,582,470 counts every step executed, including the certification tail beyond the onset
(mean 2,199.955 steps per configuration, minimum 2,184 = 21 x 104); 142,621,343,688 is the sum of
the onsets alone.

## The records: one certificate per configuration, published as release assets

Every configuration's certificate is published as a release asset, one gzip file per chunk, named
`<family>.<chunk>.csv.gz`, for example `n2_k5.c017.csv.gz` is two colours k = 5,
chunk 17. The compression is fixed: gzip level 6 with the timestamp and the
original name left out of the header, so the same input gives the same bytes.

The row schema is the certificate, one line per configuration, with a header line
at the top of every file:

```
cfg,status,s,steps,dispx,dispy,fx,fy,bx0,by0,bx1,by1,pdisp,sdisp,class
```

`cfg` is the configuration index in the family's fixed order, `s` the onset in
steps, `steps` the completion, `dispx,dispy` the drift over the certified window,
`fx,fy` the ant's final position, `bx0..by1` the bounding box of the highway,
`pdisp` and `sdisp` the period and the displacement onset, and `class` the
classification. `na` appears where a quantity is not computable, and it means
not computable, never zero.

The files themselves are attached to a release on this repository's
[releases page](https://github.com/Stratum-Research-Group/onset-reference-dataset/releases),
not held in git, which keeps a clone small. `data/` carries the index and nothing
else. `sh code/fetch_records.sh` downloads the newest release into `data/` and
checks every file twice, the sha256 as published and the sha256 of the
uncompressed records. `data/records_index.tsv` is the manifest of those files,
one line per file:
family, chunk, file, rows (header included), raw bytes, compressed bytes, the
SHA-256 of the compressed file, and the SHA-256 of the uncompressed records. The
compressed hash is the transfer check for the file as shipped. The uncompressed
hash is what a regenerated file is checked against, because gzip's output depends
on the zlib build while the records themselves do not.

Measured sizes of the published set, all twenty-seven families, 80 files:

| | bytes |
|---|---:|
| records, uncompressed | 7,174,092,959 |
| records, compressed | 1,082,082,900 |
| largest single compressed file | 37,569,200 |
| files | 80 |
| data rows | 127,853,860 |

All twenty-seven families are enumerated and all eighty files are published. The
files are release assets, not files in git, so a fresh clone gets the code, the
verifier, the histograms and the index, and runs `sh code/fetch_records.sh` when
it needs the records. The table above and the index say what is published, and
nothing in this repository claims records it does not hold.

## Verification: how much of it has actually run

The verifier is `code/verify_c.c`, a separate implementation written from the
definition: a generation-stamp grid, its own trace ring, and the onset, the drift,
the box and the period recomputed rather than read. It rejects a certificate whose
onset, completion, drift, box, period or displacement onset disagrees, and it
rejects `na` where a number belongs and a number where `na` belongs.

What has been swept, stated exactly rather than implied:

- All twenty-seven families: 127,853,860 certificates, verified 127,853,860,
  failed 0, skipped 0.
- Measured verifier wall time, summed over the runs as each chunk finished: about
  3,121 s for the seventeen original families on one core (130 s the fourteen smaller
  ones, 2,496 s two colours k = 5, 495 s the two three-colour k = 4 families at
  43,046,721 configurations each), 7,499 s for the ten four-colour k = 3 families at
  cap 200,000, and 793 s for the two raised from cap 5,000 to 200,000, about 11,413 s
  in all.

There is no sampled or partial verification anywhere in this census. A sample is
never reported as a sweep, and a sweep is never reported as complete before it is.

## The experiments: sampled, separate, and a signpost

`results/sweep_table.txt`, `results/sweep_validation.txt`, `out/sweep_quantiles.png`,
`results/k6_sampled.txt`, `out/sweep/`, `out/k6/`.

- **Board-size sweep**, 19 rungs ascending from 1 by 1 to 10,000 by 1,000,000, density 50 per cent,
  budget 200,000 steps. Median onset rises from 2,175 at 5 by 5 to 141,489 at 1024 by 1024 while the
  censored fraction rises to 0.810, and from 2048 by 2048 upward nothing certifies inside the
  budget. Onset does grow with the board; past about 1024 square the budget is what binds.
- **k = 6 two colours**, sampled by design (2^36 = 68,755,006,208). 1,000,000 draws at density 50
  per cent: median 2,256 with a 95 per cent interval of [2,249, 2,263], q99 30,812, nothing censored.
  Also 400,000 draws at 25 and 75 per cent.
- **Sampler validation**: on the 5 by 5 box, 200,000 draws give median 2,049 against the exhaustive
  2,059, and q99 30,354 against 30,094. The sampler is trusted above k = 5 because it reproduces the
  enumeration below it.
- **Not attempted**: the 3D multi-colour lattice used elsewhere in this programme; k = 7 and beyond
  for two colours, where the colouring count is 2^49 and the censoring result above says a larger
  budget is the binding constraint rather than a larger box.

What a reader would need to push further, in one line each: to extend two colours past k = 5,
68.7 billion draws at 2^36 is already out of enumeration reach and k = 7 is 2^49, so the honest
next step is a targeted search for long onsets rather than more boxes; to extend three colours to
k = 5 is 3^25 = 847 billion configurations, out of reach on any machine here; to test the mirror
pattern, re-run any rung above with the mirror rule and compare SHA-256.

## Layout

```
code/onset_a.c      enumerator A: dense grid, ring of per-step boxes, running onset
code/onset_b.c      enumerator B: sparse hash grid, full turn bitset, onset and box recomputed
code/onset_s.c      board sampler for the experiments half (finite draw, or hash-decided cells)
code/ladder.py      the exhaustive ladder: fixed order, chunked, resumable, writes the manifest
code/verify_c.c     the C verifier: a separate implementation of the definitions, sweeps records
data/               per-configuration certificates, one gzip file per chunk, with the index
code/pack_records.sh        compresses one family's records into data/, writes the index lines
code/sample_certificates.py the stated certificate sample, drawn from data/
code/smoke_test.sh          reference configuration and one deliberate corruption
code/sample6.py     the k = 6 sampler: chunked, resumable, writes its own manifest
code/sweep.py       the board-size sweep: one rung at a time, ascending
code/toolkit.py     merges chunks; PCA, exact Sobol 1st and 2nd order, mutual information,
                    exact Morris elementary effects, k-means
code/compare_ab.py  field-by-field comparison of the two implementations
CONVENTIONS.md      the definitions, and where they differ from the external work
results/            histograms as CSV, checksum lists, the summary table, the tables, the reports
out/                per-chunk raw output; out/manifest.json says what is done
```

## Reproduce

```
make                        # both implementations, plus the sampler
make verify                 # the C verifier
make smoke                  # reference configuration, and one corrupted certificate rejected
python3 code/ladder.py status
python3 code/ladder.py run 1     # one pending chunk, in the fixed order
python3 code/sweep.py 4          # four pending rungs, ascending
python3 code/sample6.py run 3    # three pending k = 6 chunks
python3 code/toolkit.py          # merges chunks, rewrites the tables
python3 code/sample_certificates.py   # the stated sample; run code/fetch_records.sh first
sh code/pack_records.sh n2_k5         # recompress one family's records into data/
```

One configuration, without trusting the enumerator:

```
./build/onset_a one 2 5 31064692 5000000 104 4096    # the k = 5 maximum-onset configuration
./build/onset_b one 2 5 31064692 5000000 104         # independent recomputation
```
