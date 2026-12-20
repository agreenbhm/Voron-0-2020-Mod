# Voron 0.2 R1, 2020 extrusion conversion

> Unofficial community mod. It is not made, reviewed or supported by Voron Design. It is based on their open-source [Voron 0.2 R1](https://github.com/VoronDesign/Voron-0) (GPL-3.0).

The stock Voron 0.2 R1, regenerated for a 2020 frame (20 x 20 mm, 6 mm slot). **Every extrusion is 2020; no 1515 is left anywhere:** frame, tophat, rear cross rails, Z posts, gantry X beam and bed frame.

* **Build volume:** unchanged, 120 x 120 x 120. The motion sweep below covers every travel extreme.
* **Frame:** grows outward, from a 230 x 230 to a 240 x 240 mm footprint. The 200 x 200 interior is unchanged.
* **Fasteners:** extrusion ends are tapped M5. Printed parts bolt to the slots with M3 T-nuts.
* **Firmware:** unchanged from your stock V0.2 config (see decision 3).
* **Extrusion profile:** `source/profile.json` (slot 6.2, lip 1.8, cavity 11 × 6.1, bore 4.2 tapped M5), from the seller drawing of the beams actually bought. A fit-test coupon checks it in about 50 minutes of printing.
* **Printing:** every STL slices clean in OrcaSlicer in the official Voron orientation where one exists. Only the two XY Joint Lowers need support (build plate only). The full set is about 64 h and 713 g of ABS.
* **Website:** https://agreenbhm.github.io/Voron-0-2020-Mod/ (GitHub Pages from `docs/`): overview, 3D viewer, part list with downloads, BOM and assembly notes.
* **Full assembly STEP:** about 700 MB, too large for git. Download `V0.2R1_2020_Master_Assembly.step.zip` (123 MB) from the [latest release](../../releases/latest), which also has every STL in one zip.
* **Browse it in 3D:** serve `docs/viewer/` with any local web server (for example `python3 -m http.server` inside it) and open it in a browser, or load `docs/viewer/model.glb` in any glTF viewer. The viewer can hide assemblies, explode the model and highlight every changed part.

![2020 conversion](docs/renders/overview_2020.png)
(orange = printed parts regenerated for 2020; compare `docs/renders/overview_stock.png`)

![travel extremes](docs/renders/motion_extremes.png)

![idler relief at Y min](docs/renders/idler_relief_ymin.png)
(XY joint, translucent blue, parked at the front travel limit inside the idler relief pocket)

## What's in this repository

| Path | What |
|---|---|
| [Releases](../../releases/latest): `V0.2R1_2020_Master_Assembly.step.zip` | The full machine with the original assembly tree, colours and part names. Modified parts carry "(2020)" in their names and the new screws are named. It is about 700 MB unzipped, because every instance is written out separately. |
| `STLs/` | 73 watertight STLs: 70 changed parts plus 3 `Fit_Test_*` pieces. Each is oriented as the official Voron STL where one exists, otherwise flat face down. They are only the parts that differ from stock; everything else is the stock V0.2 R1 STL. `[a]_` marks accent-colour parts, as in the stock repo. Each side skirt is two files (front and rear half), as stock, because a whole side is too long for the V0 bed. The display mounts are one file per side, like the official ones. |
| `STEP_parts/` | The same parts as STEP, plus every resized panel. `Frame_2020_extrusions.step` has all 27 extrusions on their own: frame, tophat, inner rails, Z posts, X beam and bed frame. |
| `DXF/` | The 9 resized panels as flat DXF outlines with all cut-outs, in mm, for laser or router cutting (3 mm sheet). |
| [`docs/BOM_and_cut_list.md`](docs/BOM_and_cut_list.md) | Cut list, panel sizes, every hardware change, printed part list and build notes. |
| [`docs/ASSEMBLY_NOTES.md`](docs/ASSEMBLY_NOTES.md) | What differs from the stock assembly manual, step by step, with exploded views of the changed areas. |
| [`docs/wiring_and_belts.md`](docs/wiring_and_belts.md) | Harness length changes for every run (motors, switches, display, mains, bed, umbilical), plus the belt length. |
| [`docs/stiffness.md`](docs/stiffness.md) | Frame stiffness, 1515 vs 2020, from a beam-element model of the extrusion frame. |
| `docs/slicing_report.json` | OrcaSlicer result for every STL: print time, filament and any warning. |
| `docs/parts_report.json` | Machine-readable version of the printed part list. |
| `docs/index.html` | The GitHub Pages site. It reads the BOM, notes and reports in `docs/` at load time, so it stays current when they are regenerated. |
| `docs/viewer/` | A browser viewer (`index.html`) and an 11 MB lightweight copy of the assembly (`model.glb`, meshopt-compressed glTF). |
| `docs/renders/` | Overview (2020 vs stock), corner close-ups, the four motion extremes, the idler relief at Y min, and exploded views of the changed areas (`explode_*.png`). |
| `AGENTS.md`, `CLAUDE.md` | Working context for AI coding agents: how the pipeline works, how to check changes, current status. |
| `source/` | The parametric and automation source that produced everything here. `setup.sh` prepares it once; `rebuild.sh` reruns the whole pipeline from `profile.json`. |

## Design decisions

1. **Interior kept, frame grows outward.** The inner faces of the perimeter extrusions stay at ±100 mm. Every 15 mm band becomes 20 mm, and slot centrelines move 2.5 mm outward (107.5 to 110). Printed parts are stretched by inserting 2.5 mm slices on either side of each slot centre, so holes and slot features stay on the slot.
2. **Heights.** The bottom rails keep the stock centreline, so the deck and electronics stay put. The top side rails keep the stock top face (249.2), so the drive/idler layer, belts, gantry and toolhead are at stock heights. The Y rails drop 2.5 mm onto the 2020 slot centre; the XY joints take that up and are 2.5 mm taller on the carriage side. The upper side rails and the tophat rise 5 mm.
3. **Inner 2020 members.** In stock, the rear cross rails, the Z posts and the X beam are 1515. As 2020 they are 5 mm deeper, so the inside of the machine had to be rearranged:

   | Item | Change |
   |---|---|
   | Rear cross rails | y 63..83 |
   | Z posts | 20 x 20 at x ±(24.5..44.5), y 43..63 |
   | Whole bed, Z rails and carriages | 5 mm forward |
   | A/B motors and rear corner bearings | 5 mm back |
   | X beam | 200 mm long, same top face, 5 mm deeper downward |
   | X rail | 2.5 mm forward |
   | Toolhead and nozzle | 5 mm forward |
   | XY-joint bearing stacks | 2.5 mm outward and 5 mm forward, so they stay in line with the toolhead belt clamps |

   **Klipper: no change.** The bed and the nozzle both moved 5 mm forward and the gantry's travel stops did not move, so at both Y limits the nozzle lands exactly where it does on stock relative to the bed (3.43 mm and 123.43 mm from the plate's front edge in both models). Keep your stock `[stepper_x]`, `[stepper_y]` and `[stepper_z]` values.
