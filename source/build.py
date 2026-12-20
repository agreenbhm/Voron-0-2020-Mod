"""Build the 2020-frame Voron 0.2 R1: classify every part of the stock assembly, transform it, cache to work/out.

usage: python -I build.py [--only SUBSTR] [--jobs N] [--force]
"""
import sys, os, json, math, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import warp as W
import cadquery as cq

OUT = os.path.join(ROOT, "work", "out")
os.makedirs(OUT, exist_ok=True)

DRIVE_OPS = W.X_OPS + W.Y_FRONT_OPS + W.drive_y_ops() + W.Z_OPS   # motors and rear corner idlers +5 in y
NO_MID = [o for o in W.ALL_OPS if not (o[0] == 2 and o[2] < 0)]
FEET_OPS = W.all_ops(99.9)                 # feet + bottom panel (see plan)
FOOT_OPS = W.all_ops(97.0)                 # skirts: walls hugging the post inner face follow the post
# rear-right feet do not touch the rear rail: the corner-post band alone maps them (no region split)
POST_ONLY_OPS = W.X_OPS + W.Y_FRONT_OPS + [(1, 107.5 + W.OFF, 2.5, +1), (1, 107.5 - W.OFF, 2.5, +1)] + W.Z_OPS
HW_WORDS = ("Hardware", "BHCS", "SHCS", "FHCS", "Hexnut", "Hex Nut", "Threaded Insert", "Washer", "Magnet", "F623", "f623",
            "Nema", "Pulley", "Grub", "Spring", "Mains Inlet:", "PCB", "Bearing", "Self Tap", "Needle",
            "Thumb Nut", "Banana", "Stepper", "Fan:", "Fan (", "Sequin", "Revo", "PTFE", "ADXL345 -", "Microswitch")
BLIND_M5 = {f"M3x8 BHCS (2):{n}" for n in (3, 4, 5, 6, 8, 9, 10, 11, 12, 13)}
REAR_BLIND = {"M3x8 BHCS (2):2", "M3x8 BHCS (2):7", "M3x8 BHCS (2):14", "M3x8 BHCS (2):15"}   # B rails into side rails

# ---- Z tower: C posts 2020 at x +-(24.5..44.5), y 43..63 (stock 1515 x +-(27..42), y 48..63)
ENDSTOP_OPS = [(0, -38.63, 2.5, -1), (0, -30.37, 2.5, +1), (1, 51.37, 2.5, -1), (1, 59.63, 2.5, -1)]
ZRAIL_MOVE = (0.0, -5.0, 0.0)
# ---- bed (stock coords, applied before the whole bed moves BED_DY in y)
BED_DY = -5.0
BED_G_Y = [(1, 12.37, 2.5, -1), (1, 20.63, 2.5, -1)]       # rear member grows forward (rear face kept)
BED_Z = [(2, 186.0, 2.5, -1)]                              # members grow 2.5 down (and 2.5 up, free face)
BED_F_X = [(0, 18.37, 2.5, +1), (0, 26.63, 2.5, +1), (0, -18.37, 2.5, -1), (0, -26.63, 2.5, -1)]  # arms grow outward
BED_REAR_OPS = BED_G_Y + BED_Z
BED_FRONT_OPS = BED_F_X + BED_Z
TAB_REGION = (50.0, 41.0, -BIG, 95.0, 80.0, BIG)          # drag-chain tab of the right rear bed mount
# the bed's z plane (186) runs through the tab's lower insert/screw (z 184.5..190): in the tab (warp coords,
# after the tab's own x/y inserts) and in the drag-chain spacer it sits at 183.5 instead, below both holes,
# so the tab holes keep their height like the chain itself
TAB_Z_BOX = (53.0, 41.0, -BIG, BIG, BIG, BIG)
TAB_Z = 183.5
BED_REAR_TAB_OPS = BED_G_Y + [(2, 186.0, 2.5, -1, ("out", TAB_Z_BOX)), (2, TAB_Z, 2.5, -1, ("in", TAB_Z_BOX))]
CHAIN_MOVE = (2.5, -2.5, 0.0)                              # absolute: chain follows C:4's side slot
T8_OPS = [(1, 40.0, 5.0, +1)]                              # nut stays on the static leadscrew
FRONT_SEAT = -97.3                                         # bed front: M5 head seat (stock-bed y)
# ---- display: faceplate, PCB, knob and screws move as one rigid group with the front skirt (y -5); only the
# mount's two frame-bolt pads change: they grow 2.5 mm at the back and their bolt hole/counterbore/slot key
# move 2.5 mm back in the part, onto the new bottom-rail slot centreline (a plain y-stretch kinked the
# mount's angled screw bosses and misaligned the display's M2 self-tappers)
DISPLAY_OPS = [(1, 500.0, 5.0, -1)]
# the whole rear wall grows (its section is prismatic at y -104 from z 10 to 49.2), so the rear face stays one
# flat face: the mount prints rear-face-down like the official STL
DISPLAY_MOUNT_OPS = [(1, -104.0, 2.5, +1)] + DISPLAY_OPS
DISPLAY_BOLT_X, DISPLAY_BOLT_Y = 26.225, -107.475          # stock M3 bolt centre in the mount pads
# ---- Z motor mount: the stepper only drops 2.5 (z); the mount's rear motor screw (x 0, y 74.7) must not take
# the rear-rail y stretch (its hole would leave the motor), the slot bolts under the rail (x +-19) must
ZM_KEEP = ("out", (-12.5, -W.BIG, -W.BIG, 12.5, W.BIG, W.BIG))
Z_MOTOR_OPS = (W.X_OPS + W.Y_FRONT_OPS + [(1, 70.5 + W.OFF, W.D, +1, ZM_KEEP), (1, 70.5 - W.OFF, W.D, +1, ZM_KEEP)]
               + W.Z_OPS)


def remap_planes(ops, old=111.63, new=114.0):
    """Feet: the post-band plane at 111.63 runs through the M2 self-tapper holes at 111.5; put it at 114 (the
    holes then move rigidly with the post slot, +2.5, instead of being stretched into slots)."""
    out = []
    for o in ops:
        if o[0] in (0, 1) and abs(abs(o[1]) - old) < 0.01:
            o = (o[0], math.copysign(new, o[1])) + tuple(o[2:])
        out.append(o)
    return out


def is_hw(path):
    leaf = path.split("/")[-1]
    return any(w in path for w in ("/Hardware", "Hardware (")) or any(w in leaf for w in HW_WORDS)


def bed_hw_ops(r):
    b = r["bbox"]
    cy = (b[1] + b[4]) / 2
    cx = abs(b[0] + b[3]) / 2
    if cy < -60:
        return BED_FRONT_OPS
    if 15.0 < cx < 30.0 and cy < 12.37 and b[2] > 184:      # arm-end joint into the rear member's front slot
        return BED_REAR_OPS + BED_F_X
    return BED_REAR_OPS


