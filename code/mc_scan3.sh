#!/bin/sh
# three colours: every turn rule, exhaustive k = 1..3, cap 20000, unbounded-safe grid
set -e
for r in RRR RRL RLR RLL LRR LRL LLR LLL; do
  case $r in
    RRR|LLL) P=1 ;;
    RRL|LLR) P=18 ;;
    *) P=104 ;;
  esac
  for k in 1 2 3; do
    ./build/onset_a enum 3 $k 0 999999999 20000 $P 16384 out/mc/n3_k${k}_${r} 0 1 $r > /dev/null
  done
done
