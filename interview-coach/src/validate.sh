#!/usr/bin/env bash
# Usage: validate.sh <path to shortcuts-playground-plugin/claude>
# Rebuilds, then runs the Shortcuts Playground validator and the logic simulation.
set -euo pipefail
cd "$(dirname "$0")"
python3 build.py
for f in ../unsigned/*.xml; do
  for t in "26 macos" "27 macos" "27 ios"; do
    set -- "$1" $t
    printf '%s [OS %s, %s]: ' "$(basename "$f")" "$2" "$3"
    "$1/bin/validate-shortcut" --target-macos "$2" --target-platform "$3" "$f"
  done
done
python3 simulate.py