def plan(r):
    """-> (kind, params)"""
    p, leaf = r["path"], r["path"].split("/")[-1]
    b = r["bbox"]
    # ------------------------------------------------ frame
    if p.startswith("Frame:1/Extrusions") or p.startswith("Extrusion Tophat:1/Tophat Frame:1/Extrusions"):
        return ("drop", {})
    if p.startswith("Extrusion Tophat:1/Tophat Frame:1/Hardware"):
        return ("m5", {"ops": W.ALL_OPS, "len": 10})
    if "Cam Locks" in p:
        return ("tophat_cam_screw", {})
    if p.startswith("Frame:1/Hardware"):
        if "Z Endstop" in p:
            return ("hw", {"ops": ENDSTOP_OPS, "z_offset": 0})
        if leaf in BLIND_M5:
            return ("m5", {"ops": W.ALL_OPS, "len": 10})
        if leaf in REAR_BLIND:
            return ("m5", {"ops": W.ALL_OPS, "len": 10, "dy": 2.5})
        if 40.0 < b[1] and b[4] < 53.0:                    # Z-rail stop screws + nuts on the Z posts
            return ("move", {"vec": ZRAIL_MOVE})
        if 25 < abs(b[0] + b[3]) / 2 < 45 and 59 < b[1] and b[4] < 68.5:   # Z post -> rear rail joints
            return ("cjoint", {})
        return ("hw", {"ops": W.ALL_OPS})
    if p.startswith("Frame:1/Linear Rails:1/Y Axis"):
        return ("strip", {"axis": "y"}) if "M2 Hex Adapter" in p else ("move", {"vec": (0, 0, -2.5)})
    if p.startswith("Frame:1/Linear Rails:1/Z Axis"):
        return ("strip", {"axis": "z"}) if "M2 Hex Adapter" in p else ("move", {"vec": ZRAIL_MOVE})
    if "Cable Tie" in p:
        return ("move", {"vec": (0, 5.0, -2.5)})
    if p.startswith("Frame:1/Printed Parts (13):1/Z Endstop"):
        return ("warp", {"ops": ENDSTOP_OPS, "z_offset": 0})
    if p.startswith("Frame:1/Printed Parts (13):1/Z Rail Stops"):
        return ("move", {"vec": ZRAIL_MOVE})
    if p.startswith("Frame:1/Printed Parts (13):1/Y Rail Stops"):
        return ("warp", {"ops": W.ALL_OPS})
    if p.startswith("Frame:1/"):
        return ("keep", {})
    # ------------------------------------------------ gantry
    if p.startswith("Gantry:1/Belts"):
        return ("belt", {"which": "A" if "A Belt" in p else "B"})
    if p.startswith("Gantry:1/A/B Drives"):
        if "Motor Assembly" in p:
            return ("move", {"vec": (0, 5.0, 0)})
        if is_hw(p):
            return ("hw_layer", {"ops": DRIVE_OPS})
        return ("warp", {"ops": DRIVE_OPS})
    if p.startswith("Gantry:1/Idlers"):
        if "Idler Cam Lock" in leaf:
            return ("cam", {"side": 1 if "A Idler" in p else -1})
        if is_hw(p):
            return ("hw_layer", {"ops": W.ALL_OPS})
        return ("warp", {"ops": W.ALL_OPS})
    if "XY Joint" in p:
        return ("xy", {})
    if p.startswith("Gantry:1/X Axis:1/Extrusions"):
        return ("drop", {})
    if p.startswith("Gantry:1/X Axis:1/Linear Rail"):
        if "M2 Hex Adapter" in p:
            return ("strip", {"axis": "x"})
        if "MGN7H Carriage" in p:
            return ("move", {"vec": (0, -2.5, 0)})
        return ("move", {"vec": (0, -2.5, 0)})
    if p.startswith("Gantry:1/Mini Stealthburner"):
        if "X Carriage Body" in leaf:
            return ("warp", {"ops": [(1, -5.4, 2.5, -1)], "z_offset": 0, "post": (0, -2.5, 0)})
        if "Strain Relief Spacer" in leaf:
            return ("warp", {"ops": [(1, 2.0, 2.5, -1)], "z_offset": 0, "post": (0, -2.5, 0)})
        if b[1] > -6.0:
            return ("move", {"vec": (0, -2.5, 0)})
        if "M3x16" in leaf and b[4] > 0:                    # head in the carriage body (rear), tip in the front
            return ("move", {"vec": (0, -2.5, 0), "m3x18": True})
        return ("move", {"vec": (0, -5.0, 0)})
    if p.startswith("Gantry:1"):
        return ("keep", {})
    # ------------------------------------------------ Z axis
    if p.startswith("Z Axis:1/Bed Assembly"):
        if "/Extrusions" in p:
            return ("drop", {})
        if "IGUS Drag Chain" in p:
            return ("move", {"vec": CHAIN_MOVE if "040-07-12" in leaf else (CHAIN_MOVE[0] + 0.1,) + CHAIN_MOVE[1:]})
        if r["i"] in (455, 464):                             # chain fixed bracket screws into C:4 side slot
            return ("chain_screw", {})
        if r["i"] in (490, 504):
            return ("move", {"vec": (2.9, -2.5, 0)})
        if "Drag Chain Spacer" in leaf:
            return ("bed", {"ops": [(2, TAB_Z, 2.5, -1)], "pre": (2.5, 2.5, 0)})
        if r["i"] in (454, 462, 512, 514):
            return ("bed", {"ops": [], "pre": (2.5, 2.5, 0)})
        if r["i"] in (481, 484):                             # arm -> rear member joint: 2020 M5 blind joint
            return ("bed_blind", {})
        if r["i"] in (501, 505):                             # its 1515 nuts are not needed
            return ("drop", {})
        if r["i"] in (476, 477):                             # bed front -> arm end: M5 into the 2020 end tap
            return ("bed_front_m5", {})
        if "Rear Bed Mount" in leaf:
            prm = {"ops": BED_REAR_TAB_OPS if "Right" in leaf else BED_REAR_OPS, "tab": "Right" in leaf, "cut_arms": True}
            if "Left" in leaf:      # bed at Z max: clear the Z endstop mount top by the stock margin
                # (y z) profile swept along x: the lip over the trimmed step gets a 45 deg underside so it prints
                # bottom-down (a flat 5 mm ledge is a floating cantilever)
                prm["trim_yz"] = [(-49.5, -19.5, [(29.5, 150.0), (29.5, 182.5), (60.0, 213.0), (60.0, 150.0)])]
            return ("bed", prm)
        if "Stealth Bed Front" in leaf:
            # bed at Z max: the lip below the 2020 arms must clear the front bottom rail (top 66.7)
            # (the lip in front of the trim gets a 45 deg underside so the part prints bottom-down without a
            # floating cantilever; the stock part has a smaller chamfer there)
            return ("bed", {"ops": BED_FRONT_OPS, "front_m5": True,
                            "trim_yz": [(-60.0, 60.0, [(-112.0, 150.0), (-112.0, 195.8), (-99.5, 183.3), (-99.5, 150.0)])]})
        if "T8 Nut Block" in leaf:
            return ("bed", {"ops": T8_OPS})
        if "Thumb Nut" in leaf:
            return ("bed_hw", {"ops": BED_REAR_OPS if b[1] > -60 else BED_FRONT_OPS})
        if "/Build Plate" in p:
            return ("move", {"vec": (0, BED_DY, 0)})
        if is_hw(p):
            if b[1] > 40 and b[2] > 195 and abs(b[0] + b[3]) / 2 < 15:   # T8 nut + its screws ride the T8 block
                return ("bed_hw", {"ops": T8_OPS})
            return ("bed_hw", {"ops": bed_hw_ops(r)})
        return ("move", {"vec": (0, BED_DY, 0)})
    if p.startswith("Z Axis:1/Z Motor Assembly"):
        if "Z Motor Mount" in leaf:
            return ("warp", {"ops": Z_MOTOR_OPS, "clear": ["154"]})
        if "Stepper" in leaf or r["i"] in (544, 545, 547):    # stepper and its three mount screws
            return ("move", {"vec": (0, 0, -2.5)})
        return ("hw", {"ops": W.ALL_OPS})
    # ------------------------------------------------ electronics / panels / skirts
    if p.startswith("Electronics:1/Electronics Fan"):
        return ("hw", {"ops": W.ALL_OPS}) if is_hw(p) else ("warp", {"ops": W.ALL_OPS, "clear": ["Rear bottom"]})
    if p.startswith(("Electronics:1", "Banana", "Tools")):
        return ("keep", {})
    if p.startswith("Panels & Clips:1/Opaque Panels:1/Deck Panel"):
        return ("deck", {})
    if p.startswith("Panels & Clips:1/Opaque Panels:1/Mid Panel"):
        return ("midpanel_hw", {}) if is_hw(p) else ("midpanel", {})
    if "Spool Holder" in p:
        return ("hw", {"ops": NO_MID}) if is_hw(p) else ("warp", {"ops": NO_MID})
    if p.startswith("Filament Spool"):
        return ("move", {"vec": (2.5, 5.0, 2.5)})
    if "Mains Inlet:1" in leaf or leaf.startswith("Mains Inlet:"):
        return ("move_pt", {"pt": (-67.4, 115.5, 28.7), "ops": W.ALL_OPS})
    if "Hinge Hardware" in p:
        return ("warp", {"ops": W.ALL_OPS})
    if p.startswith("Skirts:1/Display:1"):
        if "M3x6 BHCS" in leaf or "M3 Hexnut" in leaf:          # mount -> bottom rail: follow the slot
            return ("hw", {"ops": W.ALL_OPS})
        if is_hw(p):
            return ("hw", {"ops": DISPLAY_OPS})
        if "Display Mounts" in leaf:
            return ("warp", {"ops": DISPLAY_MOUNT_OPS, "display_mount": True, "clear": ["642"]})   # pad fill vs faceplate
        return ("warp", {"ops": DISPLAY_OPS})
    if p.startswith("Skirts:1") or "Opaque Panels:1/Bottom Panel" in p:
        # feet and the bottom panel split at the post face (x 100): their insert bosses, screw holes and the
        # runout sensor pocket sit at x 95..100 and must move as one piece (+5 y) with their hardware.
        # Skirts split at x 97 so their walls hugging the post inner face follow the post.
        # (x 99.9, not 100: a split coincident with the foot's post-pocket face makes the boolean return nothing)
        rear = r["bbox"][4] > 60.0
        ops = FEET_OPS if rear and ("Foot" in p or "Bottom Panel" in p) and "Perimeter Skirts" not in p else FOOT_OPS
        if p.startswith("Skirts:1/Feet:1"):
            ops = remap_planes(ops)
        if is_hw(p):
            if "M3x40 BHCS" in leaf:
                return ("m5", {"ops": ops, "len": 45})
            return ("hw", {"ops": ops})
        return ("warp", {"ops": ops, "clear": ["Rear bottom"]} if "Mains Inlet Foot" in p else {"ops": ops})
    if p.startswith("Panels & Clips:1/Opaque Panels:1/Motor Panel:1/Hardware"):
        return ("hw_layer", {"ops": DRIVE_OPS})                # into the drive frame lowers: z kept, y +5
    if p.startswith(("Panels & Clips:1", "Extrusion Tophat:1")):
        if is_hw(p):
            if "M3x40 BHCS" in leaf:
                return ("m5", {"ops": W.ALL_OPS, "len": 45})
            return ("hw", {"ops": W.ALL_OPS})
        return ("warp", {"ops": W.ALL_OPS})
    return ("keep", {})


