# Assembly notes: what differs from the stock V0.2 manual

Build in the stock manual's order. This page lists only the steps that change on the 2020 frame. Each section has an exploded view rendered from the model: hardware that changed is orange and 2020 members are grey. Hardware quantities are in `BOM_and_cut_list.md`; harness lengths are in `wiring_and_belts.md`.

## Before you start

1. **Check the extrusion against `source/profile.json`.** The numbers there are slot 6.2, lip 1.8, cavity 11 × 6.1 and bore 4.2 for M5. They match the seller drawing for the beams already bought, and those beams tap M5 cleanly.
   * Print `STLs/Fit_Test_*.stl` first, about 50 minutes and 8 g. It contains:
     * an end cap that keys into all four slots;
     * a 25 mm M2 nut-strip piece;
     * a 25 mm deck-insert piece.
   * The cap should slide over the extrusion end with light friction and its keys should drop into the slots.
   * The cap's M5 counterbore should line up with the tapped bore.
   * Check the M3 heat-set insert and the M3 hex-nut trap on the ears with your own inserts and nuts.
   * If anything is tight or loose, change `profile.json` (`slot`, `lip`, `fit_clearance`) and run `source/rebuild.sh`.
2. **Tap and drill the extrusions** as listed in the BOM build notes: M5 in every end that takes a screw, and 5 mm access holes for the blind joints.

## Corner stacks: drives and idlers

![rear-right drive](../renders/explode_drive_rear_right.png)
![front-left idler](../renders/explode_idler_front_left.png)

* **Corner bearing axle.** The axle is now an M3x30 (stock: M3x35), and it no longer threads into the post: the 2020 bore is M5.
  * Drop an M3 hex nut into the trap under the lower block before the block goes onto the post.
  * Put the axle in from the top.
* **Top side rail ends.**
  * Rear: an M5x16 BHCS through the drive frame upper's wall, from the rear, into the rail's tapped end.
  * Front: an M5x10 BHCS from inside the idler's cam pocket.
  * Fit them before the cam lock goes in.
* **Idler clamp screw.** The M3x35 that clamps the idler to the rail is 1 mm further forward than stock, at y −94.3. Its slot nut moves with it.
* **Idler relief pocket.** The idler tails have a pocket where the deeper XY joint parks at the front of its travel. The pocket goes right through the tail, so the part prints without a floating ledge. This is intentional.

## Tophat

* **Cam pins.** Thread the M5x10 cam pins into the front tophat post bottoms and leave 6.4 mm, head included, standing proud. The idler cam locks close over the pin heads with a 6 mm hex key.
* **Hinge pins.** The rear tophat hinge pins are M3x16 (stock: M3x12). The knuckles are 5 mm further apart, so a 12 mm pin would stop short of the inner knuckle.

## XY joints and X beam

![right XY joint](../renders/explode_xy_joint_right.png)

* **Beam seat.** The 2020 beam is 5 mm deeper than the 1515, so the lower block has a 5 mm pocket where the beam sits.
  * Print the block upside down, as stock, with **support on the build plate only**. The only area that needs it is the pocket floor, 5 mm above the bed. This is the one part in the set that needs support.
  * Side cheeks would have turned the floor into a bridge, but the rear cheek hits the drive frame at full Y travel, so the design has none.
  * Clean the support off the seat so the beam sits flat.
* **Beam screw.**
  * Slide an M3 hex nut into the beam's bottom slot.
  * Clamp from below with an M3x8 BHCS (stock: M3x6) through the counterbore in the lower block.
* **Bearing stacks** are as stock: 2.5 mm further out and 5 mm further forward with the joint.

## Y and X rails

* **M2 nut strips.** Use the printed `M2_Nut_Strip_2020` in the top side rail slot instead of the stock M2 nut adapters. Push in the M2 nuts, then slide the strip into the slot under the rail.
* **Toolhead screw.** The X carriage body is 2.5 mm deeper, so the M3x16 that holds the carriage to its support is now an M3x18. An M3x20 would touch the extruder's 50-tooth gear, so do not go longer.

## Z axis and bed

![bed rear right](../renders/explode_bed_rear_right.png)

* **Z motor mount.**
  * Two M3 slot bolts go up into the rear bottom rail. That rail is now 2020, at y 63–83.
  * The three motor screws stay where they are on the motor.
  * The mount is stretched only outside the motor's footprint.
* **Bed frame.**
  * Join each 95 mm 2020 arm to the 100 mm rear member with an M5x10 blind joint. The head goes in the rear member's front slot.
  * Fix the bed front with M5x12 BHCS into the arms' front taps.
* **Drag-chain tab.** The tab on the right rear bed mount and its spacer keep the stock hole heights. The chain does not move in Z.
* **Trims.** The rear-left bed mount and the bed front are trimmed so the bed clears the front bottom rail and the Z endstop mount at Z max. The trims have a 45° underside so they print flat-side down.

## Feet and skirts

![front-left foot](../renders/explode_foot_front_left.png)

* **Feet.** Each foot bolts to its post with an M5x45 BHCS into the post's tapped bottom.
  * The accent's corner M2 self-tapper is 2 mm further out in X and Y than stock: 6 mm from the post axis instead of 4 mm. In its stock spot, the M5 head's counterbore would cut into its hole.
  * The other M2 holes keep their stock round shape.
* **Deck panel.** Slide two `Deck_Panel_Slot_Insert_2020` channels onto each edge of the 3 mm deck panel, so it sits snugly in the 6.2 mm slot.

## Display

* **Display assembly.** The faceplate, PCB, knob and their screws move as one unit with the front skirt (5 mm forward), so they are stock parts.
* **Display mounts.** The two printed mounts are 2.5 mm deeper at the back, so their M3 bolt lands on the centre of the 2020 bottom rail's slot. Each mount is its own STL (`Display_Mounts_2020_left` and `_right`), printed rear face down like the official files.

## Printing

* **Orientation.** STLs are exported in the official Voron orientation wherever the stock part matched an official STL: 55 files, plus the two display mounts. The rest are exported largest flat face down. Those are:
  * the side-skirt halves, logo insert, door handle and spool holder;
  * the drag-chain and strain-relief spacers;
  * the thumb nuts, which are symmetric, so the official match was ambiguous;
  * the new M2 nut strip, deck insert and fit-test pieces.
* **Slicing check.** Every STL was sliced with OrcaSlicer in strict mode using Voron settings: 0.2 mm layers, 4 walls, 5 top and bottom layers, 40% infill, ABS. Supports were off, except build-plate support for the two XY Joint Lowers. See `slicing_report.json` and the README.
* **Print time.** The whole set takes about 64 h and 713 g of ABS at these settings, counting every copy.
* **Strength-critical parts.** Print the drive frames, idlers, XY joints and bed mounts at the stock Voron settings.
