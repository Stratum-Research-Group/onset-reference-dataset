#!/bin/sh
# Run the unbounded implementation over the configurations that hit A's grid
# boundary, in batches, resumably.
#
#   sh code/splice_batches.sh <family> <rule> <period> <budget_seconds>
#
# Reads out/cap5m/<family>/c000_records.csv, takes every row with status 2, drops
# the ones already in the verdict file, and runs B on batches of 150 until the
# budget is spent. Verdicts accumulate in out/cap5m/<family>/b_verdicts.txt, so a
# killed call costs one batch. Then code/splice_cap.py turns them into capped rows.
set -eu
cd "$(dirname "$0")/.."
fam=$1
rule=$2
period=$3
budget=${4:-95}

rec="out/cap5m/$fam/c000_records.csv"
verdicts="out/cap5m/$fam/b_verdicts.txt"
mkdir -p "out/cap5m/$fam"
touch "$verdicts"

awk -F, 'NR>1 && $2==2 {print $1}' "$rec" | sort > /tmp/all_boundary_$fam.txt
awk '{print $1}' "$verdicts" | sort > /tmp/done_boundary_$fam.txt
comm -23 /tmp/all_boundary_$fam.txt /tmp/done_boundary_$fam.txt > /tmp/todo_boundary_$fam.txt
echo "$fam: $(wc -l < /tmp/all_boundary_$fam.txt) boundary rows, $(wc -l < /tmp/done_boundary_$fam.txt) verdicts, $(wc -l < /tmp/todo_boundary_$fam.txt) to do"

start=$(date +%s)
while :; do
    head -150 /tmp/todo_boundary_$fam.txt > /tmp/batch_$fam.txt
    [ -s /tmp/batch_$fam.txt ] || { echo "nothing left"; break; }
    ./build/onset_b list 4 3 5000000 "$period" /tmp/batch_$fam.txt 0 "$rule" >> "$verdicts" 2>/dev/null || true
    sed -i '1,150d' /tmp/todo_boundary_$fam.txt
    now=$(date +%s)
    echo "  batch done at $((now - start))s, $(wc -l < "$verdicts") verdicts total"
    [ $((now - start)) -lt "$budget" ] || break
done
