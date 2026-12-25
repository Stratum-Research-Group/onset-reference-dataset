#!/bin/sh
# Fetch the published record files and check them against the manifest.
#
#   sh code/fetch_records.sh            # newest records-* release
#   sh code/fetch_records.sh <tag>      # a specific release tag
#
# Needs the gh CLI and network. The files land in data/, where the rest of the
# code expects them. A chunk already in data/ whose bytes match the compressed
# hash the committed index records for it is kept and its download is thrown
# away, so a fetch cannot replace good data with an older asset. Two checks then
# run for every file that was not kept:
#
#   sha256 as published   against data/records_index_release.tsv, the manifest
#                         written when the release was made;
#   sha256 decompressed   against data/records_index.tsv, the hash that does not
#                         depend on the zlib build.
#
# A kept file is checked against the index instead: it must match the index's
# compressed hash, and its records must match the index's uncompressed hash. A
# mismatch in any of these is a failure, and the script exits non-zero.
set -eu

cd "$(dirname "$0")/.."
tag=${1:-}
if [ -z "$tag" ]; then
    tag=$(gh release list --limit 30 | awk '$1 ~ /^records-/ {print $1; exit}')
fi
[ -n "$tag" ] || { echo "no records-* release found; pass a tag"; exit 1; }
echo "fetching $tag"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
gh release download "$tag" --dir "$tmp" \
    --pattern '*.csv.gz' --pattern 'records_index_release.tsv'

# Throw away the download for every chunk the repository or an earlier fetch
# already has in the right state.
skipped=0
for f in "$tmp"/*.csv.gz; do
    [ -e "$f" ] || continue
    b=$(basename "$f")
    want=
    if [ -f data/records_index.tsv ]; then
        want=$(awk -F'\t' -v p="data/$b" '!/^#/ && NF >= 7 && $3 == p {print $7; exit}' \
            data/records_index.tsv)
    fi
    if [ -n "$want" ] && [ -f "data/$b" ] &&
       [ "$(sha256sum "data/$b" | cut -d' ' -f1)" = "$want" ]; then
        echo "skipping $b: the copy in data/ already matches the index"
        rm -f "$f"
        skipped=$((skipped + 1))
    fi
done
[ "$skipped" -eq 0 ] || echo "kept $skipped files already in data/"

for f in "$tmp"/*.csv.gz; do
    [ -e "$f" ] || continue
    mv "$f" data/
done
mv "$tmp/records_index_release.tsv" data/

python3 - <<'PY'
import gzip, hashlib, os, sys

man = "data/records_index_release.tsv"
if not os.path.exists(man):
    sys.exit("no data/records_index_release.tsv in the download")

# The hashes the committed index records. A file in data/ that matches its
# compressed hash is the one we want to hold, whatever the release asset says.
want = {}
if os.path.exists("data/records_index.tsv"):
    for line in open("data/records_index.tsv"):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("\t")
        if len(f) >= 8:
            want[f[2]] = (f[6], f[7])

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def sha_raw(path):
    h = hashlib.sha256()
    with gzip.open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

bad = 0
n = 0
kept = 0
for line in open(man):
    if line.startswith("#") or not line.strip():
        continue
    path, rows, size, sha_pub, sha_raw_pub = line.rstrip("\n").split("\t")
    p = os.path.join("data", os.path.basename(path))
    if not os.path.exists(p):
        print("missing:", p)
        bad += 1
        continue
    local = sha(p)
    if want.get(p, (None, None))[0] == local:
        kept += 1
        if sha_raw(p) != want[p][1]:
            print("records differ from data/records_index.tsv:", p)
            bad += 1
        continue
    n += 1
    if local != sha_pub:
        print("published hash differs:", p)
        bad += 1
    if sha_raw(p) != sha_raw_pub:
        print("records differ from data/records_index.tsv:", p)
        bad += 1
print("checked %d files, %d bad, %d kept because they already matched the index"
      % (n, bad, kept))
sys.exit(1 if bad else 0)
PY