# ------------------------------------------------------------------ helpers
def centroid(s):
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, p)
    c = p.CentreOfMass()
    return np.array([c.X(), c.Y(), c.Z()])


def screw_axis(s):
    """(head_point, unit_dir head->tip, length incl head) from bbox + centroid."""
    b = bbox(s)
    d = b[3:] - b[:3]
    ax = int(np.argmax(d))
    c = centroid(s)
    lo, hi = b[ax], b[ax + 3]
    mid = (b[:3] + b[3:]) / 2
    head_hi = c[ax] > (lo + hi) / 2
    hp = mid.copy()
    hp[ax] = hi if head_hi else lo
    u = np.zeros(3)
    u[ax] = -1 if head_hi else 1
    return hp, u, d[ax]


def anchor(s, path):
    leaf = path.split("/")[-1]
    if any(k in leaf for k in ("BHCS", "SHCS", "FHCS", "Self Tap")):
        hp, u, L = screw_axis(s)
        return hp + u * 0.5  # just under the head top
    b = bbox(s)
    return (b[:3] + b[3:]) / 2


def mz(pt_old, ops, z_offset=W.Z_OFFSET):
    return np.array(W.warp_point(pt_old, ops, z_offset))


def make_screw(kind, length, head_pt, u):
    """CadQuery screw whose head top is at head_pt, axis toward u."""
    import newparts as N
    wp = (N.bhcs_m5 if kind == "m5" else N.bhcs_m3)(length)
    s = wp.val().wrapped
    hh = 2.75 if kind == "m5" else 1.65
    s = translate(s, (0, 0, -hh))  # head top at origin, shank toward -Z
    # rotate -Z onto u
    z = np.array([0, 0, -1.0])
    u = np.asarray(u, float)
    v = np.cross(z, u)
    if np.linalg.norm(v) > 1e-9:
        ang = math.degrees(math.acos(np.clip(np.dot(z, u), -1, 1)))
        s = rotate(s, (0, 0, 0), tuple(v / np.linalg.norm(v)), ang)
    elif np.dot(z, u) < 0:
        s = rotate(s, (0, 0, 0), (1, 0, 0), 180)
    return translate(s, tuple(head_pt))


# ------------------------------------------------------------------ per-kind processing
def process(i, kind, prm):
    I = index()
    r = I[i]
    p = r["path"]
    s = load(r)
    meta = {}
    if kind == "keep":
        out = s
    elif kind == "move":
        out = translate(s, prm["vec"])
        if prm.get("m3x18"):
            hp, u, L = screw_axis(s)
            out = make_screw("m3", 18, hp + np.array(prm["vec"]), u)
            meta["replaced"] = "M3x16 BHCS -> M3x18 BHCS (X carriage body is 2.5 mm deeper)"
    elif kind == "move_pt":
        a = np.array(prm["pt"])
        out = translate(s, tuple(mz(a, prm["ops"]) - a))
    elif kind == "warp":
        ss = solids(s)
        if len(ss) > 1:                                    # separate bodies (e.g. skirt halves): warp each on its own
            out = compound([W.warp(x, prm["ops"], prm.get("z_offset", W.Z_OFFSET)) for x in ss])
        else:
            out = W.warp(s, prm["ops"], prm.get("z_offset", W.Z_OFFSET))
        out = special_features(i, p, out)
        if prm.get("display_mount"):
            out = display_mount_bolts(out, s)
        if "Idlers:1/" in p and ("Idler Upper" in p or "Idler Lower" in p):
            out = gantry_relief(p, out)
        if p.startswith("Skirts:1/Feet:1"):
            out = redrill_inserts(r, s, out)
            out = pocket_hardware(r, out, ("Rubber Foot", "Microswitch"))
        for c in prm.get("clear", []):
            out = clearance_cut(out, c)
        out = drop_slivers(out)
        if prm.get("post"):
            out = translate(out, prm["post"])
    elif kind in ("hw", "hw_layer"):
        a = anchor(s, p)
        zo = prm.get("z_offset", W.Z_OFFSET)
        if kind == "hw_layer" and centroid(s)[2] < 249.2:
            t = mz(a, prm["ops"], zo) - a
            t[2] = 0.0
        else:
            t = mz(a, prm["ops"], zo) - a
        out = translate(s, tuple(t))
        out, meta = special_hw(i, p, s, out, t, meta)
    elif kind == "m5":
        hp, u, L = screw_axis(s)
        nh = mz(hp + u * 1.65, prm["ops"]) - u * 2.75  # keep the head seat, M5 head is taller
        nh[1] += prm.get("dy", 0.0)
        out = make_screw("m5", prm["len"], nh, u)
        meta["replaced"] = f"{p.split('/')[-1].split(':')[0]} -> M5x{prm['len']} BHCS"
    elif kind == "tophat_cam_screw":
        hp, u, L = screw_axis(s)  # head at bottom, pointing up
        x = 110.0 * np.sign(hp[0])
        out = make_screw("m5", 10, (x, -110.0, 296.125), (0, 0, 1))
        meta["replaced"] = "M3x8 BHCS -> M5x10 BHCS (tophat cam pin)"
    elif kind == "cjoint":
        # Z post -> rear rail: head in the post's rear slot, nut in the rail's front slot (both 2020 lips 1.8)
        b = bbox(s)
        dz = 0.0 if b[2] < 150 else -2.5
        if "Hexnut" in p or "Hex Nut" in p:
            out = translate(s, (0, 64.8 + 0.01 - b[1], dz))
        else:
            hp, u, L = screw_axis(s)
            out = translate(s, (0, (61.2 - 1.65) - hp[1], dz))
    elif kind == "chain_screw":
        hp, u, L = screw_axis(s)
        out = translate(s, CHAIN_MOVE)
    elif kind == "strip":
        out = make_strip(i, s, prm["axis"])
    elif kind == "cam":
        out = make_cam(prm["side"])
    elif kind == "belt":
        import belts
        out = belts.belt_new(prm["which"])
    elif kind == "xy":
        out = xy_joint(p, s)
        out = fix_shape(out)
        if "M3x6 BHCS" in p.split("/")[-1] and centroid(s)[2] > 250.0:
            meta["replaced"] = "M3x6 BHCS -> M3x8 BHCS (2020 gantry beam bottom slot)"
    elif kind == "bed":
        out = s
        if prm.get("pre"):
            out = translate(out, prm["pre"])
        if prm.get("tab"):
            out = W.insert_region(out, 1, 45.0, 2.5, +1, TAB_REGION)
            out = W.insert_region(out, 0, 52.0, 2.5, +1, TAB_REGION)
        out = W.warp(out, prm["ops"], 0) if prm["ops"] else out
        if prm.get("front_m5"):
            for sx in (1, -1):
                x = sx * 25.0
                out = cut(out, cyl((x, -101.5, 193.3), (0, 1, 0), 2.75, 11.0))          # M5 clearance
                out = cut(out, cyl((x, -101.5, 193.3), (0, 1, 0), 5.0, FRONT_SEAT + 101.5))  # head counterbore
            out = clean(out)
        if prm.get("cut_arms"):
            for sx in (1, -1):
                x0, x1 = sorted((sx * 14.8, sx * 35.2))
                out = cut(out, box(x0, -100, 183.1, x1, 4.2, 203.5))
            out = clean(out)
        out = translate(out, (0, BED_DY, 0))
        for tb in prm.get("trim", []):                     # final coordinates
            v0 = volume(out)
            out = clean(cut(out, box(*tb)))
            print(f"  bed trim {p.split('/')[-1][:30]}: removed {v0 - volume(out):.1f} mm3", flush=True)
        for x0, x1, yz in prm.get("trim_yz", []):
            v0 = volume(out)
            out = clean(cut(out, yz_prism(x0, x1, yz)))
            print(f"  bed trim {p.split('/')[-1][:30]}: removed {v0 - volume(out):.1f} mm3", flush=True)
    elif kind == "bed_blind":
        sx = 1 if bbox(s)[0] > 0 else -1
        # head in the rear member's front slot behind its 1.8 mm lip (rear member y 4..24 in stock-bed coords)
        out = make_screw("m5", 10, (sx * 25.0, 5.8 + 2.75 + BED_DY, 193.3), (0, -1, 0))
        meta["replaced"] = "M3x8 BHCS + M3 nut -> M5x10 BHCS blind joint (2020 bed arm end tap)"
    elif kind == "bed_front_m5":
        sx = 1 if bbox(s)[0] > 0 else -1
        out = make_screw("m5", 12, (sx * 25.0, FRONT_SEAT - 2.75 + BED_DY, 193.3), (0, 1, 0))
        meta["replaced"] = "M3x12 BHCS -> M5x12 BHCS (2020 bed arm front end tap)"
    elif kind == "bed_hw":
        a = anchor(s, p)
        t = mz(a, prm["ops"], 0) - a
        out = translate(s, tuple(t + np.array((0, BED_DY, 0))))
        if "Thumb Nut" in p:
            # grip lobes trimmed from r 8.5 to r 7.5: the front knob sweeps past the 2020 front rail at Z max
            b = bbox(out)
            out = clean(common(out, cyl(((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2] - 1), (0, 0, 1), 7.5, b[5] - b[2] + 2)))
            meta["replaced"] = "Thumb Nut: grip lobes trimmed to 15 mm diameter (front knob clears the 2020 front rail)"
    elif kind == "deck":
        out = s
        for x0, y0, x1, y1 in ((-46.2, 37.7, 46.7, 70.0), (46.0, 46.5, 62.0, 70.0)):
            out = cut(out, box(x0, y0, 40.0, x1, y1, 70.0))
        out = clean(out)
    elif kind == "midpanel":
        out = W.warp(s, W.X_OPS, 0)
        out = common(out, box(-200, 0, 66.9, 200, 200, 229.0))   # between the 2020 rear rails
        for sx in (1, -1):
            for z in (86.2, 149.2, 224.2):
                out = cut(out, cyl((sx * 34.5, 60.0, z), (0, 1, 0), 1.7, 10.0))
        out = clean(out)
    elif kind == "midpanel_hw":
        b = bbox(s)
        sx = 1 if b[0] + b[3] > 0 else -1
        cz = (b[2] + b[5]) / 2
        nz = 224.2 if cz > 200 else cz
        if "Hexnut" in p:
            out = translate(s, (sx * 34.5 - (b[0] + b[3]) / 2, (61.2 - 0.01) - b[4], nz - cz))
        else:
            hp, u, L = screw_axis(s)                       # head behind the panel (y 66), shank toward -y
            out = make_screw("m3", 8, (sx * 34.5, 66.0 + 1.65, nz), (0, -1, 0))
            meta["replaced"] = "M3x6 BHCS -> M3x8 BHCS (mid panel into 2020 Z post rear slot)"
    else:
        raise ValueError(kind)
    return out, meta


