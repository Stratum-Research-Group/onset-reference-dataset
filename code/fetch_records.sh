#!/bin/sh
# Fetch the published record files and check them against the manifest.
#
#   sh code/fetch_records.sh            # newest records-* release
#   sh code/fetch_records.sh <tag>      # a specific release tag
#
# Needs the gh CLI and network. The files land in data/, where the rest of the
# code expects them. Two checks run for every file:
#
#   sha256 as published   against data/records_index_release.tsv, the manifest
#                         written when the release was made;
#   sha256 decompressed   against data/records_index.tsv, the hash that does not
#                         depend on the zlib build.
#
# A mismatch in either is a failure, and the script exits non-zero.
set -eu

cd "$(dirname "$0")/.."
tag=${1:-}
if [ -z "$tag" ]; then
    tag=$(gh release list --limit 30 | awk '$1 ~ /^records-/ {print $1; exit}')
fi
[ -n "$tag" ] || { echo "no records-* release found; pass a tag"; exit 1; }
echo "fetching $tag"
gh release download "$tag" --dir data \
    --pattern '*.csv.gz' --pattern 'records_index_release.tsv' --pattern 'records_index.tsv'

python3 - <<'PY'
import gzip, hashlib, os, sys

man = "data/records_index_release.tsv"
if not os.path.exists(man):
    sys.exit("no data/records_index_release.tsv in the download")
bad = 0
n = 0
for line in open(man):
    if line.startswith("#") or not line.strip():
        continue
    path, rows, size, sha_pub, sha_raw = line.rstrip("\n").split("\t")
    p = os.path.join("data", os.path.basename(path))
    if not os.path.exists(p):
        print("missing:", p)
        bad += 1
        continue
    n += 1
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    if h.hexdigest() != sha_pub:
        print("published hash differs:", p)
        bad += 1
    g = hashlib.sha256()
    with gzip.open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            g.update(block)
    if g.hexdigest() != sha_raw:
        print("records differ from data/records_index.tsv:", p)
        bad += 1
print("checked %d files, %d bad" % (n, bad))
sys.exit(1 if bad else 0)
PY
