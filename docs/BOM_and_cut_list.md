# Voron 0.2 R1 on 2020 extrusion: cut list and BOM changes

All numbers come from the generated model (`V0.2R1_2020_Master_Assembly.step`). Anything not listed here is unchanged from the stock V0.2 R1 BOM.

## Extrusions

### 2020 (new): 6 mm slot, B-type (e.g. Misumi HFS5-2020 or generic 2020)

| Qty | Length (mm) | Use | End machining |
|---:|---:|---|---|
| 1 | 200 | Rear inner cross rail, bottom (replaces 1515 B) | both ends tapped M5 (blind joints into the side rails, heads in the side-rail slots) |
| 1 | 200 | Rear inner cross rail, top, under the A/B motors (replaces 1515 B) | both ends tapped M5 (blind joints into the side rails) |
| 2 | 202.5 | Inner Z posts, carry the Z rails (replace 1515 C) | none; M3 T-nuts for the rails, M5 blind joints from the rear rails |
| 4 | 202.5 | Frame corner posts | bottom tapped M5 (foot bolt); blind-joint access holes for the side and front rails (drill 5 mm through the slot at 10 mm from each end, see notes) |
| 2 | 200 | Frame side rails, bottom | both ends tapped M5 (M5 blind joints into the posts) |
| 2 | 200 | Frame side rails, top (carry the Y rails) | both ends tapped M5 (blind joints into the posts) |
| 2 | 200 | Upper side rails, sitting on the A/B drive and idler blocks | both ends tapped M5 (M5x10 through the drive/idler towers) |
| 1 | 200 | Front bottom rail | both ends tapped M5 (blind joints into the front posts) |
| 4 | 85 | Tophat posts | bottom tapped M5 (front two take the M5x10 cam-lock pins), blind-joint access holes at the top |
| 2 | 200 | Tophat top ring, sides | both ends tapped M5 |
| 1 | 200 | Tophat top ring, rear | both ends tapped M5 |
| 1 | 200 | Tophat top ring, front | both ends tapped M5 |
| 1 | 200 | Gantry X beam (replaces 1515) | none; clamped by the XY joints (M3 T-nuts in the bottom slot) |
| 1 | 100 | Bed frame rear member (replaces 1515) | none |
| 2 | 95 | Bed frame arms (replace 1515) | both ends tapped M5 (M5x10 blind joint into the rear member, M5x12 through the bed front) |

Total 2020: **4.64 m** (27 pieces; the frame alone without the tophat is 3.50 m).

## Frame geometry

| | Stock 1515 | 2020 conversion |
|---|---:|---:|
| Outer footprint (frame) | 230 x 230 mm | 240 x 240 mm |
| Interior between perimeter extrusions | 200 x 200 mm | 200 x 200 mm (unchanged) |
| Corner posts | 200 mm | 202.5 mm |
| Frame height, bottom rail underside to upper-rail top | 248 mm | 255.5 mm |
| Overall height incl. tophat | 328.35 mm | 340.85 mm |
| Tophat posts | 80 mm | 85 mm |
| Build volume | 120 x 120 x 120 | 120 x 120 x 120 (verified by the motion sweep at all travel extremes) |
| Extrusions | all 1515 | **all 2020, no 1515 anywhere** |
| Y rails | on the 1515 slot centre | dropped 2.5 mm onto the 2020 slot centre; the XY joints take up the difference |
| Rear inner rails / Z posts | 1515 | 2020; rear rails 2.5 mm further back, Z posts 20 mm square |
| Gantry X beam | 1515 | 2020, same top face height, 5 mm deeper downward; X rail 2.5 mm further forward |
| Bed, Z rails, nozzle | | whole bed, Z carriages and nozzle 5 mm forward (X rail 2.5 mm forward); the gantry's Y travel stops are unchanged, so the nozzle reaches the same bed positions as stock: **firmware unchanged** |
| Belt paths | x = +-113.9 | x = +-116.4 (moved 2.5 mm out with the posts); rear corners and A/B motors 5 mm further back |

