"""New parametric parts for the 2020 conversion (CadQuery)."""
import math
import cadquery as cq
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame2020 as F

# ---------------------------------------------------------------- M2 nut strip for MGN7 rails on 2020
def m2_nut_strip(length, hole_ys, y0):
    """Strip that sits in a 2020 6 mm slot behind the lips and holds M2 nuts for an MGN7 rail.
    Built in local coords: x = depth into the slot from the extrusion face (0 = face), y along the slot,
    z across the slot (0 = slot centre). Returned positioned with face at x=0, y from y0."""
    # follows the cavity (11 wide for 1.6 mm under the lips, then the 45 deg webs) with 0.2-0.3 mm clearance
    hs, hc = F.SLOT / 2 - F.FIT, F.CAV_W / 2 - F.FIT       # 2.9, 5.3 for the stock profile
    xs = F.LIP + F.CAV_V - 0.1 + 0.0                          # end of the straight wall (minus clearance)
    dep = 4.0
    sec = [(0.05, -hs), (F.LIP, -hs), (F.LIP, -hc), (xs, -hc), (dep, -(hc - (dep - xs))), (dep, hc - (dep - xs)),
           (xs, hc), (F.LIP, hc), (F.LIP, hs), (0.05, hs)]
    s = cq.Workplane("XZ").polyline(sec).close().extrude(-length)  # XZ normal is -Y: extrude(-L) runs +Y
    for hy in hole_ys:
        yy = hy - y0
        s = s.cut(cq.Workplane("YZ").center(yy, 0).circle(1.2).extrude(6).translate((-0.5, 0, 0)))
        nut = (cq.Workplane("YZ").center(yy, 0).polygon(6, 4.0 / math.cos(math.pi / 6) + 0.25)
               .extrude(2.25).translate((1.85, 0, 0)))
        s = s.cut(nut)
    return s


# ---------------------------------------------------------------- idler cam lock for M5 tophat screws
CAM_R = 8.0
CAM_L = 17.0


def idler_cam_lock(head_off=5.3, lock_deg=100, pull=0.6, steps=21):
    """Eccentric-free rotary cam lock (axis = local +Y, front face at y=0, back at y=CAM_L).
    The tophat's M5 button head (d9.5 x 2.75) enters through a radial slot at the top (angle 0); turning the
    cam through `lock_deg` drags the head along a chamber whose radius shrinks by `pull`, pulling the tophat
    down. A 6 mm hex socket in the front face turns it; a d10 x 3.2 recess in the back clears the
    rail-end M5 button head sitting on the cam axis. Head centre plane: y = CAM_L - 7.0."""
    yh = CAM_L - 7.0
    body = cq.Workplane("XZ").circle(CAM_R).extrude(-CAM_L)  # along +Y from 0 to CAM_L
    body = body.cut(cq.Workplane("XY").box(40, 40, 10).translate((0, CAM_L / 2, -CAM_R - 5 + 1.8)))  # print flat
    hexs = cq.Workplane("XZ").polygon(6, 6.0 / math.cos(math.pi / 6) + 0.2).extrude(-5.0)
    body = body.cut(hexs)
    rear = cq.Workplane("XZ").workplane(offset=-CAM_L).circle(5.1).extrude(3.2)
    body = body.cut(rear)
    void = None
    for k in range(steps):
        a = math.radians(lock_deg * k / (steps - 1))
        r = head_off - pull * k / (steps - 1)
        head = (cq.Workplane("XY").circle(5.0).extrude(3.3).translate((0, yh, -1.65))
                .translate((0, 0, r)))
        shank = cq.Workplane("XY").circle(2.75).extrude(CAM_R + 2).translate((0, yh, r))
        piece = head.union(shank).rotate((0, 0, 0), (0, 1, 0), -math.degrees(a))
        void = piece if void is None else void.union(piece)
    return body.cut(void)


# ---------------------------------------------------------------- M5 button head screw (ISO 7380), cosmetic
def bhcs_m5(length):
    head = cq.Workplane("XY").circle(4.75).extrude(2.75).edges(">Z").fillet(1.2)
    head = head.cut(cq.Workplane("XY").workplane(offset=2.75 - 1.8).polygon(6, 3.0 / math.cos(math.pi / 6)).extrude(2))
    shank = cq.Workplane("XY").circle(2.5).extrude(-length)
    return head.union(shank)  # head seat at z=0, shank toward -Z


def bhcs_m3(length):
    head = cq.Workplane("XY").circle(2.85).extrude(1.65).edges(">Z").fillet(0.8)
    shank = cq.Workplane("XY").circle(1.5).extrude(-length)
    return head.union(shank)


# ---------------------------------------------------------------- deck panel slot shim (3 mm panel in 6 mm slot)
def deck_slot_insert(length=100.0):
    """U-channel that slides into a 2020 slot opening together with the 3 mm deck panel edge, so the panel
    is held centred in the 6.2 mm slot instead of rattling. Local: x into slot (0 = extrusion face),
    y along the slot, z across the slot. Print on its back (x=4.6 face down)."""
    h = F.SLOT / 2 - 0.1                                      # 3.0 for a 6.2 mm slot
    sec = [(0.0, -h), (4.6, -h), (4.6, h), (0.0, h), (0.0, 1.6), (4.2, 1.6), (4.2, -1.6), (0.0, -1.6)]
    s = cq.Workplane("XZ").polyline(sec).close().extrude(-length)
    return s.edges("|Y").edges("<X").chamfer(0.3)
