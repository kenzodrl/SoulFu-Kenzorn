#!/usr/bin/env bash
set -euo pipefail
tree=${1:-source-tree}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$tree/sdp/sdp" -u -n -i "$tree/datafile.sdf" -o "$tmp/game"
python3 build/verify_snapshot.py "$tmp/game"
python3 qa/check_data.py "$tmp/game"
python3 world/audit.py "$tmp/game"