INSERT_HOLE_R = 2.375          # stock V0 heat-set insert hole (measured in the stock feet: r 2.35..2.40)


def redrill_inserts(r, s_old, out):
    """A region split can pass through a heat-set insert hole (feet: x 99.9) and shear it. Re-drill every
    insert hole of this part at the insert's new position, from 0.3 mm past its inner end out through
    the open side, with the stock hole radius."""
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    I = index()
    b = r["bbox"]
    for q in I:
        if "Threaded Insert" not in q["path"]:
            continue
        qb = np.array(q["bbox"])
        if not all(qb[k] < b[k + 3] and b[k] < qb[k + 3] for k in range(3)):
            continue
        d = qb[3:] - qb[:3]
        ax = int(np.argmin(np.abs(d - 4.17)))           # insert length 4.17, OD 5.6
        c = (qb[:3] + qb[3:]) / 2
        half = d[ax] / 2
        inner = None
        for sg in (1, -1):
            pt = c.copy(); pt[ax] += sg * (half + 0.6)
            if BRepClass3d_SolidClassifier(s_old, gp_Pnt(*pt), 1e-6).State() == 0:   # solid beyond = blind end
                inner = sg
        kd, prm = plan(q)
        new_c = mz(c, prm["ops"], prm.get("z_offset", W.Z_OFFSET))
        u = np.zeros(3); u[ax] = -inner if inner else 1.0
        start = new_c - u * (half + 1.0)
        ln = 2 * half + 1.0 + (3.0 if inner else 1.0)   # both ends open in stock: just the insert length
        v0 = volume(out)
        out = clean(cut(out, cyl(tuple(start), tuple(u), INSERT_HOLE_R, ln)))
        if v0 - volume(out) > 0.05:
            print(f"  re-drilled insert hole {q['i']}: removed {v0 - volume(out):.1f} mm3", flush=True)
    return out


Y_MIN_NOZZLE = -91.85          # stock-coordinate nozzle Y at the front travel limit (bed front edge), as sim.py


def _mesh_section_poly(V, F, z):
    """Filled outline (holes ignored) of a triangle mesh cut at height z, as a shapely geometry.
    Edge crossings are computed per unique (sorted) vertex pair so neighbouring triangles share exact points."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import polygonize, unary_union
    z = z + 1.37e-6                                     # never exactly through a vertex
    d = V[:, 2] - z
    segs = []
    for f in F:
        pts = []
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            if (d[a] < 0) != (d[b] < 0):
                a, b = (a, b) if a < b else (b, a)
                t = d[a] / (d[a] - d[b])
                pts.append(tuple(np.round(V[a, :2] + t * (V[b, :2] - V[a, :2]), 6)))
        if len(pts) == 2 and pts[0] != pts[1]:
            segs.append(LineString(pts))
    if not segs:
        return Polygon()
    polys = [Polygon(pg.exterior) for pg in polygonize(unary_union(segs))]
    return unary_union(polys) if polys else Polygon()


def _sweep_y(poly, L):
    """2D Minkowski sum of a polygon with the segment [0, L] along +y."""
    from shapely.geometry import Polygon
    from shapely.affinity import translate as stranslate
    from shapely.ops import unary_union
    parts = [poly, stranslate(poly, 0, L)]
    geoms = getattr(poly, "geoms", [poly])
    for g in geoms:
        c = list(g.exterior.coords)
        for p1, p2 in zip(c[:-1], c[1:]):
            q = Polygon([p1, p2, (p2[0], p2[1] + L), (p1[0], p1[1] + L)])
            if q.area > 1e-9:
                parts.append(q)
    return unary_union(parts)


def _poly_prism(poly, z0, z1):
    """OCC prism of a shapely (Multi)Polygon exterior between z0 and z1."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
    out = []
    for g in getattr(poly, "geoms", [poly]):
        if g.is_empty or g.area < 1e-6:
            continue
        mp = BRepBuilderAPI_MakePolygon()
        for x, y in list(g.exterior.coords)[:-1]:
            mp.Add(gp_Pnt(x, y, z0))
        mp.Close()
        f = BRepBuilderAPI_MakeFace(mp.Wire()).Face()
        out.append(BRepPrimAPI_MakePrism(f, gp_Vec(0, 0, z1 - z0)).Shape())
    return out


SKIN_MAX = 2.0


