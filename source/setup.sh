#!/bin/zsh
# One-time setup for the 2020 conversion pipeline: Python venv + the stock Voron 0.2 R1 assembly, split into parts.
#
#   ./setup.sh            then   JOBS=4 ./rebuild.sh
#
# Needs uv (https://docs.astral.sh/uv/), curl and unzip. Downloads the official V0.2 R1 master assembly STEP
# (about 30 MB zipped, 180 MB unzipped) from the VoronDesign/Voron-0 repository and checks its SHA-256.
set -euo pipefail
cd "$(dirname "$0")"
URL="https://github.com/VoronDesign/Voron-0/raw/Voron0.2r1/CAD/V0.2R1_Master_Assembly_STEP.zip"
SHA="a1cf81917dbeb55c13b23a490763297f85e4aeef5c0f2c45274a4969b5103b25"
STEP="stock/V0.2R1 Master Assembly v63.step"

[[ -x .venv/bin/python ]] || uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
PY=(.venv/bin/python -I)

mkdir -p stock work
if [[ ! -f "$STEP" ]]; then
  curl -fL -o stock/stock.zip "$URL"
  echo "$SHA  stock/stock.zip" | shasum -a 256 -c -
  unzip -o -q stock/stock.zip -d stock && rm stock/stock.zip
fi
print "splitting the stock assembly into parts (a few minutes)"
$PY extract_parts.py "$STEP" work/parts
$PY extract_colors.py "$STEP" work/parts/index.json
$PY dump_tree.py "$STEP" work/tree.json
print "done: now run  JOBS=4 ./rebuild.sh"
