#!/usr/bin/env bash
set -euo pipefail
tree=${1:-source-tree}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$tree/sdp/sdp" -u -n -i "$tree/datafile.sdf" -o "$tmp/game"
if [[ "${2:-migration/consolidated-v0.38.5}" == migration/consolidated-v0.38.5 ]]; then
  python3 build/verify_snapshot.py "$tmp/game"
fi
# Read-only checks previously performed during menu regeneration.
for check in baseline companions special_behaviors creatures books shops progression audio scores; do
  python3 "qa/static/$check.py" "$tmp/game"
done
python3 qa/static/english.py "$tmp/game" --catalog "$tree/english-catalog.json"
python3 qa/static/ui.py "$tmp/game" "$tree/ui-catalog.json"
python3 qa/check_data.py "$tmp/game"
python3 world/audit.py "$tmp/game"
