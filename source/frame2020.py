"""Parametric 2020 frame for the Voron 0.2 R1 conversion (CadQuery).

Coordinates match the stock V0.2 R1 master assembly. Interior faces of the stock 1515
frame are kept, so every perimeter extrusion grows 5 mm outward; slot centerlines move
2.5 mm outward. The bottom rails keep their stock centreline (deck panel height); the top
side rails keep their stock TOP face so the A/B drives, idlers, belts, gantry and toolhead stay
at stock height (the Y rails drop 2.5 mm onto the new slot centreline).
"""
import cadquery as cq

import os
# --- profile: profile.json (B-type 6 mm slot, e.g. Misumi HFS5-2020 / generic 2020) ---
import json as _json
PROFILE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json")
P = _json.load(open(PROFILE_FILE))
W = P["W"]
SLOT = P["slot"]          # slot opening
LIP = P["lip"]            # lip thickness
CAV_W = P["cav_w"]        # T-cavity width
CAV_D = P["cav_d"]        # face to cavity floor (core face)
CAV_FLOOR = P["cav_floor"]                        # cavity floor width at the core
CAV_V = CAV_D - LIP - (CAV_W - CAV_FLOOR) / 2     # straight-walled depth under the lips before the 45 deg webs
CORE = P["core"]          # centre core square
BORE = P["bore"]          # centre bore (tap M5)
FIT = P.get("fit_clearance", 0.2)                # printed part in the slot: clearance per side


def check_profile():
    """Hardware that must fit this profile; raises if it does not."""
    errs = []
    if BORE > 4.5:
        errs.append(f"bore {BORE} mm is too large to tap M5 (needs about 4.2)")
    if 9.5 + 0.3 > CAV_W:
        errs.append(f"M5 button head (d9.5) does not fit the {CAV_W} mm cavity (blind joints)")
    if 2.75 > CAV_D - LIP:
        errs.append(f"M5 button head (2.75 tall) does not fit under the lip: {CAV_D - LIP:.2f} mm")
    if SLOT < 5.5 + 0.2:
        errs.append(f"slot {SLOT} mm: M5 shank/printed tabs need >= 5.7")
    if CAV_V < 0.5:
        errs.append(f"cavity has no straight wall under the lip ({CAV_V:.2f} mm): check cav_floor")
    if errs:
        raise ValueError("profile.json: " + "; ".join(errs))
    return True

# --- layout (mm) ---
IN = 100.0          # interior half-span: inner faces of perimeter extrusions
OUT = IN + W        # 120: outer half-span
Z_BOT_C = 56.7      # bottom rail centreline (stock)
Z_TOP_C = 239.2     # top side rail centreline (stock top face 249.2 kept; Y rails follow)
Z_POST0 = Z_BOT_C - W / 2          # 46.7
Z_POST1 = Z_TOP_C + W / 2          # 249.2 (stock)
DRIVE_LAYER = 33.0                 # stock A/B drive + idler block height under the top side rails
Z_UPPER0 = Z_POST1 + DRIVE_LAYER   # 282.2 (stock)
TOPHAT_GAP = 0.35                  # cam-lock gap between frame and tophat (stock)
TOPHAT_H = 85.0                    # tophat post length (stock 80 + 5)
SPAN = 2 * IN                      # 200: every horizontal member


def profile_2020():
    s = cq.Sketch().rect(W, W)
    for ang in (0, 90, 180, 270):
        y0, y1, y2 = W / 2 - LIP, W / 2 - LIP - CAV_V, W / 2 - CAV_D
        cav = [(-CAV_W / 2, y0 + 0.01), (CAV_W / 2, y0 + 0.01), (CAV_W / 2, y1), (CAV_FLOOR / 2, y2),
               (-CAV_FLOOR / 2, y2), (-CAV_W / 2, y1)]
        slot = (cq.Sketch()
                .push([(0, W / 2 - LIP / 2)]).rect(SLOT, LIP + 0.01)
                .reset()
                .polygon(cav + [cav[0]], mode="a")
                .reset())
        s = s.face(slot.moved(cq.Location((0, 0, 0), (0, 0, 1), ang)), mode="s")
    s = s.push([(0, 0)]).circle(BORE / 2, mode="s").reset()
    return s


def extrusion(length):
    """2020 bar along +Z from origin, centred on XY."""
    return cq.Workplane("XY").placeSketch(profile_2020()).extrude(length)


def bar(axis, length, cx, cy, cz):
    """Bar centred at (cx,cy,cz) running along axis 'x'|'y'|'z'."""
    b = extrusion(length).translate((0, 0, -length / 2))
    if axis == "x":
        b = b.rotate((0, 0, 0), (0, 1, 0), 90)
    elif axis == "y":
        b = b.rotate((0, 0, 0), (1, 0, 0), 90)
    return b.translate((cx, cy, cz))