def gantry_relief(p, out, clearance=0.5, sweep=40.0, dz=0.5):
    """The 2020 XY joints (and their bearing stacks) reach 5 mm further forward than stock. At the front travel
    limit they park inside the idler's tail. Relieve the idler by the joint's outer envelope swept rearward
    from that pose, offset by `clearance` all round (stock has 0.28 mm here). Built in 0.5 mm z-slabs from
    mesh sections (holes filled, conservative over each slab), so the cutting tools are simple prisms."""
    import sim as S
    from shapely.ops import unary_union
    I = index()
    joint = "XY Joint Right" if "A Idler" in p else "XY Joint Left"
    off = np.array(S.offsets(0, Y_MIN_NOZZLE, S.NOZZLE0[2])["gantry"], float)
    ob = bbox(out)
    v0 = volume(out)
    meshes = []
    for q in I:
        if not q["path"].startswith(f"Gantry:1/X Axis:1/{joint}:1/"):
            continue
        kd, prm = plan(q)
        if kd == "drop":
            continue
        g, _ = process(q["i"], kd, prm)
        g = translate(g, tuple(off))
        gb = bbox(g)
        if gb[0] < ob[3] + 1 and ob[0] - 1 < gb[3] and gb[2] < ob[5] + 1 and ob[2] - 1 < gb[5] and gb[1] < ob[4]:
            V, F = mesh(g, 0.05)
            meshes.append((np.asarray(V), np.asarray(F)))
    if not meshes:
        return out
    from OCP.BRepCheck import BRepCheck_Analyzer
    zs = np.arange(max(ob[2], min(m[0][:, 2].min() for m in meshes)) - dz, ob[5] + dz, dz)
    n = 0
    last, top = None, None
    for z0 in zs:
        z1 = z0 + dz
        sec = unary_union([_mesh_section_poly(V, F, zz) for V, F in meshes for zz in (z0 + 1e-3, z0 + dz / 2, z1 - 1e-3)])
        if sec.is_empty:
            continue
        tool2d = _sweep_y(sec, sweep).buffer(clearance, join_style=2).simplify(0.01)
        top = ob[5] + 1.0 if z1 > ob[5] - dz else None      # top slab: run the tool well past the top face
        if z0 < ob[2] + dz:                                # bottom slab: likewise below the bottom face
            z0 = ob[2] - 1.0

        def try_slab(base, za, zb, ztop):
            for eps, grow in ((0.01, 0), (0.023, 0), (0.037, 0), (0.051, 0), (0.11, 0), (0.17, 0.03), (0.26, 0.06)):
                res = base
                for pr in _poly_prism(tool2d.buffer(grow, join_style=2) if grow else tool2d, za - eps, ztop or (zb + eps)):
                    res = cut(res, pr)
                if BRepCheck_Analyzer(res).IsValid() and len(solids(res)) >= 1:
                    return res
            return None

        res = try_slab(out, z0, z1, top)
        if res is None:                                    # thinner sub-slabs land the faces elsewhere
            zm = z0 + dz * 0.43
            r1 = try_slab(out, z0, zm, None)
            res = try_slab(r1, zm, z1, top) if r1 is not None else None
        if res is None:                                    # last resort (bloats the faces): ShapeFix
            res = out
            for pr in _poly_prism(tool2d, z0 - 0.01, top or (z1 + 0.01)):
                res = cut(res, pr)
            res = fix_shape(res) if len(solids(res)) >= 1 else None
            if res is not None and BRepCheck_Analyzer(res).IsValid():
                print(f"WARN gantry relief {p.split('/')[-1]}: slab z {z0:.2f} needed ShapeFix", flush=True)
            else:
                res = None
        if res is None:
            print(f"WARN gantry relief {p.split('/')[-1]}: slab z {z0:.2f} could not be cut cleanly", flush=True)
        else:
            out = res
            n += 1
            last = (z1, tool2d)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    cl = drop_slivers(clean(BRepBuilderAPI_Copy(out, True, False).Shape()))   # unification can break it (in place):
    out = cl if BRepCheck_Analyzer(cl).IsValid() else drop_slivers(out)   # keep it only if still valid
    if last is not None and top is None:
        # a thin skin left over the relief's flat ceiling is a floating cantilever when printed bottom-down:
        # where nothing stands within 4 mm above the ceiling, cut the skin through
        z1, tool2d = last
        V, F = mesh(out, 0.05)
        V, F = np.asarray(V, float).reshape(-1, 3), np.asarray(F, int).reshape(-1, 3)
        above = unary_union([_mesh_section_poly(V, F, zz) for zz in np.arange(z1 + SKIN_MAX, z1 + 4.01, 0.5)])
        skin = tool2d.difference(above.buffer(1.0)) if not above.is_empty else tool2d
        mid = unary_union([_mesh_section_poly(V, F, zz) for zz in (z1 + 0.25, z1 + 1.0)])
        skin = skin.intersection(mid.buffer(0.5)).buffer(0.0)          # only where there is a skin to cut
        skin = max(getattr(skin, "geoms", [skin]), key=lambda g: g.area) if not skin.is_empty else skin
        if skin.area > 1.0:
            for eps, grow in ((0.01, 0), (0.023, 0), (0.037, 0), (0.051, 0), (0.11, 0), (0.17, 0.03), (0.26, 0.06)):
                res = out
                for pr in _poly_prism(skin.buffer(grow, join_style=2) if grow else skin, z1 - eps, z1 + SKIN_MAX + eps):
                    res = cut(res, pr)
                if BRepCheck_Analyzer(res).IsValid() and len(solids(res)) >= 1:
                    print(f"  gantry relief {p.split('/')[-1]}: cut the {SKIN_MAX:.0f} mm skin over the relief ({volume(out) - volume(res):.1f} mm3)", flush=True)
                    out = res
                    break
            else:
                print(f"WARN gantry relief {p.split('/')[-1]}: skin cut failed", flush=True)
    print(f"  gantry relief {p.split('/')[-1]}: {n} slab prisms, removed {v0 - volume(out):.1f} mm3", flush=True)
    return out


def pocket_hardware(r, out, words):
    """Pockets for parts that sit in a printed recess (rubber feet, runout microswitch): subtract their new
    shape from this part, so a recess sheared by a region split follows the hardware exactly."""
    I = index()
    asm = r["path"].split("/")[2]                       # e.g. "Rear Right Foot:1"
    b = None
    for q in I:
        if q["path"].split("/")[2:3] != [asm] or not any(w in q["path"].split("/")[-1] for w in words):
            continue
        kd, prm = plan(q)
        hw, _ = process(q["i"], kd, prm)
        hb, ob = bbox(hw), bbox(out)
        if all(hb[k] < ob[k + 3] and ob[k] < hb[k + 3] for k in range(3)):
            v0 = volume(out)
            out = clean(cut(out, hw))
            if v0 - volume(out) > 0.05:
                print(f"  pocket for {q['path'].split('/')[-1]}: removed {v0 - volume(out):.2f} mm3", flush=True)
    return out


def drop_slivers(s, vmin=1.0):
    """Remove sub-1 mm3 solids left where a region split meets a face."""
    ss = solids(s)
    if len(ss) <= 1:
        return s
    keep = [x for x in ss if volume(x) >= vmin]
    if len(keep) < len(ss):
        print(f"  dropped {len(ss) - len(keep)} sliver solid(s)", flush=True)
    return keep[0] if len(keep) == 1 else compound(keep)


def clearance_cut(s, what):
    """Subtract a 2020 member (by name) or another built part (by index string) from s."""
    import frame2020 as F
    if what.isdigit():
        other = load(os.path.join(OUT, f"{int(what):04d}.brep"))
    else:
        other = {nm: wp for nm, L, wp in F.frame_members() + F.gantry_members() + F.bed_members()}[what].val().wrapped
    v0 = volume(s)
    out = clean(cut(s, other))
    print(f"  clearance-cut {what}: removed {v0 - volume(out):.1f} mm3", flush=True)
    return out


def fix_shape(s):
    from OCP.BRepCheck import BRepCheck_Analyzer
    if BRepCheck_Analyzer(s).IsValid():
        return s
    from OCP.ShapeFix import ShapeFix_Shape
    f = ShapeFix_Shape(s)
    f.Perform()
    return f.Shape()


# ------------------------------------------------------------------ XY joints
BEAM_Y0, BEAM_Y1, BEAM_Z0 = -9.71, 10.29, 251.2