4. **Bed frame.** It is 2020: a 100 mm rear member and two 95 mm arms. The arms attach to the rear member with an M5x10 blind joint and to the bed front with M5x12. The rear bed mounts and the bed front were trimmed so the bed clears the front bottom rail and the Z endstop mount at Z max. Each trim has a 45° underside, so the parts still print flat-side down. The bed's 2.5 mm downward stretch sits below the drag-chain tab's holes, so the tab, its spacer and the chain keep their stock heights. The thumb-nut grip lobes are trimmed to 15 mm diameter so the front knob clears the front rail.
5. **Idler relief pocket.** At the front travel limit, the deeper XY joints park where the idler tail used to be. Each idler (upper and lower blocks) has a pocket shaped like the joint's swept path plus 0.5 mm clearance; stock has 0.28 mm there. To keep a sound wall beside the pocket, the M3x35 screw that clamps the idler to the rail (and its slot nut) moved 1 mm forward, to y −94.3. Its hole and counterbore were recut with the stock profile. The thinnest wall is now about 2.2 mm of plastic beside that screw's head, about 5 perimeters. Where the pocket left a 1 mm skin over its flat roof, the skin is cut through so the upper block prints without a floating ledge.
6. **Belts.** Paths move 2.5 mm outward with the posts, and the rear corners and motors move 5 mm back. Each belt is **994 mm** (stock layout: 970 mm).
7. **Drive frames.** They follow the bands in X. In Y, a 5 mm insert behind the inboard section moves the motor and rear corner back with the new rear rails.
8. **Corner bearing axles.** In stock, the M3x35 axle threads into the 1515 post bore, but the 2020 bore is M5. The axle is now M3x30 into a captive hex-nut trap in the lower block.
9. **Idler cam lock (new part).** It is 16 mm OD with a swept chamber for an M5 BHCS head on the front tophat post bottom.
10. **New small parts.** Y-rail M2 nut strips that follow the real 2020 slot cavity, and deck panel slot inserts.
11. **Fasteners.** All frame blind joints, the upper-rail ends, the tophat ring joints, the tophat cam pins, the bed arms and the foot bolts (M5x45 through the foot into the post) are M5. The full list with quantities is in the [BOM](docs/BOM_and_cut_list.md).
12. **Extrusion profile.** Every slot-engaging feature is generated from `source/profile.json`:
    * the M2 nut strips, deck inserts, slot keys and nut seating;
    * the screw-head checks for the M5 blind joints.

    The values are from the seller drawing of the beams already bought: B-type 2020, slot 6.2, lip 1.8, cavity 11 × 6.1 under the lip, 90° V floor, core 7.8 and bore 4.2. Those beams tap M5 cleanly. For another supplier, print the fit-test coupon, edit `profile.json` and run `source/rebuild.sh`.
