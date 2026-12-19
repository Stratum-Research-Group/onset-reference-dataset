#!/bin/sh
# Every 2-colour configuration in the k x k box, k = 1..4 (66,066 configurations, about 4 s),
# then k = 5 in 23 chunks of 1,500,000 (33,554,432 configurations, about 37 min on one core).
set -e
mkdir -p out out/k5
for k in 1 2 3 4; do
  ./build/onset_a enum 2 $k 0 999999999 5000000 104 4096 out/val_k$k 0 2 RL
done
for i in $(seq 0 22); do
  lo=$((i * 1500000)); hi=$(((i + 1) * 1500000))
  ./build/onset_a enum 2 5 $lo $hi 5000000 104 4096 out/k5/c$(printf %02d $i) 0 1 RL
done