def xy_joint(p, s):
    right = bbox(s)[0] > 0
    sg = 1 if right else -1
    leaf = p.split("/")[-1]
    above = 250.0
    r_in = (-100.5, -BIG, above, 100.5, BIG, BIG)
    r_out = (100.5, -BIG, above, BIG, BIG, BIG) if right else (-BIG, -BIG, above, -100.5, BIG, BIG)
    r_all = (-BIG, -BIG, above, BIG, BIG, BIG)

    def yops(t):
        t = W.insert_region(t, 1, -1.34, 2.5, -1, r_in)
        t = W.insert_region(t, 1, 6.0, 2.5, -1, r_out)
        return W.insert_region(t, 1, 6.92, 2.5, -1, r_all)

    if "Lower" in leaf:
        # carriage side drops 2.5 with the Y rail; plate, beam seat and bearings stay at stock height
        s = W.insert(translate(s, (0, 0, -2.5)), 2, 247.5, 2.5, +1)
        s = yops(s)
        s = W.insert_region(s, 0, sg * 89.0, 2.5, sg, r_all)
        # beam grows 5 mm down: pocket the seat, extend the clamp arm under the bottom slot
        x0, x1 = sorted((sg * 74.0, sg * 100.6))
        s = cut(s, box(x0, BEAM_Y0 - 0.2, 251.0, x1, BEAM_Y1 + 0.2, 257.0))
        fx0, fx1 = sorted((sg * 87.4, sg * 99.9))
        s = fuse(s, box(fx0, BEAM_Y0, 248.2, fx1, BEAM_Y1, 251.0))          # floor over the Y carriage
        ax0, ax1 = sorted((sg * 75.0, sg * 87.6))
        arm = common(s, box(ax0, BEAM_Y0, 247.3, ax1, BEAM_Y1, 247.4))
        if volume(arm) > 1e-3:
            ext = section_prism(common(s, box(ax0, BEAM_Y0, -BIG, ax1, BEAM_Y1, BIG)), 2, 247.35, -2.05)
            if ext is not None:
                s = fuse(s, ext)
        # (the seat floor prints as a ceiling 5.2 mm above the bed when the part is printed upside down, as
        # stock. Side cheeks would make it a bridge, but the rear one collides with the drive frame lower at
        # Y max (the joint's rear face is flush with it there), so the seat pocket is printed with
        # build-plate-only support instead: see slice_all.SUPPORT_OK.)
        xs = sg * 83.5
        for yh in (0.29, 2.79):                          # stock hole/counterbore: y 2.79 below z 250, 0.29 above
            s = fuse(s, cyl((xs, yh, 247.5), (0, 0, 1), 3.4, 251.0 - 247.5))
        s = cut(s, cyl((xs, 0.29, 240.0), (0, 0, 1), 1.7, 12.0))            # M3 clearance to the beam
        s = cut(s, cyl((xs, 0.29, 240.0), (0, 0, 1), 3.05, 247.5 - 240.0))   # head counterbore, seat 247.5
        return clean(s)
    if "Upper" in leaf:
        s = yops(s)
        return clean(W.insert(s, 0, sg * 89.0, 2.5, sg))
    if "Spacers" in leaf:
        s = yops(s)
        return clean(W.insert(s, 0, sg * 89.0, 2.5, sg))
    # hardware
    a = anchor(s, p)
    c = centroid(s)
    leafn = leaf
    if c[2] > 250.0:
        dx = sg * 2.5 if abs(a[0]) > 89.0 else 0.0
        if abs(a[0]) < 100.5:
            dy = -5.0 if a[1] < -1.34 else (-2.5 if a[1] < 6.92 else 0.0)
        else:
            dy = -5.0 if a[1] < 6.0 else (-2.5 if a[1] < 6.92 else 0.0)
        if "M3x6 BHCS" in leafn:                      # beam bottom-slot screw: seat moves to 247.5, M3x8
            return make_screw("m3", 8, (sg * 83.5, 0.29, 247.5 - 1.65), (0, 0, 1))
        bb = bbox(s)
        if ("Hexnut" in leafn or "Hex Nut" in leafn) and bb[5] < 262.0:   # its nut: 2020 bottom slot cavity
            return translate(s, (dx, 0.29 - (bb[1] + bb[4]) / 2, (BEAM_Z0 + 1.8 + 0.01) - bb[2]))
        return translate(s, (dx, dy, 0))
    return translate(s, (0, 0, -2.5))


# ------------------------------------------------------------------ feature surgery on warped parts
def cyl(pt, axis_dir, r, h):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*pt), gp_Dir(*axis_dir)), r, h).Shape()


def cone(pt, r1, r2, h):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
    from OCP.gp import gp_Ax2
    return BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(*pt), gp_Dir(0, 0, 1)), r1, r2, h).Shape()


IDLER_SCREW_Y0 = -93.3          # stock rail-clamp screw of the idler (M3x35, into a slot nut)
IDLER_SCREW_DY = -1.0           # moved forward: +1 mm wall between its head and the XY-joint relief


def _material_z(s, x, y, z0, z1, step=0.05):
    """z range [lo, hi] where s has material at (x, y), scanning z0..z1 (None if none)."""
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN
    zs = [z for z in np.arange(z0, z1, step)
          if BRepClass3d_SolidClassifier(s, gp_Pnt(x, y, z), 1e-6).State() == TopAbs_IN]
    return (min(zs) - step / 2, max(zs) + step / 2) if zs else None


def move_idler_screw_hole(s, leaf, sg):
    """Fill the stock M3 clamp-screw hole (and the upper block's counterbore) and cut it again IDLER_SCREW_DY
    further forward with the same profile (d3.4 through, 0.4 chamfers, d6.0 counterbore). Heights are probed
    from the part itself (the A and B blocks split the stack at different heights)."""
    x, y0 = sg * 110.0, IDLER_SCREW_Y0
    y1 = y0 + IDLER_SCREW_DY
    b = bbox(s)
    zin = _material_z(s, x + 2.4, y0, b[2], b[5])          # outside the d3.4 hole, inside any d6.0 counterbore
    zout = _material_z(s, x + 3.6, y0, b[2], b[5])         # outside the counterbore and its chamfer
    if zin is None or zout is None:
        return s
    q = lambda v: round(v / 0.05) * 0.05
    lo, hi = q(zin[0]), q(zout[1])
    cb = zin                                               # material next to the hole stops at the counterbore floor
    has_cb = cb[1] < hi - 0.5
    s = fuse(s, cyl((x, y0, lo), (0, 0, 1), 2.15, hi - lo))
    if has_cb:
        floor = round(cb[1] / 0.05) * 0.05
        s = fuse(s, cyl((x, y0, floor - 0.5), (0, 0, 1), 3.45, hi - floor + 0.5))
    s = cut(s, cyl((x, y1, lo - 1.0), (0, 0, 1), 1.7, hi - lo + 2.0))
    s = cut(s, cone((x, y1, lo), 2.1, 1.7, 0.4))              # bottom entry chamfer
    if has_cb:
        s = cut(s, cone((x, y1, floor - 0.4), 1.7, 2.1, 0.4))
        s = cut(s, cyl((x, y1, floor), (0, 0, 1), 3.0, hi - floor - 0.4))
        s = cut(s, cone((x, y1, hi - 0.4), 3.0, 3.4, 0.4))
        s = cut(s, cyl((x, y1, hi), (0, 0, 1), 3.4, 1.0))
    else:
        s = cut(s, cone((x, y1, hi - 0.4), 1.7, 2.1, 0.4))   # top chamfer (lower block)
    print(f"  idler clamp hole moved {IDLER_SCREW_DY:+.1f} y: z {lo:.2f}..{hi:.2f}" + (f", counterbore floor {floor:.2f}" if has_cb else ""), flush=True)
    return s


