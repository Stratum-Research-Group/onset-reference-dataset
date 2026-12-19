ONSET REFERENCE DATASET: COVERAGE, SCHEMA AND WHAT IS STILL OUTSTANDING
19 December 2026. This file states coverage exactly. Where something is not
finished it says so and gives the measured number, not an estimate dressed up.
It is regenerated whenever a family or a sweep finishes; the numbers here, the
numbers in README.md and the numbers in data/records_index.tsv are the same.

1. WHAT IS EXHAUSTIVE

  Seventeen families, every colouring of the k by k box enumerated, no draws.
  125232420 configurations in total, and every one of them has a certificate.

    family       rule  configurations  data rows  files     gz bytes  onset histogram sha256

    n2_k1        RL               2        2      1          138  9ad0aef5032e637b
    n2_k2        RL              16       16      1          432  bb6235776d337ea5
    n2_k3        RL             512      512      1         9016  b9ff2f6382d1480b
    n2_k4        RL           65536    65536      1      1075767  f8085fcf05637a7d
    n2_k5        RL        33554432 33554432     26    559744643  19316143505a9596
    n3_k3_RRL    RRL          19683    19683      1       128868  587f796ec6153454
    n3_k3_LLR    LLR          19683    19683      1       129119  6746331384bd1e3f
    n3_k4_RRL    RRL       43046721 43046721      8    244513932  1b26b079ff3261f7
    n3_k4_LLR    LLR       43046721 43046721      8    228550145  e13d0e0fb8f183ce
    n4_k3_RRRL   RRRL        262144   262144      1      1690604  53b503e649259087
    n4_k3_LLLR   LLLR        262144   262144      1      1621592  b23ee74bfa3366d8
    n4_k3_RLRL   RLRL        262144   262144      1      1032220  05aaef012f3e6202
    n4_k3_LRLR   LRLR        262144   262144      1      1032471  4969cd69f58849f0
    n4_k3_RRLR   RRLR        262144   262144      1      2495854  50fddc35955af89d
    n4_k3_LLRL   LLRL        262144   262144      1      2431296  76e88639f49361e1
    n5_k3_RRRRL  RRRRL      1953125  1953125      8     11674170  d647e3cafb3ac999
    n5_k3_LLLLR  LLLLR      1953125  1953125      8     11240048  40ea75046d17893f

  Records: 70 files, 125,232,420 data rows, 7,052,850,270 bytes uncompressed,
  1,067,370,315 bytes compressed, largest single compressed file 37,569,200 bytes
  (data/n3_k4_RRL.c005.csv.gz). Every file's row count, raw bytes, compressed bytes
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
  `sh code/fetch_records.sh`, which downloads the newest records-* release into
  data/ and checks both hashes for every file; it was run against the local set
  and reported 70 files, 0 bad. Until that workflow has been run there is no asset to download and
  the index is the manifest of what the run will produce.

2. WHAT IS NOT DONE YET

  Nothing in the census. All seventeen families are enumerated and all of them
  have their records in data/ and their six histograms rebuilt from those
  records. The only work left is verification, which section 3 states.

3. WHAT HAS ACTUALLY BEEN VERIFIED

  The verifier is code/verify_c.c, a separate implementation written from the
  definition, with its own generation-stamp grid and trace ring. It recomputes
  the onset, completion, drift, box, period and displacement onset, and it
  enforces na in both directions.

  Every certificate in the census has been swept: 125,232,420 verified, 0
  failed, 0 skipped. Measured verifier wall time, summed over the runs as each
  chunk finished: about 3,121 s on one core, of which 130 s is the fourteen
  smaller families, 2,496 s is two colours k = 5 and 495 s is the two three
  colour k = 4 families.

  There is no sampled or partial verification anywhere in this census. The
  sweep is complete and this paragraph replaces the earlier one that reported
  31.3 per cent.

4. THE SAMPLE, AND WHY IT IS NOT THE CENSUS

  results/certificates_sample.csv holds 114 certificate rows, eight per family
  drawn by position from the records, with the rule written out in
  results/certificates_sample_rule.txt. It exists so a reader can check, without
  downloading a gigabyte, that the published files decode to certificates the
  verifier accepts; it is drawn from the same files the release publishes. It establishes
  nothing about the rows it does not contain. Every count in this file comes
  from the records themselves, which hold every configuration in the family.
