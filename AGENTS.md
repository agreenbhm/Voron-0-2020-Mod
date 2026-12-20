# AGENTS.md: context for AI coding agents

Read this before changing anything. `README.md` is the user-facing description (design decisions 1–17, check results); this file covers how to work on the project.

## What this is

The stock **Voron 0.2 R1** (a 1515-extrusion 3D printer, GPL-3.0, VoronDesign/Voron-0) **converted so every extrusion is 2020**, keeping the 120 mm build volume. Nothing is hand-modelled: a Python/CadQuery pipeline takes the stock master STEP and produces every output. Each part is stretched, moved or rebuilt by a rule, then checked against the stock model.

The pipeline produces:
* the printable STLs;
* part STEPs, the full-assembly STEP and panel DXFs;
* the BOM, docs, renders and a GLB viewer.

## Owner's fixed requirements

Do not revisit these.

* **Frame:** every extrusion is 2020. Keeping any 1515 is not acceptable.
* **Build volume:** 120 × 120 × 120 is kept, and the frame grows outward.
* **Fasteners:** M5 for frame joints (extrusion ends tapped M5), M3 T-nuts for printed parts.
* **Extrusion profile:** `source/profile.json` is the owner's actual stock, taken from the seller drawing. It is B-type 2020 with a 6.2 mm slot, and the owner has already tapped the bores M5 successfully. Change it only if the owner reports a fit-test failure.
* **Proof of fit:** fit is proven by simulation on the exact B-rep (STEP) geometry, not meshes, and every result is compared against the same check on the stock model.
* **Working style:**
  * The owner prefers that you make reasonable decisions yourself, without asking.
  * Keep machine load moderate: about 3–4 worker processes and a few GB of RAM. Never run giant all-in-one booleans; an early version crashed the machine.
* **Printing:** official Voron print orientations where an official STL exists, and no supports. The only exception is the XY Joint Lowers: build-plate-only support (decision 17).

## Repository layout