## Panels (new sizes)

Thickness and material are as stock. Cut-outs move with the panel. Each panel is in `STEP_parts/` for a DXF export or laser file.

| Panel | Qty | New size (mm) | File |
|---|---:|---|---|
| Bottom Panel | 1 | 220.5 x 218 x 3 | `STEP_parts/Bottom_Panel_2020.step` |
| Deck Panel | 1 | 209 x 172 x 3 | `STEP_parts/Deck_Panel_2020.step` |
| Door Panel | 1 | 244 x 217 x 3 | `STEP_parts/Door_Panel_2020.step` |
| Lower Rear Panel | 1 | 217 x 182.5 x 3 | `STEP_parts/Lower_Rear_Panel_2020.step` |
| Mid Panel | 1 | 240 x 162.1 x 3 | `STEP_parts/Mid_Panel_2020.step` |
| Side Panel | 2 | 232.5 x 217 x 3 | `STEP_parts/Side_Panel_2020.step` |
| Tophat Side Panel | 4 | 217 x 73.5 x 3 | `STEP_parts/Tophat_Side_Panel_2020.step` |
| Tophat Top Panel | 1 | 217 x 217 x 3 | `STEP_parts/Tophat_Top_Panel_2020.step` |
| Upper Rear Panel | 1 | 217 x 73 x 3 | `STEP_parts/Upper_Rear_Panel_2020.step` |

## Hardware changes

| Change | Qty | Where |
|---|---:|---|
| M3x10 BHCS -> M5x10 BHCS | 8 | tophat top-ring blind joints |
| M3x10 BHCS -> M5x10 BHCS (top side rail front end, inside the idler cam pocket) | 2 |  |
| M3x10 BHCS -> M5x16 BHCS (top side rail end) | 2 |  |
| M3x12 BHCS -> M3x16 BHCS (tophat hinge pin: the knuckles are 5 mm further apart) | 2 |  |
| M3x12 BHCS -> M5x12 BHCS (2020 bed arm front end tap) | 2 |  |
| M3x16 BHCS -> M3x18 BHCS (X carriage body is 2.5 mm deeper) | 1 |  |
| M3x35 BHCS -> M3x30 BHCS + M3 hex nut (corner bearing axle, captive nut in the lower block) | 4 |  |
| M3x40 BHCS -> M5x45 BHCS | 4 | feet into the post bottoms (the model has both rear-right foot variants; you need 4) |
| M3x6 BHCS -> M3x8 BHCS (2020 gantry beam bottom slot) | 2 |  |
| M3x6 BHCS -> M3x8 BHCS (mid panel into 2020 Z post rear slot) | 6 |  |
| M3x8 BHCS + M3 nut -> M5x10 BHCS blind joint (2020 bed arm end tap) | 2 |  |
| M3x8 BHCS -> M3x10 BHCS (Z endstop mount on 2020 Z post) | 2 |  |
| M3x8 BHCS -> M5x10 BHCS | 14 | frame blind joints: side rails and front rail into the posts |
| M3x8 BHCS -> M5x10 BHCS (tophat cam pin) | 2 | pins in the front tophat post bottoms, caught by the idler cam locks |
| Thumb Nut: grip lobes trimmed to 15 mm diameter (front knob clears the 2020 front rail) | 3 |  |
| + M3 hex nut | 4 | captive nuts for the shortened corner axles (nut trap in the drive/idler lower blocks) |
| M3 hex nuts in extrusion slots -> M3 T-nuts for 2020 (roll-in or drop-in) | 136 | every printed part that bolts to a 2020 slot (drives, idlers, clips, skirts, feet, rail stops, spool holder...) |
| M2 hex adapter strips (Y rails) -> new printed 2020 M2 nut strips | 2 | `M2_Nut_Strip_2020`; same M2x6 screws and M2 nuts |
| GT2 6 mm belts A and B | 994 mm each (stock-routing equivalent 970 mm: +25 mm) | measured on the belt pitch line of the generated loop |

