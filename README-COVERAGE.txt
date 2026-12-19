ONSET REFERENCE DATASET: COVERAGE, SCHEMA AND WHAT IS STILL OUTSTANDING
19 December 2026. This file states coverage exactly. Where something is not
finished it says so and gives the measured number, not an estimate dressed up.
It is regenerated whenever a family or a sweep finishes; the numbers here and
the numbers in README.md and data/records_index.tsv are the same numbers.

1. WHAT IS EXHAUSTIVE

  Seventeen families, every colouring of the k by k box enumerated, no draws.
  125,232,420 configurations in total.

    family         rule    configurations   records in data/   files   gz bytes
    n2_k1          RL                 2     yes                  1            138
    n2_k2          RL                16     yes                  1            432
    n2_k3          RL               512     yes                  1          9,016
    n2_k4          RL            65,536     yes                  1      1,075,767
    n2_k5          RL        33,554,432     yes                 26    559,744,643
    n3_k3_RRL      RRL           19,683     yes                  1        128,868
    n3_k3_LLR      LLR           19,683     yes                  1        129,119
    n3_k4_RRL      RRL       43,046,721     no                   0              0
    n3_k4_LLR      LLR       43,046,721     no                   0              0
    n4_k3_RRRL     RRRL         262,144     yes                  1      1,690,604
    n4_k3_LLLR     LLLR         262,144     yes                  1      1,621,592
    n4_k3_RLRL     RLRL         262,144     yes                  1      1,032,220
    n4_k3_LRLR     LRLR         262,144     yes                  1      1,032,471
    n4_k3_RRLR     RRLR         262,144     yes                  1      2,495,854
    n4_k3_LLRL     LLRL         262,144     yes                  1      2,431,296
    n5_k3_RRRRL    RRRRL      1,953,125     yes                  8     11,674,170
    n5_k3_LLLLR    LLLLR      1,953,125     yes                  8     11,240,048
    ---------------------------------------------------------------------------
    17 families              125,232,420   15 of 17            54    594,306,238

  Records: 2,383,923,866 bytes uncompressed, 594,306,238 compressed, largest
  single compressed file 22,298,945 bytes. Every file's row count, raw bytes,
  compressed bytes and SHA-256 are in data/records_index.tsv.

2. WHAT IS NOT DONE YET

  Three colours k = 4, rules RRL and LLR, 43,046,721 configurations each.
  Their onset histograms exist from an earlier run. They have no
  per-configuration certificates yet, so they are absent from data/ and absent
  from every count above that names data/. Enumeration is in progress at a
  measured 155,000 configurations/s, which puts each family at about 278 s of
  machine time, 40.1 s for the first 6,000,000 configurations of RRL.

3. WHAT HAS ACTUALLY BEEN VERIFIED

  The verifier is code/verify_c.c, a separate implementation written from the
  definition, with its own generation-stamp grid and trace ring. It recomputes
  the onset, completion, drift, box, period and displacement onset, and it
  enforces na in both directions.

    certificates swept, the fourteen families other than two colours k = 5
      5,584,546 verified, 0 failed, 0 skipped, complete.
    two colours k = 5
      15,600,000 of 33,554,432 verified, chunks 0 to 11, 0 failed, 0 skipped.
      Chunks 12 to 25 are on disk and unswept.
    three colours k = 4
      no certificates exist, so none has been verified.

  Total verified: 21,184,546 of 125,232,420 configurations, 16.9 per cent,
  0 failures. This is a partial sweep and is called a partial sweep. The
  README does not claim more than this file states.

4. THE SAMPLE, AND WHY IT IS NOT THE CENSUS

  results/certificates_sample.csv holds 114 certificate rows, eight per family
  drawn by position from the shipped records, with the rule written out in
  results/certificates_sample_rule.txt. It exists so a reader can check that the
  compressed files decode to certificates the verifier accepts. It establishes
  nothing about the rows it does not contain. Every count in this file comes
  from the records themselves, which hold every configuration in the family.
