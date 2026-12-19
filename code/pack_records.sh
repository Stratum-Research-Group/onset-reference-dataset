#!/bin/sh
# Compress one family's per-configuration records into data/ as per-chunk gzip
# files, and append one index line per file to data/records_index.tsv.
#
#   sh code/pack_records.sh <family> [first_chunk] [last_chunk]
#
# Level is fixed at 6, and -n keeps the timestamp and original name out of the
# gzip header so the compressed bytes are reproducible from the same input.
# The index line is: family, chunk, file, rows (header included), raw bytes,
# compressed bytes, sha256 of the compressed file (transfer check), sha256 of the
# uncompressed records (what a regenerated file is checked against).
set -e
cd "$(dirname "$0")/.."
fam=$1
first=${2:-0}
last=${3:-9999}
for f in out/$fam/c*_records.csv; do
  ch=$(basename "$f" | cut -d_ -f1)
  num=$(echo "$ch" | sed 's/^c//')
  [ "$num" -ge "$first" ] || continue
  [ "$num" -le "$last" ] || continue
  gz="data/${fam}.${ch}.csv.gz"
  gzip -6 -n -c "$f" > "$gz"
  rows=$(wc -l < "$f")
  raw=$(stat -c%s "$f")
  comp=$(stat -c%s "$gz")
  shg=$(sha256sum "$gz" | cut -d' ' -f1)
  shr=$(sha256sum "$f" | cut -d' ' -f1)
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$fam" "$ch" "$gz" "$rows" "$raw" "$comp" "$shg" "$shr" >> data/records_index.tsv
  echo "$gz rows=$rows raw=$raw gz=$comp"
done