Screw lengths into 2020 slots: the printed parts keep their stock thickness, so stock M3 lengths still reach a 2020 T-nut. Check thread engagement when you assemble, and go 2 mm longer if a particular T-nut sits low.

## Printed parts

Every part below was regenerated for 2020. All other printed parts are the stock V0.2 R1 STLs (they only moved): see the list after the table.

| Part | Qty | Bounding box (mm, as installed) | Notes |
|---|---:|---|---|
| `A_Drive_Frame_Lower_2020.stl` | 1 | 66.0 x 57.0 x 27.5 | outer walls +5 mm, bearing column +2.5 mm in X, rear wall to the new rear plane; hex nut trap for the corner axle |
| `A_Drive_Frame_Upper_2020.stl` | 1 | 66.0 x 55.0 x 27.5 | tower 20 x 20 over the post, upper-rail bolt now M5 with a 10 mm counterbore |
| `[a]_A_Drive_Tensioner_2020.stl` | 1 | 59.0 x 33.0 x 17.8 | re-fit to the 2020 frame |
| `A_Idler_Lower_2020.stl` | 1 | 20.0 x 39.0 x 16.5 | 20 x 20 footprint, nut trap for the corner axle; rail clamp screw hole 1 mm further forward (y -94.3); rear relief pocket for the deeper XY joint at Y min (0.5 mm clearance) |
| `A_Idler_Upper_2020.stl` | 1 | 20.0 x 39.0 x 36.5 | 20 x 20 tower; d16.3 cam pocket, M5 rail bolt hole, d10.2 tophat pin entry; rail clamp screw + counterbore 1 mm further forward (about 2.2 mm wall to the relief); rear relief pocket for the XY joint at Y min |
| `B_Drive_Frame_Lower_2020.stl` | 1 | 66.0 x 57.0 x 27.5 | outer walls +5 mm, bearing column +2.5 mm in X, rear wall to the new rear plane; hex nut trap for the corner axle |
| `B_Drive_Frame_Upper_2020.stl` | 1 | 66.0 x 55.0 x 27.5 | tower 20 x 20 over the post, upper-rail bolt now M5 with a 10 mm counterbore |
| `B_Idler_Lower_2020.stl` | 1 | 20.0 x 39.0 x 25.5 | 20 x 20 footprint, nut trap for the corner axle; rail clamp screw hole 1 mm further forward (y -94.3); rear relief pocket for the deeper XY joint at Y min (0.5 mm clearance) |
| `B_Idler_Upper_2020.stl` | 1 | 20.0 x 39.0 x 27.5 | 20 x 20 tower; d16.3 cam pocket, M5 rail bolt hole, d10.2 tophat pin entry; rail clamp screw + counterbore 1 mm further forward (about 2.2 mm wall to the relief); rear relief pocket for the XY joint at Y min |
| `Deck_Panel_Slot_Insert_2020.stl` | 6 | 4.6 x 100.0 x 6.0 | notched around the 2020 Z posts and rear rail |
| `Display_Mounts_2020_left.stl` + `Display_Mounts_2020_right.stl` | 1 | 84.4 x 27.1 x 42.1 | follows the deeper front skirt |
| `Door_Handle_2020.stl` | 1 | 10.0 x 25.5 x 96.8 | door hardware follows the new door panel size |
| `Door_Latch_2020.stl` | 2 | 9.0 x 20.0 x 18.0 | door hardware follows the new door panel size |
| `Drag_Chain_Spacer_2020.stl` | 1 | 10.0 x 12.0 x 21.5 | re-fit to the 2020 frame |
| `Filament_Runout_Sensor_Foot_2020.stl` | 1 | 43.4 x 31.8 x 42.5 | wraps the 20 mm post corner; M5 post bolt with a 10 mm counterbore |
| `[a]_Foot_Accent_2020.stl` | 3 | 31.8 x 31.8 x 4.0 | accent plate under the foot, grown to the 20 mm post (B = alternate rear-right accent) |
| `[a]_Foot_Accent_B_2020.stl` | 2 | 31.8 x 31.8 x 4.0 | accent plate under the foot, grown to the 20 mm post (B = alternate rear-right accent) |
| `Front_Bottom_Left_Clip_2020.stl` | 1 | 37.8 x 4.8 x 35.0 | re-centred on the 2020 slot |
| `Front_Bottom_Right_Hinge_2020.stl` | 1 | 39.3 x 4.8 x 35.0 | re-centred on the 2020 slot |
| `Front_Left_Foot_2020.stl` | 1 | 31.8 x 31.8 x 42.5 | wraps the 20 mm post corner; M5 post bolt with a 10 mm counterbore |
| `Front_Left_Skirt_2020.stl` | 1 | 52.9 x 17.0 x 42.1 | follows the 240 mm footprint |
| `Front_Right_Foot_2020.stl` | 1 | 31.8 x 31.8 x 42.5 | wraps the 20 mm post corner; M5 post bolt with a 10 mm counterbore |
| `Front_Right_Skirt_2020.stl` | 1 | 52.9 x 17.0 x 42.1 | follows the 240 mm footprint |
| `Front_Top_Left_Clip_2020.stl` | 1 | 34.2 x 4.9 x 73.0 | re-centred on the 2020 slot |
| `Front_Top_Right_Hinge_2020.stl` | 1 | 35.7 x 4.8 x 73.0 | re-centred on the 2020 slot |
| `Headless_Skirt_Insert_2020.stl` | 1 | 85.2 x 17.0 x 42.0 | follows the 240 mm footprint |
| `Hinge_A_Bottom_2020.stl` | 1 | 22.3 x 16.8 x 87.6 | re-centred on the 2020 slot |
| `Hinge_A_Top_2020.stl` | 1 | 20.0 x 17.0 x 44.4 | re-centred on the 2020 slot |
| `Hinge_B_Bottom_2020.stl` | 1 | 22.3 x 16.8 x 87.6 | re-centred on the 2020 slot |
| `Hinge_B_Top_2020.stl` | 1 | 20.0 x 17.0 x 44.4 | re-centred on the 2020 slot |
| `[a]_Idler_Cam_Lock_2020.stl` | 2 | 16.0 x 17.0 x 14.2 | new part: d16 rotary cam for the M5 tophat pin (6 mm hex key) |
| `Left_Bottom_Panel_Clip_2020.stl` | 1 | 4.4 x 37.7 x 35.0 | re-centred on the 2020 slot |
| `Left_Top_Panel_Clip_2020.stl` | 1 | 4.4 x 37.7 x 73.0 | re-centred on the 2020 slot |
| `[a]_Logo_Insert_2020.stl` | 2 | 15.0 x 8.5 x 15.0 | skirt logo insert, 2.5 mm deeper to match the skirt pocket |
| `Lower_Hinge_Clip_2020.stl` | 1 | 5.4 x 40.2 x 35.0 | re-centred on the 2020 slot |
| `Lower_Left_Clip_2020.stl` | 3 | 4.4 x 34.9 x 22.0 | re-centred on the 2020 slot |
| `Lower_Right_Clip_2020.stl` | 3 | 4.4 x 34.9 x 22.0 | re-centred on the 2020 slot |
| `M2_Nut_Strip_2020.stl` | 5 | 4.0 x 145.0 x 10.6 | new part, replaces the 1515 M2 hex adapter under each Y rail |
| `Mains_Inlet_Foot_2020.stl` | 1 | 89.9 x 57.0 x 61.5 | wraps the 20 mm post corner; M5 post bolt with a 10 mm counterbore |
| `Middle_Panel_Clip_2020.stl` | 9 | 4.4 x 20.0 x 25.0 | re-centred on the 2020 slot |
| `[a]_Rail_Stop_2020.stl` | 2 | 3.6 x 10.0 x 20.0 | Y rail end stops, 20 mm tall to match the 2020 rail |
| `Rear_Bed_Mount_Left_2020.stl` | 1 | 45.9 x 40.7 x 32.3 | re-fit to the 2020 bed frame and Z carriages (left: underside notched to clear the Z endstop mount at Z max) |
| `Rear_Bed_Mount_Right_2020.stl` | 1 | 48.4 x 64.4 x 32.3 | re-fit to the 2020 bed frame and Z carriages (left: underside notched to clear the Z endstop mount at Z max) |
| `Rear_Left_Bottom_Clip_2020.stl` | 1 | 34.9 x 4.4 x 35.0 | re-centred on the 2020 slot |
| `Rear_Right_Bottom_Clip_2020.stl` | 1 | 34.9 x 4.4 x 35.0 | re-centred on the 2020 slot |
| `Rear_Right_Foot_2020.stl` | 1 | 31.8 x 31.8 x 42.5 | wraps the 20 mm post corner; M5 post bolt with a 10 mm counterbore |
| `Right_Bottom_Side_Panel_Clip_2020.stl` | 2 | 4.4 x 37.7 x 35.0 | re-centred on the 2020 slot |
| `Right_Top_Panel_Clip_2020.stl` | 2 | 4.4 x 37.7 x 73.0 | re-centred on the 2020 slot |
| `Side_Skirts_Left_2020_front_half.stl` + `Side_Skirts_Left_2020_rear_half.stl` | 1 | 17.0 x 190.9 x 42.1 | follows the 240 mm footprint; printed as front and rear halves (as stock: a whole side is too long for the V0 bed), one STL per half |
| `Side_Skirts_Right_2020_front_half.stl` + `Side_Skirts_Right_2020_rear_half.stl` | 1 | 17.0 x 190.9 x 42.1 | follows the 240 mm footprint; printed as front and rear halves (as stock: a whole side is too long for the V0 bed), one STL per half |
| `Spool_Holder_2020.stl` | 1 | 20.0 x 92.0 x 60.0 | 20 mm wide rear-rail mount |
| `Stealth_Bed_Front_2020.stl` | 1 | 82.2 x 24.2 x 23.5 | 20 mm arm pockets, M5 counterbores into the arm ends; lower front lip trimmed to clear the front rail at Z max |
| `Strain_Relief_Spacer_2020.stl` | 2 | 6.5 x 22.8 x 6.5 | follows the deeper carriage |
| `T8_Nut_Block_2020.stl` | 1 | 28.0 x 44.2 x 25.0 | follows the bed (leadscrew stays put) |
| `[a]_Thumb_Nut_2020.stl` | 1 | 14.5 x 15.0 x 4.5 | grip lobes trimmed to 15 mm diameter so the front knob clears the 2020 front rail at Z max |
| `[a]_Thumb_Nut_B_2020.stl` | 2 | 15.0 x 15.0 x 4.5 | grip lobes trimmed to 15 mm diameter so the front knob clears the 2020 front rail at Z max |
| `Top_Panel_Clip_2020.stl` | 4 | 39.9 x 39.9 x 4.4 | re-centred on the 2020 slot |
| `Upper_Hinge_Clip_2020.stl` | 1 | 5.4 x 40.4 x 73.0 | re-centred on the 2020 slot |
| `Upper_Left_Panel_Clip_2020.stl` | 4 | 4.4 x 37.6 x 35.0 | re-centred on the 2020 slot |
| `Upper_Right_Panel_Clip_2020.stl` | 4 | 4.4 x 37.7 x 35.0 | re-centred on the 2020 slot |
| `X_Carriage_Body_2020.stl` | 1 | 34.0 x 28.5 x 36.2 | 2.5 mm deeper rear, so the nozzle stays at the stock offset from the shifted X rail |
| `XY_Joint_Left_Lower_2020.stl` | 1 | 39.1 x 35.7 x 26.5 | bearing stacks +2.5 mm outward and 5 mm forward (they follow the toolhead belt clamps), seat for the 20 mm deep beam, carriage mount 2.5 mm lower for the lowered Y rail |
| `XY_Joint_Left_Upper_2020.stl` | 1 | 39.5 x 35.7 x 24.8 | bearing stacks +2.5 mm outward and 5 mm forward (they follow the toolhead belt clamps), seat for the 20 mm deep beam, carriage mount 2.5 mm lower for the lowered Y rail |
| `XY_Joint_Right_Lower_2020.stl` | 1 | 39.1 x 35.7 x 26.5 | bearing stacks +2.5 mm outward and 5 mm forward (they follow the toolhead belt clamps), seat for the 20 mm deep beam, carriage mount 2.5 mm lower for the lowered Y rail |
| `XY_Joint_Right_Upper_2020.stl` | 1 | 39.5 x 35.7 x 24.8 | bearing stacks +2.5 mm outward and 5 mm forward (they follow the toolhead belt clamps), seat for the 20 mm deep beam, carriage mount 2.5 mm lower for the lowered Y rail |
| `[a]_Z_Endstop_Mount_2020.stl` | 1 | 28.0 x 32.2 x 18.0 | 20 mm Z post clamp |
| `[a]_Z_Motor_Mount_2020.stl` | 1 | 48.6 x 45.3 x 25.0 | re-fit between the 2020 Z posts and the rear rail |