13. **Display.** The faceplate, PCB, knob and their screws move as one rigid group with the front skirt, so they are stock parts. Only the two mounts change: their rear wall is 2.5 mm deeper, so the M3 frame bolt lands on the slot centre.
14. **Z motor mount.** The mount is stretched for the 2020 rear rail only outside the motor footprint, so its three motor screws stay on the motor's holes.
15. **Feet.**
    * The post band's stretch plane moved from 111.63 to 114 mm, so the M2 self-tapper holes move rigidly and stay round.
    * The M5 foot bolt's head counterbore would cut into the accent's corner M2 screw at its stock spot, 4 mm off the post axis. That screw is now 6 mm off.
16. **Smaller hardware changes.**
    * Tophat hinge pins: M3x16 (stock: M3x12), because the knuckles are 5 mm further apart.
    * The two motor-panel screws keep the drive frame's height.
    * The XY Joint Lower beam screw's stock hole is refilled before the new one is cut, so the M3x8 head seats fully.
    * The toolhead carriage screw stays an M3x18: an M3x20 would touch the extruder's 50-tooth gear. Its thread engagement is 1.9 mm, against 2.4 mm in stock.
17. **XY Joint Lower printing.** The 2020 X beam's 5 mm seat pocket is a ceiling when the block prints upside down, as stock. Side cheeks would have made it a bridge, but the rear cheek collides with the drive frame at full Y travel. Print this part with build-plate-only support; it is the only part in the set that needs support.

## How it was checked

All checks use the exact B-rep geometry (OpenCascade booleans), not meshes.

* **Static interference:** every part was checked against every 2020 member, with the M5 end taps opened, and against every other part. The results were compared pair by pair with the stock model.
  * No member overlaps any other member.
  * Parts against members: only face contacts up to 0.07 mm thick.
  * Part against part: nothing new beyond clamp interfaces. Panel clips and hinges are at most 8 mm³ above the same contact in stock; these are 0.03–0.07 mm modelled pinches over a larger area. Belts and filament are modelled as solids. The remaining items are alternates that are never installed together: the headless skirt insert vs the display mounts, and the plain rear-right foot vs the runout-sensor foot's hardware.
* **Motion sweep (`sim.py`):** the gantry, toolhead and bed were moved to every travel extreme (X ±60, full Y, Z 0 and 120: 18 poses, 40 unique relative placements). Every moving part was intersected with every part it can reach. Every remaining contact exists in the stock model at the same pose and is at least as large there:

  | Contact | 2020 (mm³) | Stock (mm³) | What it is |
  |---|---:|---:|---|
  | TR8 nut / leadscrew | 187 | 168 | threads modelled as solids; checked coaxial, the difference is thread phase |
  | Z endstop switch / Z carriage | 49 | 49 | switch lever pressed at Z max |
  | Z carriage / rail stop | 11 | 11 | stock model over-travels slightly at Z=120 |
  | Z carriage / endstop mount | 4 | 12 | same |
  | Deck / M3x40 | 3 | 3 | stock model |
  | Y carriages / rear top rail | 0.8 | 0.8 | stock model (face touch at Y max) |

