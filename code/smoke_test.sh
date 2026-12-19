#!/bin/sh
# Smoke test: the reference configuration, and one deliberate corruption.
#
# Run from the repository root after `make all verify`.
#
# 1. Enumerator A, enumerator B and the verifier must all report the reference
#    configuration as onset 1866, completion 4050, drift (2,-2), displacement
#    onset 1968.
# 2. Where the record files are present, a shipped certificate file must verify,
#    and the same file with one onset changed by one step must be rejected with a
#    non-zero exit status. A fresh clone has no data/, so that half is skipped
#    with a printed line when the records are absent; the skip disappears once
#    the records are there.
set -eu

ref_a=$(./build/onset_a one 2 6 53917996390 12000 104 4096 0 RL)
echo "$ref_a" | head -1
echo "$ref_a" | grep -q 's=1866' || { echo "onset_a: wrong onset"; exit 1; }
echo "$ref_a" | grep -q 'steps=4050' || { echo "onset_a: wrong completion"; exit 1; }
echo "$ref_a" | grep -q 'disp=2,-2' || { echo "onset_a: wrong drift"; exit 1; }

ref_v=$(./build/verify_c 2 6 RL 104 12000 4096 --one 53917996390)
echo "$ref_v"
echo "$ref_v" | grep -q 's=1866' || { echo "verify_c: wrong onset"; exit 1; }
echo "$ref_v" | grep -q 'sdisp=1968' || { echo "verify_c: wrong displacement onset"; exit 1; }

# The second implementation, written to a different design, must agree.
ref_b=$(./build/onset_b one 2 6 53917996390 12000 104 | tail -1)
echo "$ref_b"
[ "$(echo "$ref_b" | awk '{print $3}')" = "1866" ] || { echo "onset_b: wrong onset"; exit 1; }
[ "$(echo "$ref_b" | awk '{print $4}')" = "4050" ] || { echo "onset_b: wrong completion"; exit 1; }

if [ -f data/n2_k1.c000.csv.gz ]; then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    gzip -dc data/n2_k1.c000.csv.gz > "$tmp/good.csv"
    good=$(./build/verify_c 2 1 RL 104 5000000 4096 "$tmp/good.csv")
    echo "$good"
    echo "$good" | grep -q 'failed 0' || { echo "verify_c: shipped certificates rejected"; exit 1; }

    # Corrupt the onset of the first data row and expect a rejection.
    awk -F, 'NR==1{print; next} {if (!done) {$3=$3+1; done=1} print}' OFS=, \
        "$tmp/good.csv" > "$tmp/bad.csv"
    if ./build/verify_c 2 1 RL 104 5000000 4096 "$tmp/bad.csv"; then
        echo "verify_c: accepted a corrupted certificate"; exit 1
    else
        echo "verify_c: corrupted certificate rejected, as it must be"
    fi
else
    echo "record files absent: skipping the certificate check and the corruption test"
fi
