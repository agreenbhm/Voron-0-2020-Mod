"""Render overview / detail views of the converted machine (and stock for comparison)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import frame2020 as F

OUT = os.path.join(ROOT, "work", "out")
IMG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "work", "img")
os.makedirs(IMG, exist_ok=True)
I = index()
plan = {d["i"]: d for d in json.load(open(os.path.join(OUT, "plan.json")))}
cols = json.load(open(os.path.join(ROOT, "work", "parts", "colors_raw.json")))


def rgb(c):
    if c is None:
        return (0.6, 0.6, 0.6)
    return tuple(min(1.0, max(0.0, v)) ** (1 / 2.2) for v in c)  # linear -> display


def items_new(skip=("Electronics", "Filament Spool", "Banana", "Tools", "Panels & Clips:1/Side Panels:1/Side Panel",
                    "Door Panel", "Rear Panels:1/", "Tophat Side Panel", "Tophat Top Panel", "Bottom Panel"),
              hw=True, highlight=True):
    out = []
    for r in I:
        d = plan[r["i"]]
        if d["kind"] == "drop" or any(k in r["path"] for k in skip):
            continue
        if not hw and ("Hardware" in r["path"] or d["kind"] in ("hw", "hw_layer", "m5")):
            continue
        s = load(os.path.join(OUT, f"{r['i']:04d}.brep"))
        c = rgb(cols[r["i"]])
        if highlight and d["kind"] in ("warp", "xy", "cam", "strip", "bed", "midpanel") and "Panel" not in r["path"] \
                and not ("Hardware" in r["path"] or "Electronics" in r["path"]):
            c = (0.95, 0.45, 0.1)
        out.append((s, c))
    for nm, L, wp in F.frame_members() + F.tophat_members() + F.gantry_members() + F.bed_members():
        out.append((wp.val().wrapped, (0.78, 0.8, 0.84)))
    return out


def items_posed(nx, ny, bz, cut_front=False):
    """New model with the motion groups moved to a pose (stock nozzle coordinates, as sim.py)."""
    import sim as S
    off = S.offsets(nx, ny, bz)
    grp = {"Gantry X beam": "gantry", "Bed": "bed"}
    out = []
    skip = ("Electronics", "Filament Spool", "Banana", "Tools", "Panels & Clips", "Tophat", "Belts:1/", "Skirts:1",
            "Spool Holder")
    for r in I:
        d = plan[r["i"]]
        if d["kind"] == "drop" or any(k in r["path"] for k in skip) or S.group_of(r["path"]) is None:
            continue
        g = "static" if r["i"] in S.STATIC_IDS else S.group_of(r["path"])
        s = load(os.path.join(OUT, f"{r['i']:04d}.brep"))
        if any(off[g]):
            s = translate(s, off[g])
        c = rgb(cols[r["i"]])
        if g != "static":
            c = {"gantry": (0.2, 0.55, 0.95), "toolhead": (0.95, 0.45, 0.1), "bed": (0.25, 0.75, 0.35)}[g]
        out.append((s, c))
    mem = [(m, "static") for m in F.frame_members()] + [(m, "gantry") for m in F.gantry_members()] + \
          [(m, "bed") for m in F.bed_members()]
    for (nm, L, wp), g in mem:
        sh = wp.val().wrapped
        out.append((translate(sh, off[g]) if any(off[g]) else sh, (0.78, 0.8, 0.84)))
    return out


def motion_sheet(path):
    """Four travel extremes, each from the front-right and from above; a 2x2 sheet."""
    from PIL import Image
    import sim as S
    poses = [("X-60 Y min, bed up (Z0)", -60.0, -91.85, S.NOZZLE0[2]),
             ("X+60 Y max, bed up (Z0)", 60.0, 28.15, S.NOZZLE0[2]),
             ("X+60 Y min, bed down (Z120)", 60.0, -91.85, S.NOZZLE0[2] - 120.0),
             ("X-60 Y max, bed down (Z120)", -60.0, 28.15, S.NOZZLE0[2] - 120.0)]
    tiles = []
    for k, (lab, nx, ny, bz) in enumerate(poses):
        fn = os.path.join(IMG, f"motion_{k}.png")
        render_focus(items_posed(nx, ny, bz), fn, (-125, -125, 40, 125, 125, 300), views=[(-60, 20), (-90, 89.9)],
                     size=(700, 700), clip=False, labels=[lab, "top"])
        tiles.append(Image.open(fn))
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * 2, h * 2), "white")
    for k, t in enumerate(tiles):
        sheet.paste(t, ((k % 2) * w, (k // 2) * h))
    sheet.save(path)
    return path


def items_old(skip=("Electronics", "Filament Spool", "Banana", "Tools", "Panels & Clips:1/Side Panels:1/Side Panel",
                    "Door Panel", "Rear Panels:1/", "Tophat Side Panel", "Tophat Top Panel", "Bottom Panel"), hw=True):
    out = []
    for r in I:
        if any(k in r["path"] for k in skip):
            continue
        if not hw and "Hardware" in r["path"]:
            continue
        c = rgb(cols[r["i"]])
        if "Extrusions" in r["path"] or ("1515" in r["path"] and "Spool" not in r["path"]):
            c = (0.78, 0.8, 0.84)
        out.append((load(r), c))
    return out


# exploded assembly-note views: (file, label, region x0 y0 z0 x1 y1 z1 holding the parts, explode axis, factor,
# camera views). Every part whose bbox centre lies in the region is drawn, moved along the axis by
# factor x (its centre - the region centre), so stacks open up in assembly order; 2020 members stay put.
EXPLODE = [
    ("explode_idler_front_left.png", "front-left idler: M5x10 rail-end screw inside the cam pocket, M3x30 axle + nut trap, idler cam lock",
     (-122, -122, 248, -98, -78, 310), 2, 1.6, [(-135, 18), (-45, 18)]),
    ("explode_drive_rear_right.png", "rear-right A drive: M5x16 top-rail end bolt, M3x30 corner axle into the captive nut",
     (52, 60, 248, 122, 122, 300), 2, 1.5, [(-45, 18), (45, 18)]),
    ("explode_xy_joint_right.png", "right XY joint: lower block with the 5 mm beam-seat pocket, M3x8 into the beam bottom-slot nut, bearing stack",
     (74, -28, 228, 122, 14, 275), 2, 1.8, [(-60, 15), (-120, 15)]),
    ("explode_foot_front_left.png", "front-left foot: M5x45 through the foot into the post's tapped bore; the accent's corner M2 moved 2 mm out, clear of the M5 head",
     (-122, -122, -10, -85, -85, 60), 2, 1.5, [(-135, 15), (45, -25)]),
    ("explode_bed_rear_right.png", "bed: 2020 arm on the rear member (M5x10 blind joint), drag-chain tab with the spacer",
     (10, -10, 170, 85, 65, 215), 1, 1.6, [(-60, 25), (30, 25)]),
]


def exploded(name, label, region, axis, factor, views):
    bn = json.load(open(os.path.join(ROOT, "work", "bbox_new.json")))
    f = np.array(region, float)
    c0 = (f[:3] + f[3:]) / 2
    items = []
    lo, hi = f[:3].copy(), f[3:].copy()
    for r in I:
        d = plan[r["i"]]
        b = bn.get(str(r["i"]))
        if d["kind"] == "drop" or b is None or any(k in r["path"] for k in ("Panel", "Electronics", "Belts", "Filament Spool", "Tools:")):
            continue
        b = np.array(b[1], float)
        c = (b[:3] + b[3:]) / 2
        if np.any(c < f[:3]) or np.any(c > f[3:]):
            continue
        s = load(os.path.join(OUT, f"{r['i']:04d}.brep"))
        v = [0.0, 0.0, 0.0]
        v[axis] = (c[axis] - c0[axis]) * factor
        s = translate(s, tuple(v))
        bb = bbox(s)
        lo, hi = np.minimum(lo, bb[:3]), np.maximum(hi, bb[3:])
        col = rgb(cols[r["i"]])
        if d["kind"] in ("m5", "tophat_cam_screw") or "replaced" in META.get(str(r["i"]), {}):
            col = (0.95, 0.45, 0.1)                       # hardware that changed
        items.append((s, col))
    for nm, L, wp in F.frame_members() + F.tophat_members() + F.gantry_members() + F.bed_members():
        sh = wp.val().wrapped
        bb = bbox(sh)
        if np.all(bb[:3] <= f[3:]) and np.all(bb[3:] >= f[:3]):
            items.append((common(sh, box(*f)), (0.78, 0.8, 0.84)))
    render_focus(items, os.path.join(IMG, name), tuple(lo) + tuple(hi), views=views, size=(700, 760), clip=False,
                 labels=[label, ""])


META = json.load(open(os.path.join(OUT, "meta.json"))) if os.path.exists(os.path.join(OUT, "meta.json")) else {}


if __name__ == "__main__":
    which = sys.argv[2] if len(sys.argv) > 2 else "overview"
    if which == "overview":
        new = items_new(hw=False)
        render_focus(new, os.path.join(IMG, "overview_2020.png"), (-135, -150, -5, 135, 135, 400),
                     views=[(-60, 22), (120, 22)], size=(900, 1100), clip=False,
                     labels=["all-2020 conversion (orange = modified printed parts)", "rear"])
        old = items_old(hw=False)
        render_focus(old, os.path.join(IMG, "overview_stock.png"), (-135, -150, -5, 135, 135, 400),
                     views=[(-60, 22), (120, 22)], size=(900, 1100), clip=False, labels=["stock V0.2 R1 (1515)", "rear"])
    elif which == "exploded":
        for e in EXPLODE:
            exploded(*e)
    elif which == "motion":
        motion_sheet(os.path.join(IMG, "motion_extremes.png"))
    elif which == "corners":
        new = items_new(highlight=False)
        render_focus(new, os.path.join(IMG, "corner_rear_right.png"), (40, 50, 190, 125, 125, 320),
                     views=[(45, 25), (-135, 30), (0, 0)], size=(700, 700))
        render_focus(new, os.path.join(IMG, "corner_front_right.png"), (60, -125, 200, 125, -60, 320),
                     views=[(-45, 25), (135, 30), (-90, 0)], size=(700, 700))
        render_focus(new, os.path.join(IMG, "xy_joint_right.png"), (65, -30, 225, 125, 20, 290),
                     views=[(-90, 0), (0, 0), (-60, 30)], size=(700, 700))
        render_focus(new, os.path.join(IMG, "foot_front_left.png"), (-125, -125, -5, -80, -80, 70),
                     views=[(-135, 20), (45, -30)], size=(700, 700))