Printed parts that only move (their stock STL still fits): B Drive Tensioner, Display Diffuser, Display Faceplate, Encoder Knob, Motor Panel, Rear Skirt, Spacer, Spacers, Tensioner Knob.


## Build notes

* **Access holes for blind joints.** As on the stock V0, the rails join the posts with blind joints: the screw goes into the tapped rail end and its head sits in the post slot. Drill a 5 mm access hole through the post for the 3 mm hex key, on the face opposite each joining rail, 10 mm from the post end (that is the rail centreline, at both the bottom and the top). The 2020 rear inner rails join the side rails 47 mm from the rear end of each side rail (rail centreline y = 73), and the Z posts take M5 blind joints from the rear rails: drill those access holes 5 mm too.
* **Tapping.** Every 2020 end that takes a screw is tapped M5 into the 4.2 mm bore. That covers 4 post bottoms (feet), all 7 frame rails, the 2 upper side rails, the 4 tophat ring rails, and the bottoms of the 2 front tophat posts (cam pins).
* **T-nuts.** Everywhere the stock printer drops an M3 hex nut into a 1515 slot, use an M3 2020 T-nut (roll-in or hammer-head, 6 mm slot). The printed parts keep their stock wall thickness, so stock screw lengths work; check engagement as you go.
* **Bed frame.** The two 95 mm arms take an M5x10 blind joint into the 100 mm rear member (head in the rear member's front slot) and an M5x12 through the printed bed front into the arm's front end tap.
* **Firmware.** No change from the stock V0.2 config. The nozzle and the bed both moved 5 mm forward and the gantry's travel stops did not move, so at both Y limits the nozzle sits exactly where it does on stock relative to the bed (checked in the model: 3.43 mm and 123.43 mm from the plate's front edge, stock and 2020). Keep your stock `[stepper_x]`, `[stepper_y]` and `[stepper_z]` values.
* **Order of assembly** is unchanged from the stock manual. The drive and idler corner axles (M3x30) now go in from the top and catch a nut in the lower block before the block goes onto the post.
* **Tophat.** Thread the M5x10 pins into the front tophat post bottoms and leave 6.4 mm (head included) standing proud of the post end. The idler cam locks (6 mm hex key) close over the pin heads.
* **Deck panel.** The stock 3 mm deck panel now sits in a 6.2 mm slot. Slide two `Deck_Panel_Slot_Insert_2020` U-channels onto the panel edge per rail, or shim with tape.