# --- inner members (all 2020; replace the stock 1515 B/C rails, gantry beam and bed frame) ---
REAR_Y0 = 63.0                     # rear cross rails: front face kept (Y-rail ends / gantry Y max stop)
REAR_YC = REAR_Y0 + W / 2          # 73
ZPOST_XC = 34.5                    # Z posts keep the stock slot centre (Z rail centreline)
ZPOST_Y1 = REAR_Y0                 # Z posts sit on the rear rails' front face: y 43..63
ZPOST_YC = ZPOST_Y1 - W / 2        # 53
BEAM_YC, BEAM_ZC = 0.29, 261.2     # gantry beam y -9.71..10.29, z 251.2..271.2 (rear face + top kept)
BED_DY = -5.0                      # whole bed assembly shifts with the toolhead
G_YC, G_ZC = 14.0 + BED_DY, 193.3  # bed rear member: y 4..24 (stock coords), z 183.3..203.3
F_XC, F_Y0, F_Y1 = 25.0, -91.0 + BED_DY, 4.0 + BED_DY   # bed arms x 15..35, front end kept


def frame_members():
    """[(name, length, workplane)] for every 2020 member."""
    c = IN + W / 2  # 110: perimeter centreline
    post_len = Z_POST1 - Z_POST0
    m = []
    m.append(("Rear bottom", SPAN, bar("x", SPAN, 0, REAR_YC, Z_BOT_C)))
    m.append(("Rear top", SPAN, bar("x", SPAN, 0, REAR_YC, Z_TOP_C)))
    for sx, nm in ((1, "R"), (-1, "L")):
        m.append((f"Z post {nm}", post_len, bar("z", post_len, sx * ZPOST_XC, ZPOST_YC, (Z_POST0 + Z_POST1) / 2)))
    for sx, sy, nm in ((1, 1, "RR"), (-1, 1, "RL"), (1, -1, "FR"), (-1, -1, "FL")):
        m.append((f"Post {nm}", post_len, bar("z", post_len, sx * c, sy * c, (Z_POST0 + Z_POST1) / 2)))
    for sx, nm in ((1, "R"), (-1, "L")):
        m.append((f"Side bottom {nm}", SPAN, bar("y", SPAN, sx * c, 0, Z_BOT_C)))
        m.append((f"Side top {nm}", SPAN, bar("y", SPAN, sx * c, 0, Z_TOP_C)))
        m.append((f"Side upper {nm}", SPAN, bar("y", SPAN, sx * c, 0, Z_UPPER0 + W / 2)))
    m.append(("Front bottom", SPAN, bar("x", SPAN, 0, -c, Z_BOT_C)))
    return m


def gantry_members():
    return [("X beam", SPAN, bar("x", SPAN, 0, BEAM_YC, BEAM_ZC))]


def bed_members():
    lf = F_Y1 - F_Y0
    m = [("Bed rear", 100.0, bar("x", 100.0, 0, G_YC, G_ZC))]
    for sx, nm in ((1, "R"), (-1, "L")):
        m.append((f"Bed arm {nm}", lf, bar("y", lf, sx * F_XC, (F_Y0 + F_Y1) / 2, G_ZC)))
    return m


def tophat_members():
    c = IN + W / 2
    z0 = Z_UPPER0 + W + TOPHAT_GAP
    m = []
    for sx, sy, nm in ((1, 1, "RR"), (-1, 1, "RL"), (1, -1, "FR"), (-1, -1, "FL")):
        m.append((f"Tophat post {nm}", TOPHAT_H, bar("z", TOPHAT_H, sx * c, sy * c, z0 + TOPHAT_H / 2)))
    zr = z0 + TOPHAT_H - W / 2
    for sx, nm in ((1, "R"), (-1, "L")):
        m.append((f"Tophat side {nm}", SPAN, bar("y", SPAN, sx * c, 0, zr)))
    for sy, nm in ((1, "rear"), (-1, "front")):
        m.append((f"Tophat {nm}", SPAN, bar("x", SPAN, 0, sy * c, zr)))
    return m


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "frame2020.step"
    asm = cq.Assembly()
    allm = frame_members() + tophat_members() + gantry_members() + bed_members()
    for nm, L, wp in allm:
        asm.add(wp, name=nm, color=cq.Color(0.75, 0.75, 0.78))
    asm.save(out)
    for nm, L, _ in allm:
        print(f"{nm:22s} {L:6.1f}")