def yz_prism(x0, x1, yz):
    """Prism of a closed (y, z) polygon from x0 to x1."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
    poly = BRepBuilderAPI_MakePolygon()
    for y, z in yz:
        poly.Add(gp_Pnt(x0, y, z))
    poly.Close()
    f = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    return BRepPrimAPI_MakePrism(f, gp_Vec(x1 - x0, 0, 0)).Shape()


def hexprism(cx, cy, z0, af, h):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
    poly = BRepBuilderAPI_MakePolygon()
    R = af / 2 / math.cos(math.pi / 6)
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        poly.Add(gp_Pnt(cx + R * math.cos(a), cy + R * math.sin(a), z0))
    poly.Close()
    f = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    return BRepPrimAPI_MakePrism(f, gp_Vec(0, 0, h)).Shape()


def special_features(i, p, s):
    def cut(a, t, _c=globals()["cut"]):
        v0 = volume(a); r = _c(a, t); print(f"  feature-cut {i} {p.split('/')[-1][:30]}: removed {v0 - volume(r):.1f} mm3", flush=True); return r
    leaf = p.split("/")[-1]
    sg = 1 if bbox(s)[0] > 0 else -1
    if "Drive Frame Upper" in leaf:
        # top side rail end bolt: M5 clearance + counterbore from the rear
        x, z = sg * 110.0, 292.2
        seat = UPPER_SEAT_Y
        s = cut(s, cyl((x, 99.0, z), (0, 1, 0), 2.75, seat - 99.0 + 0.5))
        s = cut(s, cyl((x, seat, z), (0, 1, 0), 5.0, 25.0))          # head seat -> rear face
    if "Idler Upper" in leaf or "Idler Lower" in leaf:
        s = move_idler_screw_hole(s, leaf, sg)
    if "Idler Upper" in leaf:
        x, z = sg * 110.0, 292.2
        # fill the old pocket with a plain box (a box-minus-cylinder plug only touches the new cylinder along
        # tangent lines and leaves zero-thickness seams), then cut the d16.3 pocket
        # the stretched stock pocket is a rounded cross reaching ~0.5 mm past the new circle: fill to +-9.0 so no
        # face of the plug is tangent to the new cylinder (tangent faces pinch to zero thickness)
        plug = box(x - 9.0, -120.0, z - 9.0, x + 9.0, -103.0, z + 9.0)
        s = fuse(s, plug)
        s = cut(s, cyl((x, -121.0, z), (0, 1, 0), 8.15, 18.0))       # cam pocket d16.3
        s = cut(s, cyl((x, -104.0, z), (0, 1, 0), 2.75, 5.0))        # rail-end bolt M5 clearance
        s = cut(s, cyl((x, -110.0, 297.5), (0, 0, 1), 5.1, 6.0))     # tophat pin entry d10.2
        from OCP.BRepCheck import BRepCheck_Analyzer
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
        c = clean(BRepBuilderAPI_Copy(s, True, False).Shape())   # unification can break this one (and it edits
        s = c if BRepCheck_Analyzer(c).IsValid() else s          # its input in place): work on a copy
    if "Drive Frame Lower" in leaf:
        s = cut(s, hexprism(sg * 110.0, 112.5, 249.2 - 0.01, 5.7, 4.0))  # corner axle nut trap
        s = cut(s, cyl((sg * 110.0, 112.5, 247.5), (0, 0, 1), 1.7, 12.0))
    if "Idler Lower" in leaf:
        s = cut(s, hexprism(sg * 110.0, -110.0, 249.2 - 0.01, 5.7, 4.0))
        s = cut(s, cyl((sg * 110.0, -110.0, 247.5), (0, 0, 1), 1.7, 12.0))
    if "Foot" in leaf and "Accent" not in leaf:
        b = bbox(s)
        if b[5] > 40:  # main foot body that reaches the post
            px = 110.0 * (1 if (b[0] + b[3]) > 0 else -1)
            py = 110.0 * (1 if (b[1] + b[4]) > 0 else -1)
            s = move_corner_m2(s, px, py, accent=False)
            s = cut(s, cyl((px, py, 0.0), (0, 0, 1), 2.75, 49.0))
            s = cut(s, cyl((px, py, 0.0), (0, 0, 1), 5.0, 10.3))
    if "Z Motor Mount" in leaf:                                  # arms sat on the 1515 Z posts' inner faces
        s = cut(s, box(24.3, -BIG, -BIG, BIG, BIG, BIG))
        s = clean(cut(s, box(-BIG, -BIG, -BIG, -24.3, BIG, BIG)))
    if "Foot Accent" in leaf:
        b = bbox(s)
        px = 110.0 * (1 if (b[0] + b[3]) > 0 else -1)
        py = 110.0 * (1 if (b[1] + b[4]) > 0 else -1)
        s = move_corner_m2(s, px, py, accent=True)
        s = cut(s, cyl((px, py, -5.0), (0, 0, 1), 5.0, 20.0))
    return s


FOOT_M2_OLD, FOOT_M2_NEW = 4.0, 6.0      # corner M2 accent screw: offset (x and y) from the post axis


def move_corner_m2(s, px, py, accent):
    """The foot's corner M2 self-tapper sat 5.66 mm from the post axis, where the stock M3 foot bolt left room;
    the M5 bolt's head counterbore (r 5) cuts into it. Fill its hole and recut it with the stock profile at
    6 mm x 6 mm from the axis (8.5 mm), leaving ~1.5 mm of wall to the M5 hole. Foot: d1.6 pilot with a
    d2.2 entry chamfer from below. Accent: d4.0 x 2.2 head counterbore from below, d2.4 through."""
    sx, sy = math.copysign(1, px), math.copysign(1, py)
    o = (px + sx * FOOT_M2_OLD, py + sy * FOOT_M2_OLD)
    n = (px + sx * FOOT_M2_NEW, py + sy * FOOT_M2_NEW)
    b = bbox(s)
    if accent:
        lo, hi = b[2], b[5]
        s = fuse(s, common(cyl((o[0], o[1], lo), (0, 0, 1), 2.4, hi - lo), box(*b)))
        s = cut(s, cyl((n[0], n[1], lo - 1.0), (0, 0, 1), 2.0, 1.0 + 2.2))
        s = cut(s, cyl((n[0], n[1], lo - 1.0), (0, 0, 1), 1.2, hi - lo + 2.0))
    else:
        lo = b[2]
        zz = _material_z(s, o[0] + 1.3, o[1], lo, lo + 20.0)        # material beside the pilot hole
        top = _material_z(s, o[0], o[1], lo + 3.0, lo + 30.0)        # first solid above the pilot hole
        if zz is None or top is None:
            return s
        hi = top[0] + 0.05
        s = fuse(s, cyl((o[0], o[1], lo), (0, 0, 1), 1.4, hi - lo))
        s = cut(s, cyl((n[0], n[1], lo - 1.0), (0, 0, 1), 0.8, hi - lo + 1.0))
        s = cut(s, cone((n[0], n[1], lo - 0.01), 1.1, 0.8, 0.3))
    print(f"  corner M2 moved from {FOOT_M2_OLD} to {FOOT_M2_NEW} mm off the post axis ({'accent' if accent else 'foot'})", flush=True)
    return s


def display_mount_bolts(out, s_old):
    """Move each pad's M3 bolt hole + counterbore and the slot keys 2.5 mm back (rigid -5 -> slot -2.5)."""
    rigid = (0.0, -5.0, -2.5)
    for sx in (1, -1):
        x = sx * DISPLAY_BOLT_X
        bx = box(x - 3.05, DISPLAY_BOLT_Y - 3.0, 44.0, x + 3.05, DISPLAY_BOLT_Y + 3.05, 49.2)
        void = cut(bx, s_old)                                       # hole + counterbore, stock coords
        v0 = volume(out)
        out = fuse(out, translate(bx, rigid))                       # fill where the rigid move put them
        out = fuse(out, translate(bx, (0.0, -2.5, -2.5)))
        out = cut(out, translate(void, (0.0, -2.5, -2.5)))          # recut on the new slot centreline
        print(f"  display mount pad {sx:+d}: hole moved +2.5 y, volume {v0:.1f} -> {volume(out):.1f}", flush=True)
    keys = box(-39.5, -125.0, 46.71, 39.5, -100.0, 48.0)            # the slot keys on the pad tops (z 49.2..49.8 stock)
    k = common(out, keys)
    if volume(k) > 0.1:
        out = fuse(cut(out, keys), translate(k, (0.0, 2.5, 0.0)))
        print(f"  display mount slot keys moved +2.5 y ({volume(k):.1f} mm3)", flush=True)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.BRepCheck import BRepCheck_Analyzer
    c = clean(BRepBuilderAPI_Copy(out, True, False).Shape())
    return c if BRepCheck_Analyzer(c).IsValid() else out


UPPER_SEAT_Y = W.warp_point((110.0, 104.35, 292.2), DRIVE_OPS)[1]    # drive-upper wall face for the rail-end M5