* **In-between sweep (`sim_dense.py`):** a further 400 placements between the extremes check that nothing collides partway through a move:

  | Motion | Step |
  |---|---|
  | Bed Z | every 5 mm |
  | Gantry Y | every 4 mm |
  | Toolhead | 15 x 10 mm grid |
  | Gantry vs toolhead X | every 7.5 mm |
  | Gantry vs bed Y | every 4 mm at the top three bed heights |

  Contacts appear only at the two travel extremes, and they are exactly the stock-equivalent ones in the table above. The leadscrew/TR8 pair is skipped here; it is checked at the extremes above, and its thread boolean takes minutes.
* **Fastener engagement (`fastener_check.py`):** for all 583 screw/insert/nut and printed-part pairs, the plastic in a sleeve around the fastener (its envelope + 1 mm) is compared with stock.

  | Result | Pairs |
  |---|---:|
  | Same or more plastic | 566 |
  | Lose more than max(0.5 mm³, 4%) | 17 |

  Every one of the 17 is intentional or explained:
  * the corner bearing axles: M3x30 into a captive nut instead of an M3x35 into the 1515 bore;
  * the mid-panel screws, now M3x8 into the Z-post slot;
  * the toolhead M3x18 (decision 16);
  * a 0.5 mm sliver under two Z motor screw heads, where the mount is trimmed to clear the 2020 Z posts;
  * a 4% sleeve-edge change on one runout-foot screw;
  * one adjacency false positive.

  This check found and fixed several problems:
  * a Z motor screw that had left its motor hole;
  * stretched M2 holes in the feet;
  * the M5 foot-bolt counterbore cutting into the accent screws;
  * short tophat hinge pins;
  * motor-panel screws 2.5 mm low;
  * the drag-chain tab's lower insert, split by the bed's stretch plane;
  * the display mounts and self-tappers;
  * a stale hole under the XY-joint beam screw.
* **Printability (`slice_all.py`):** every STL is sliced on its own by OrcaSlicer 2.5 in `--strict` mode, which fails on any warning, such as a floating cantilever or support needed. Settings are Voron: 0.2 mm layers, 4 walls, 5/5 shells, 40% grid infill, ABS, no support.
  * **Result:** 73/73 pass in the exported orientation. The two XY Joint Lowers pass with build-plate-only support (decision 17).
  * **Time and filament:** about 64 h and 713 g for the full set, counting copies.
  * **Fixes:**
    * idler relief skins cut through;
    * 45° undersides on the bed trims;
    * display mount rear wall kept flat and split per side, as in the official files.
* **Frame stiffness (`stiffness.py`, [`docs/stiffness.md`](docs/stiffness.md)):** a 3D beam model of the extrusion frame, with section properties computed from the real profiles. The 2020 frame is about 3× stiffer in racking, twist and gantry load, and weighs 1468 g against 904 g.
* **Tightest new clearances:**
  * 0.5 mm between the XY joint and the idler relief at Y min (checked in steps from y −91.85 to −80);
  * 0.8 mm between the bed arm and the front bottom rail at Z max.
* **Part integrity:** every rebuilt part is a valid solid (OpenCascade `BRepCheck`), and per-part warnings are logged. Insert holes and rubber-foot/microswitch pockets were redrilled where a slice crossed them. Screws were slid until their heads seat in the slot (`nutfix.py`).
* **STL check:** all 70 STLs reload from disk watertight, with consistent winding and positive volume. Where OpenCascade's mesher leaves a gap, `meshrepair.py` closes it without moving any vertex: it splits T-junctions and triangulates skipped faces on their true surface, accepting a fill only within 0.02 mm. Two stock defects were fixed at the source: the skirt halves are no longer fused into one solid, and the idler cam-pocket fill no longer leaves zero-thickness seams.
* **Panel DXFs:** each DXF is the panel cut at mid-thickness. Volume ÷ outline area is 3.00 mm for every panel, so no cut-out is missing, and every DXF reads back at the BOM size.
* **STEP read-back:** the assembly STEP reads back with no missing parts.

## Before you print

