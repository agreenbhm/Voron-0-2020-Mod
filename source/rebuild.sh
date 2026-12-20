#!/bin/zsh
# One-command rebuild of the Voron 0.2 r1 -> 2020 conversion.
#
#   ./rebuild.sh [OUTDIR]          (default: the repository root, one level up)
#
# Run ./setup.sh once first: it fetches the stock V0.2 R1 STEP and extracts it into work/.
# Edit profile.json first if your extrusion differs (slot, lip, cavity, bore; see the fit-test coupon).
# Needs the uv venv in .venv (cadquery/OCP, trimesh, shapely, scipy, pymeshfix) and, for the last step,
# OrcaSlicer at /Applications/OrcaSlicer.app. JOBS (default 4) sets the worker count; each worker needs
# roughly 1 GB. Every step writes its log to work/; the script stops at the first failure.
set -euo pipefail
cd "$(dirname "$0")"
OUT=${1:-..}
JOBS=${JOBS:-4}
PY=(.venv/bin/python -I)
export MMGT_OPT=0
mkdir -p "$OUT/docs" "$OUT/STEP_parts" work

step() {
  print -P "%B== $1%b"; shift
  local log="work/rebuild_${${(M)@:#*.py}[1]:t:r}.log"
  "$@" >| "$log" 2>&1 || { print "FAILED: $* (see $log)"; exit 1; }
}

step "build every part (profile.json -> frame, printed parts, hardware)" $PY build.py --force --jobs $JOBS
step "frame-only STEP (27 extrusions)"         $PY frame2020.py "$OUT/STEP_parts/Frame_2020_extrusions.step"
step "nut / T-nut seating"                     $PY nutfix.py
step "static interference vs stock (QA)"      $PY qa.py
step "motion sweep (coarse)"                   $PY sim.py new
step "motion sweep (dense)"                    $PY sim_dense.py new
step "fastener engagement vs stock"           $PY fastener_check.py
step "assembly STEP + STL/STEP export"        $PY assemble.py "$OUT"
step "fit-test coupon"                         $PY coupon.py "$OUT"
step "panel DXFs"                              $PY panels_dxf.py "$OUT"
step "BOM, cut list, README"                   $PY bom.py "$OUT"
step "wire / belt lengths"                     $PY wires.py "$OUT/docs/wiring_and_belts.md"
step "frame stiffness 1515 vs 2020"           $PY stiffness.py "$OUT/docs/stiffness.md"
step "browser viewer (GLB)"                    $PY viewer_export.py "$OUT"
# compress the viewer model (meshopt + quantization, about 48 -> 11 MB) when Node.js is available; the viewer reads either
if command -v npx >/dev/null; then
  step "compress the viewer model (gltf-transform)" npx --yes @gltf-transform/cli@4.5.1 meshopt "$OUT/docs/viewer/model.glb" "$OUT/docs/viewer/model.glb"
else
  print "skipping viewer model compression: install Node.js for npx"
fi
step "slice every STL (OrcaSlicer)"           $PY slice_all.py "$OUT/STLs" "$OUT/docs/slicing_report.json" 3
# release assets (too large or too many files for git downloads): the master STEP and all STLs
(cd "$OUT" && rm -f V0.2R1_2020_Master_Assembly.step.zip && zip -q -9 V0.2R1_2020_Master_Assembly.step.zip V0.2R1_2020_Master_Assembly.step)
(cd "$OUT" && rm -f V0.2R1_2020_STLs.zip && zip -q -9 -r V0.2R1_2020_STLs.zip STLs)
# keep a copy of the source beside the output, unless this already is that copy
if [[ "$(cd "$OUT" && pwd -P)/source" != "$(pwd -P)" ]]; then
  mkdir -p "$OUT/source" && cp -f ./*.py ./*.sh profile.json print_orient.json requirements.txt "$OUT/source/" && cp -Rf slicer "$OUT/source/"
  rm -f "$OUT"/source/work_*.py
fi
print "done -> $OUT"
