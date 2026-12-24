#!/usr/bin/env bash
set -euo pipefail
tree=${1:-source-tree}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$tree/sdp/sdp" -u -n -i "$tree/datafile.sdf" -o "$tmp/game"
if [[ "${2:-migration/consolidated-v0.38.5}" == migration/consolidated-v0.38.5 ]]; then
  python3 build/verify_snapshot.py "$tmp/game"
fi
python3 qa/check_data.py "$tmp/game"
python3 world/audit.py "$tmp/game"