def special_hw(i, p, s_old, s_new, t, meta):
    """Hardware that changes, not just moves."""
    leaf = p.split("/")[-1]
    if ("A/B Drives" in p or "Idlers" in p) and "M3x10 BHCS" in leaf:
        hp, u, L = screw_axis(s_old)
        nh = hp + t
        nh[0] = 110.0 * np.sign(hp[0])
        nh[2] = 292.2
        if "Idlers" in p:
            nh[1] = -105.75                                # head seats on the tower wall inside the cam pocket
            meta["replaced"] = "M3x10 BHCS -> M5x10 BHCS (top side rail front end, inside the idler cam pocket)"
            return make_screw("m5", 10, nh, u), meta
        nh[1] = UPPER_SEAT_Y + 2.75
        meta["replaced"] = "M3x10 BHCS -> M5x16 BHCS (top side rail end)"
        return make_screw("m5", 16, nh, u), meta
    if "Idlers" in p and ("M3x35" in leaf or "Hexnut" in leaf):
        c = centroid(s_old)
        if abs(abs(c[0]) - 107.5) < 1.0 and abs(c[1] - IDLER_SCREW_Y0) < 0.5:
            meta["moved"] = f"idler clamp screw/nut moved {IDLER_SCREW_DY:+.1f} mm in y (more wall beside the XY-joint relief)"
            return translate(s_new, (0.0, IDLER_SCREW_DY, 0.0)), meta
    if ("A/B Drives" in p or "Idlers" in p) and "M3x35" in leaf:
        hp, u, L = screw_axis(s_old)
        if abs(abs(hp[0]) - 107.5) < 0.5 and abs(abs(hp[1]) - 107.5) < 0.5:   # corner bearing axle (post centre)
            meta["replaced"] = "M3x35 BHCS -> M3x30 BHCS + M3 hex nut (corner bearing axle, captive nut in the lower block)"
            return make_screw("m3", 30, hp + t, u), meta
    if p.startswith("Skirts:1/Feet:1") and "Self Tapper" in leaf:
        c = centroid(s_old)
        if abs(abs(c[0]) - 111.5) < 0.6 and abs(abs(c[1]) - 111.5) < 0.6:          # the corner accent screw
            d = FOOT_M2_NEW - FOOT_M2_OLD
            meta["moved"] = f"foot corner M2 self-tapper moved {d:.0f} mm out in x and y (clear of the M5 foot bolt head)"
            return translate(s_new, (math.copysign(d, c[0]), math.copysign(d, c[1]), 0.0)), meta
    if "Extrusion Tophat" in p and "Hinges" in p and "M3x12 BHCS" in leaf:
        hp, u, L = screw_axis(s_old)
        meta["replaced"] = "M3x12 BHCS -> M3x16 BHCS (tophat hinge pin: the knuckles are 5 mm further apart)"
        return make_screw("m3", 16, hp + t, u), meta
    if "Z Endstop" in p and "M3x8 BHCS" in leaf:
        hp, u, L = screw_axis(s_old)
        meta["replaced"] = "M3x8 BHCS -> M3x10 BHCS (Z endstop mount on 2020 Z post)"
        return make_screw("m3", 10, hp + t, u), meta
    return s_new, meta


STRIP_SPECS = {
    # axis: (adapter path key, screw path key, face coord, into-slot direction, slot centre (other two coords))
    "y": ("Y Axis", "Y Axis"),
    "z": ("Z Axis (1)", "Z Axis (1)"),
    "x": ("X Axis:1/Linear Rail", "X Axis:1/Linear Rail"),
}


def _frame_trsf(origin, ex, ey):
    """gp_Trsf mapping local (x,y,z) to origin + x*ex + y*ey + z*(ex x ey)."""
    from OCP.gp import gp_Ax3
    ex = np.asarray(ex, float); ey = np.asarray(ey, float); ez = np.cross(ex, ey)
    t = gp_Trsf()
    t.SetTransformation(gp_Ax3(gp_Pnt(*origin), gp_Dir(*ez), gp_Dir(*ex)), gp_Ax3())
    return t


def make_strip(i, s_old, axis):
    """2020 M2 nut strip replacing a 1515 M2 hex adapter under an MGN7 rail."""
    import newparts as N
    b = bbox(s_old)
    I = index()
    if axis == "y":
        sg = 1 if b[0] > 0 else -1
        scr = [rr for rr in I if "Y Axis" in rr["path"] and "M2x6 SHCS" in rr["path"] and (rr["bbox"][0] > 0) == (sg > 0)]
        along, lo, hi = 1, b[1], b[4]
        origin_face = (sg * 100.0, 239.2)          # (face x, slot centre z)
        into = (sg, 0, 0)
        cen = lambda v: (sg * 100.0, v, 239.2)
    elif axis == "z":
        sg = 1 if b[0] > 0 else -1
        scr = [rr for rr in I if "Z Axis (1)" in rr["path"] and "M2x6 SHCS" in rr["path"] and (rr["bbox"][0] > 0) == (sg > 0)]
        along, lo, hi = 2, b[2], b[5]
        into = (0, 1, 0)
        cen = lambda v: (sg * 34.5, 43.0, v)
    else:
        scr = [rr for rr in I if "X Axis:1/Linear Rail" in rr["path"] and "M2x6 SHCS" in rr["path"]]
        along, lo, hi = 0, b[0], b[3]
        into = (0, 0, -1)
        cen = lambda v: (v, 0.29, 271.2)
    holes = sorted({round((rr["bbox"][along] + rr["bbox"][along + 3]) / 2, 2) for rr in scr})
    L = hi - lo
    st = N.m2_nut_strip(L, [h - lo for h in holes], 0.0).val().wrapped   # local: x into slot, y along, z across
    ey = [0, 0, 0]; ey[along] = 1
    t = _frame_trsf(cen(lo), into, ey)
    return BRepBuilderAPI_Transform(st, t, True).Shape()


def make_cam(side):
    import newparts as N
    c = N.idler_cam_lock().val().wrapped
    c = translate(c, (0, -120.0, 0))           # front face at y=-120
    if side < 0:
        from OCP.gp import gp_Ax2
        t = gp_Trsf()
        t.SetMirror(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)))
        c = BRepBuilderAPI_Transform(c, t, True).Shape()
    return translate(c, (side * 110.0, 0, 292.2))


# ------------------------------------------------------------------ driver
def _job(args):
    i, kind, prm, force = args
    fn = os.path.join(OUT, f"{i:04d}.brep")
    mfn = os.path.join(OUT, f"{i:04d}.meta.json")
    if os.path.exists(fn) and not force:
        return i, kind, "cached", (json.load(open(mfn)) if os.path.exists(mfn) else None)
    t = time.time()
    import io, contextlib
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            out, meta = process(i, kind, prm)
        warns = [l for l in buf.getvalue().splitlines() if l.startswith("WARN")]
        if warns:
            print(f"{i} " + f"\n{i} ".join(warns), flush=True)
            with open(os.path.join(OUT, "warnings.log"), "a") as wf:
                wf.write("".join(f"{i} {w}\n" for w in warns))
        from OCP.BRepCheck import BRepCheck_Analyzer
        if out is not None and not out.IsNull() and not BRepCheck_Analyzer(out).IsValid():
            with open(os.path.join(OUT, "warnings.log"), "a") as wf:
                wf.write(f"{i} WARN result shape invalid\n")
        save(out, fn)
        if meta:
            json.dump(meta, open(mfn, "w"))
        elif os.path.exists(mfn):
            os.remove(mfn)
        return i, kind, round(time.time() - t, 1), meta
    except Exception as e:
        return i, kind, "ERROR " + repr(e)[:200], None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ids", default=None, help="comma list of part indices to (re)build")
    ap.add_argument("--kinds", default=None, help="comma list: force-rebuild only these plan kinds")
    ap.add_argument("--newer", type=float, default=0.0, help="with --kinds: skip parts whose brep is newer than this epoch")
    a = ap.parse_args()
    I = index()
    plans = [(r["i"],) + plan(r) for r in I]
    json.dump([{"i": i, "kind": k, "params": {kk: (vv if kk != "ops" else len(vv)) for kk, vv in prm.items()}}
               for i, k, prm in plans], open(os.path.join(OUT, "plan.json"), "w"), indent=0)
    kinds = set(a.kinds.split(",")) if a.kinds else None
    plan_kinds = {i: k for i, k, prm in plans}
    def _stale(i):
        f = os.path.join(OUT, f"{i:04d}.brep")
        return not (a.newer and os.path.exists(f) and os.path.getmtime(f) > a.newer)
    todo = [(i, k, prm, a.force or (kinds is not None and k in kinds and _stale(i))) for i, k, prm in plans
            if k != "drop" and (a.only is None or a.only in I[i]["path"])
            and (a.ids is None or i in {int(x) for x in a.ids.split(",")})]
    # heavy jobs first
    weight = {"belt": 0, "warp": 1, "xy": 1, "cam": 2, "strip": 2}
    todo.sort(key=lambda t: weight.get(t[1], 5))
    from concurrent.futures import ProcessPoolExecutor
    metas = {}
    mf = os.path.join(OUT, "meta.json")
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, kind, status, meta in ex.map(_job, todo, chunksize=4):
            if status != "cached":
                print(i, kind, status, I[i]["path"][-60:], flush=True)
            if meta:
                metas[str(i)] = meta
    # meta.json always covers every part (sidecars of parts not in this run included)
    for f in os.listdir(OUT):
        if f.endswith(".meta.json"):
            k = str(int(f.split(".")[0]))
            if k not in metas and plan_kinds.get(int(k)) != "drop":
                metas[k] = json.load(open(os.path.join(OUT, f)))
    json.dump(metas, open(mf, "w"), indent=1)


if __name__ == "__main__":
    main()
