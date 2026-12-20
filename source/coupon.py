"""Fit-test coupon for the 2020 conversion: print it (about 20 min) before the real parts.

One plate, three bodies:
  1. End cap: slides over the extrusion END like the feet. Its four slot keys test the slot width and
     position; the cup tests the 20 mm outer size; the centre hole + counterbore take the M5x10 button head
     that goes into the tapped end bore (as the foot bolts and blind joints do).
     The tall wall has an M3 hole on a slot centreline: bolt it to the side slot with an M3 T-nut.
     Two ears test your printer on the stock heat-set insert hole (d4.75) and an M3 hex nut trap.
  2. 25 mm of the M2 nut strip that holds the MGN7 rails (slides into the slot, one M2 nut).
  3. 25 mm of the deck panel slot insert (slides into the slot opening with the 3 mm deck panel).
All sizes come from profile.json and the same code that builds the real parts.

usage: python -I coupon.py OUTDIR
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
import frame2020 as F
import newparts as N
from vlib import write_stl

WALL = 2.4
FLOOR = 5.0
CUP = 8.0                       # depth of the cup over the extrusion end
CLR = 0.15                      # per side, extrusion in the cup
KEY_D = min(1.5, F.LIP - 0.2)   # key depth into the slot (stays inside the lip)
KEY_W = F.SLOT - 2 * F.FIT      # 5.8 for a 6.2 slot
TALL = 26.0                     # the T-nut wall


def end_cap():
    a = F.W / 2 + CLR                      # inner half-size 10.15
    o = a + WALL                           # outer half-size
    body = cq.Workplane("XY").rect(2 * o, 2 * o).extrude(FLOOR + CUP)
    body = body.cut(cq.Workplane("XY").workplane(offset=FLOOR).rect(2 * a, 2 * a).extrude(CUP + 1))
    # the T-nut wall (+y side) runs higher
    body = body.union(cq.Workplane("XY").center(0, a + WALL / 2).rect(2 * o, WALL).extrude(FLOOR + TALL))
    # slot keys on the four inner walls, CUP-1 long, chamfered lead-in at the top
    for ang in (0, 90, 180, 270):
        key = (cq.Workplane("XY").workplane(offset=FLOOR)
               .center(0, a - KEY_D / 2).rect(KEY_W, KEY_D).extrude(CUP - 1.0 if ang != 0 else TALL - 1.0)
               .faces(">Z").edges(">Y or <Y").chamfer(min(0.6, KEY_D * 0.4)))
        body = body.union(key.rotate((0, 0, 0), (0, 0, 1), ang))
    # M5 end screw: clearance through the floor, button-head counterbore from below
    body = body.cut(cq.Workplane("XY").circle(2.75).extrude(FLOOR + 1))
    body = body.cut(cq.Workplane("XY").circle(5.1).extrude(2.9))
    # M3 T-nut hole in the tall wall, on the slot centreline, 8 mm above the cup
    zt = FLOOR + CUP + 8.0
    body = body.cut(cq.Workplane("XZ").workplane(offset=-(a - KEY_D - 1)).center(0, zt).circle(1.7).extrude(-(WALL + KEY_D + 3)))
    # ears: heat-set insert hole (stock r 2.375) and M3 hex nut trap (5.7 AF) + M3 clearance
    ear_l = cq.Workplane("XY").center(-(o + 6.0), 0).rect(12.0, 12.0).extrude(7.0)
    ear_l = ear_l.cut(cq.Workplane("XY").workplane(offset=7.0 - 5.5).center(-(o + 6.0), 0).circle(2.375).extrude(6))
    ear_r = cq.Workplane("XY").center(o + 6.0, 0).rect(12.0, 12.0).extrude(7.0)
    ear_r = ear_r.cut(cq.Workplane("XY").center(o + 6.0, 0).circle(1.7).extrude(8))
    ear_r = ear_r.cut(cq.Workplane("XY").center(o + 6.0, 0).polygon(6, 5.7 / math.cos(math.pi / 6)).extrude(2.6))
    body = body.union(ear_l).union(ear_r)
    return body


def plate():
    cap = end_cap()
    o = F.W / 2 + CLR + WALL
    # nut strip: local x = depth into the slot (face at 0), y along, z across -> lay it on its back (x=4 face down)
    strip = N.m2_nut_strip(25.0, [12.5], 0.0)
    strip = strip.rotate((0, 0, 0), (0, 1, 0), 90).translate((0, 0, 0))
    bb = strip.val().BoundingBox()
    strip = strip.translate((-bb.xmin - 12.5, o + 6.0 - bb.ymin, -bb.zmin))
    deck = N.deck_slot_insert(25.0).rotate((0, 0, 0), (0, 1, 0), 90)
    bb = deck.val().BoundingBox()
    deck = deck.translate((-bb.xmin + 2.5, o + 6.0 - bb.ymin, -bb.zmin))
    return cap, strip, deck


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    F.check_profile()
    cap, strip, deck = plate()
    os.makedirs(os.path.join(out, "STLs"), exist_ok=True)
    os.makedirs(os.path.join(out, "STEP_parts"), exist_ok=True)
    allp = cq.Assembly()
    for nm, wp in (("Fit_Test_End_Cap_2020", cap), ("Fit_Test_Nut_Strip_25mm_2020", strip), ("Fit_Test_Deck_Insert_25mm_2020", deck)):
        s = wp.val().wrapped
        ok, how = write_stl(s, os.path.join(out, "STLs", f"{nm}.stl"))
        cq.exporters.export(wp, os.path.join(out, "STEP_parts", f"{nm}.step"))
        bb = wp.val().BoundingBox()
        print(f"{nm}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, watertight={ok} ({how}), vol={wp.val().Volume():.0f} mm3")


if __name__ == "__main__":
    main()