* **Untested:** this is a geometric conversion and has not been printed or built. Print one drive frame (lower and upper), one idler pair and one XY joint first, and test-fit them on your actual extrusion.
* **Stretched details:** a chamfer or detail that crosses a slice plane gets 2.5 mm longer. On the logo insert and the display faceplate this is visible but harmless.
* **Thin walls:** the thinnest wall is about 2.2 mm, beside the idler clamp screw (see decision 5). Also look over the lower blocks around the new M3 nut traps.
* **Fit test first:** print the three `Fit_Test_*` STLs (about 50 min, 8 g) and try them on a beam end. If the slot keys, nut strip or deck insert are tight or loose, adjust `source/profile.json` and run `source/rebuild.sh` (decision 12).
* **Cables:** see [`docs/wiring_and_belts.md`](docs/wiring_and_belts.md). Every run is 2 to 10 mm longer, except the umbilical to the electronics, which is 6 mm shorter. Adding 10 to 20 mm to a stock harness covers each run; the umbilical-to-toolhead reach grows 9.5 mm.
* **Editing parts:** the STEP parts are solid bodies made by stretching the stock parts, not feature-based CAD. To change a part, change the rule in `build.py` and rerun the pipeline, or remodel it.

## How it was made (source/)

Python with CadQuery/OpenCascade. Scripts always run with `python -I`. You need [uv](https://docs.astral.sh/uv/), curl and unzip, optionally Node.js (to compress the viewer model), plus [OrcaSlicer](https://github.com/SoftFever/OrcaSlicer) at `/Applications/OrcaSlicer.app` for the slicing step. It was developed on macOS; Linux should work if you edit that path.

```
cd source
./setup.sh                      # once: venv from requirements.txt, then download the stock V0.2 R1 STEP (SHA-256 checked) and split it into work/
JOBS=4 ./rebuild.sh             # everything, written back into this repository; about 1.5 h on 4 cores, ~1 GB per job, 7 GB peak
```

It runs, in order:
1. `build.py`
2. `frame2020.py`
3. `nutfix.py`
4. `qa.py`
5. `sim.py`
6. `sim_dense.py`
7. `fastener_check.py`
8. `assemble.py`
9. `coupon.py`
10. `panels_dxf.py`
11. `bom.py`
12. `wires.py`
13. `stiffness.py`
14. `viewer_export.py`
15. `slice_all.py`

Then it zips the master STEP and the STLs, which are release assets. Each step logs to `source/work/rebuild_<step>.log`, and the script stops at the first failure. `official_orient.py` produced `print_orient.json` from the official Voron STL repository. It is not in the loop; rerun it only if the official STLs change. `render_views.py ../docs/renders overview|corners|motion|exploded` makes the images.

| File | What |
|---|---|
| `extract_parts.py`, `extract_colors.py` | split the stock master STEP into its 1683 B-rep parts |
| `frame2020.py` | the parametric 2020 members, profile and cut list |
| `warp.py` | the band-stretch operations that map stock coordinates to 2020 |
| `newparts.py` | the new parametric parts |
| `build.py` | per-part rules and feature edits |
| `belts.py` | belt paths and lengths |
| `meshrepair.py` | exact STL repairs (T-junctions, skipped faces) |
| `panels_dxf.py` | panel DXFs |
| `qa.py`, `sim.py`, `sim_dense.py` | static interference, extreme-pose sweep, in-between sweep |
| `profile.json` | the extrusion profile every slot feature is built from |
| `fastener_check.py` | plastic around every fastener, new vs stock |
| `coupon.py` | the fit-test coupon |
| `official_orient.py`, `print_orient.json` | official Voron print orientation per part (24-rotation match to the official STLs) |
| `slice_all.py`, `slicer/` | OrcaSlicer batch slicing with Voron settings |
| `islands.py` | layer-by-layer overhang finder, used to locate what the slicer flags |
| `wires.py`, `stiffness.py` | harness lengths, frame stiffness |
| `viewer_export.py` | the GLB viewer copy |
| `setup.sh`, `requirements.txt` | one-time setup |
| `rebuild.sh` | the whole pipeline |
| `dump_tree.py`, `diag.py`, `probe.py`, `secplot.py`, `orient_check.py` | debugging helpers |

## References

No existing V0-on-2020 conversion turned up in a search. Related projects: https://mods.vorondesign.com/details/EqTd3ybfbII7gUWASGtY0g, https://www.printables.com/model/960119-voron-enderwire-full-2020-extrusion-frame-ender-3, https://github.com/chrisheninger/Voron-0, https://github.com/zruncho3d/BoxZero

## License and credits

* **Design:** based on the [Voron 0.2 R1](https://github.com/VoronDesign/Voron-0) by [Voron Design](https://vorondesign.com), licensed GPL-3.0. Voron Design owns the Voron name and logo. This is an unofficial mod, so please don't ask Voron Design or their Discord for support with it.
* **This repository:** the parts, documents and source here are released under the same license, [GPL-3.0](LICENSE).