| Path | Contents | Made by |
|---|---|---|
| `STLs/` | 70 changed parts + 3 `Fit_Test_*` | `assemble.py --stl-only`, `coupon.py` |
| `STEP_parts/` | the same as STEP, plus panels, plus `Frame_2020_extrusions.step` | `assemble.py`, `coupon.py`, `frame2020.py` |
| `DXF/` | 9 panel outlines | `panels_dxf.py` |
| `docs/BOM_and_cut_list.md` | BOM and cut list | `bom.py` (generated: edit `bom.py`, not the .md) |
| `docs/wiring_and_belts.md`, `docs/stiffness.md` | wiring and belt lengths; frame stiffness | `wires.py`, `stiffness.py` (generated) |
| `docs/parts_report.json` | part list | `assemble.py` |
| `docs/slicing_report.json` | slicing results | `slice_all.py` |
| `docs/ASSEMBLY_NOTES.md`, `README.md`, `AGENTS.md` (+ `CLAUDE.md`, which imports it) | | **handwritten**: update them when the design changes |
| `docs/index.html` | GitHub Pages landing site, **handwritten**. At load time it fetches `docs/*.md` and the two JSON reports, so regenerated docs show up without edits. Repo name and release asset names are hard-coded at the top of its script | |
| `docs/renders/` | PNGs | `render_views.py ../docs/renders overview\|corners\|motion\|exploded` |
| `docs/viewer/` | `index.html` (handwritten three.js r147 UMD: light theme, studio environment light, bottom-sheet controls on phones), `model.glb` | `viewer_export.py` (with vertex normals: without them every surface renders black), then `gltf-transform meshopt` in `rebuild.sh` |
| `source/` | all code and config | |
| release assets | `V0.2R1_2020_STLs.zip`, and `V0.2R1_2020_Master_Assembly.step.zip` (about 700 MB unzipped; gitignored, over GitHub's 100 MB limit) | `assemble.py --step-only` + zip |

* **Generated working state:** `source/work/`, `source/.venv/` and `source/stock/`. All three are gitignored.
* **Panels:** they have no STLs, only STEP and DXF.

## Environment and commands

All commands run from `source/`.

```
./setup.sh                       # once: uv venv (Python 3.12, requirements.txt), download and verify the stock STEP, split into work/parts + work/tree.json
JOBS=4 ./rebuild.sh              # full pipeline into the repo root (about 1.5 h; about 1 GB per job, about 7 GB peak in sim.py)
.venv/bin/python -I sim.py stock && .venv/bin/python -I sim_dense.py stock   # once after setup: stock baselines (work/sim_stock.json, work/sim_dense_stock.json); compare by hand, contact by contact, with the *_new.json results
```

* **Python:** always `.venv/bin/python -I`. The scripts add their own folder to `sys.path`.
* **OpenCascade memory:** set `MMGT_OPT=0`; it lowers memory use. `rebuild.sh` exports it.
* **Loading B-reps:** use **absolute paths**: `load(os.path.abspath(...))`. A relative path silently returns an empty shape.
* **Iterating on parts:** `build.py --only "<path substring>" --force --jobs 3` rebuilds only the matching parts into `work/out/NNNN.brep`. Then run the checks, then re-export.
* **Export order:** `assemble.py ../ --stl-only` **wipes `STLs/`**, so always run `coupon.py ..` after it.
* **Slicing:** `slice_all.py` needs OrcaSlicer at `/Applications/OrcaSlicer.app`. It runs in `--strict` mode, which fails on any warning. Cantilever and overhang details appear only in the debug log. To find what the slicer flags, run `islands.py`, which is a layer-wise overhang finder.
* **Shell:** the owner's shell is zsh with `noclobber`, so use `>|` to overwrite. `cp` and `rm` are aliased to prompt; use `/bin/cp -f` and `/bin/rm -f`. Run long jobs in the background.

## How the conversion works

* **Indexing:** `extract_parts.py` splits the stock STEP into about 1683 leaf solids, `work/parts/NNNN_<name>.brep`, with `index.json` holding path, bbox and colour.
* **`build.py: plan(r)`:** maps each stock part, by its assembly path, to a `(kind, params)` rule. Kinds:

  | Group | Kinds |
  |---|---|
  | Basic | `drop`, `keep`, `move`, `warp` |
  | Hardware | `hw`, `hw_layer`, `m5` |
  | Rails | `strip` (M2 nut strips) |
  | Bed | `bed`, `bed_hw` |
  | Specials | `xy`, `cam`, `deck`, `midpanel`, `belt`, `cjoint`, … |

  `process()` executes the rule. `special_features()` and `special_hw()` apply per-part edits: hole recuts, fills, moved screws and relief pockets. Output goes to `work/out/NNNN.brep`, plus `work/out/plan.json` and `meta.json`. `meta.json` records replaced and moved hardware; `bom.py` reads it.
* **Band warp (`warp.py`):** each 15 mm frame band becomes 20 mm by inserting 2.5 mm of the part's own cross-section at two planes `OFF` = ±4.13 mm either side of the slot centreline. Features on the slot centre therefore move rigidly.
  * An op is `(axis, plane, d, side[, ("in"|"out", box)])`. Regional ops run first.
  * Predefined lists: `X_OPS`, `Y_FRONT_OPS`, `rear_y_ops`, `Z_OPS`, `ALL_OPS`.
  * When a plane cuts through a hole or insert, that hole gets stretched. The fix is a different plane for that part (see `remap_planes`, `TAB_Z`, `Z_MOTOR_OPS`) or moving the feature. `fastener_check.py` is what catches these.
* **New parts:**
  * The 2020 members are generated parametrically from `profile.json` (`frame2020.py`).
  * `newparts.py` makes the new parts: the idler cam lock, M2 nut strips and deck inserts.
* **Print orientation:** `print_orient.json` holds the official Voron orientation for each part. It was made once by `official_orient.py` against the official STLs, and `assemble.py` applies it. `ORIENT_OVERRIDE` in `assemble.py` covers the display mounts.

## Verification

Run this after any geometry change. Every result is compared with stock.

| Script | Checks | Result now |
|---|---|---|
| `qa.py` | static overlaps: part vs 2020 members (M5 taps opened), part vs part | Frame: face contacts ≤ 0.07 mm. New overlaps: only flexible parts (belts, filament), stock-equivalent clips/hinges ≤ 8 mm³, and alternate parts never fitted together |
| `sim.py new` | 18 extreme poses | Every contact also exists in stock and is ≤ stock (see the README table) |
| `sim_dense.py new` | 400 in-between placements | Only the extreme-pose stock contacts |
| `fastener_check.py` | plastic sleeve around 583 fastener/part pairs vs stock | 17 lose plastic, all accepted (listed below). Investigate any new one. |
| `slice_all.py` | OrcaSlicer strict mode | 73/73 clean. XY lowers marked `SUP`. About 64 h / 713 g for the full set |

**Accepted fastener findings.** Do not "fix" these.
* Screw 550 vs the stepper: a false positive.
* Corner axles M3x35 → M3x30 into a nut trap: intentional.
* Mid-panel M3x6 into part 733: intentional.
* Toolhead screw 379 stays M3x18: an M3x20 hits the BMG 50T gear.
* Z motor screws 544/547 lose about 10% under the head: the mount is trimmed for the Z posts.
* Screw 555: −4%, at the sleeve edge.

Use `render_views.py` to look at results; read the PNGs back to check them visually.

## Status (2026-12-20, release v1.0)

* **Done:** the conversion, all the checks above, all exports, docs and renders. The GitHub Pages site is `docs/`; the owner turns it on in the repo settings (branch `main`, folder `/docs`).
* **After a rebuild:** upload the two release zips with `gh release upload <tag> V0.2R1_2020_STLs.zip V0.2R1_2020_Master_Assembly.step.zip --clobber` (or make a new release). The site links to `releases/latest/download/...`.
* **Not physically tested.** The owner has the extrusions but has printed nothing yet. The next real-world step is printing the `Fit_Test_*` pieces.
* **Not yet run:**
  * `setup.sh` and `rebuild.sh` have not been run end to end in this repo layout. Paths were updated from the dev workspace, so expect small path fixes on the first run.
  * `sim_dense.py` was last run before the final display-mount and feet edits. Both are static parts.
* **Ideas not started:**
  * A Klipper config snippet. None is needed: the nozzle and bed both moved 5 mm, so the stock config stands (decision 3).
  * A physical-fit feedback loop: edit `profile.json`, then rebuild.

## Conventions

* **Commits:** small and descriptive. Keep generated outputs in sync with the code that makes them, in the same commit.
* **Don't edit generated files by hand.** For the BOM, STLs, STEPs and reports, change the script and regenerate.
* **Handwritten docs** (`README.md`, `docs/ASSEMBLY_NOTES.md`, this file): keep them in step with design changes. In the README, add a numbered decision for each new design decision.
* **Units:** all dimensions are mm, in stock assembly coordinates: Z up, origin at the frame centre, Y negative at the front.
