"""Assemble the converted parts into a STEP and export printable STLs.

usage: python -I assemble.py OUTDIR
"""
import sys, os, json, re, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
from vlib import *
import frame2020 as F

OUT = os.path.join(ROOT, "work", "out")


def clean_name(n):
    return re.sub(r"\s+", " ", re.sub(r":\d+$", "", n)).strip()


def leaf_name(path):
    leaf = path.split("/")[-1]
    if leaf.startswith("=>"):
        leaf = path.split("/")[-2]
    return leaf


def color_of(c):
    if c is None:
        return cq.Color(0.6, 0.6, 0.6)
    return cq.Color(*c)


SILVER = (0.72, 0.73, 0.76)


def build_assembly(outdir):
    I = index()
    plan = {d["i"]: d for d in json.load(open(os.path.join(OUT, "plan.json")))}
    meta = json.load(open(os.path.join(OUT, "meta.json"))) if os.path.exists(os.path.join(OUT, "meta.json")) else {}
    cols = json.load(open(os.path.join(ROOT, "work", "parts", "colors_raw.json")))
    root = cq.Assembly(name="Voron V0.2R1 - 2020 frame")
    groups = {}

    def group(path_parts):
        key = "/".join(path_parts)
        if key in groups:
            return groups[key]
        parent = root if len(path_parts) == 1 else group(path_parts[:-1])
        a = cq.Assembly(name=clean_name(path_parts[-1]) or "group")
        parent.add(a, name=f"{clean_name(path_parts[-1])}#{len(groups)}")
        groups[key] = parent._subshape_names if False else a
        groups[key] = parent.children[-1]
        return groups[key]

    missing = []
    for r in I:
        d = plan[r["i"]]
        if d["kind"] == "drop":
            continue
        fn = os.path.join(OUT, f"{r['i']:04d}.brep")
        if not os.path.exists(fn):
            missing.append(r["i"])
            continue
        s = load(fn)
        parts = r["path"].split("/")
        g = group(parts[: min(3, len(parts) - 1)]) if len(parts) > 1 else root
        nm = clean_name(leaf_name(r["path"]))
        if d["kind"] in ("warp", "xy", "cam", "strip", "bed", "deck", "midpanel") and "Hardware" not in r["path"]:
            nm += " (2020)"
        if "replaced" in meta.get(str(r["i"]), {}):
            nm = meta[str(r["i"])]["replaced"].split("->")[-1].strip()
        col = cols[r["i"]]
        if d["kind"] == "m5" or d["kind"] == "tophat_cam_screw":
            col = [0.02, 0.02, 0.02]
        g.add(cq.Shape(s), name=f"{nm}#{r['i']}", color=color_of(col))
    for title, mem in (("Frame 2020 extrusions", F.frame_members() + F.tophat_members()),
                       ("Gantry 2020 X beam", F.gantry_members()),
                       ("Bed frame 2020 extrusions", F.bed_members())):
        fr = cq.Assembly(name=title)
        for nm, L, wp in mem:
            fr.add(wp, name=f"2020 {L:g}mm - {nm}", color=cq.Color(*SILVER))
        root.add(fr, name=title)
    os.makedirs(outdir, exist_ok=True)
    fn = os.path.join(outdir, "V0.2R1_2020_Master_Assembly.step")
    root.save(fn)
    print("wrote", fn, "missing:", missing)
    return fn


# ------------------------------------------------------------------ STL export
def planar_down_area(s, axis, sign):
    """Area of planar faces whose outward normal is -(sign*axis) and that lie at the extreme (bed)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Plane
    from OCP.BRepLProp import BRepLProp_SLProps
    b = bbox(s)
    ext = b[axis] if sign > 0 else b[axis + 3]
    area = 0.0
    e = TopExp_Explorer(s, TopAbs_FACE)
    while e.More():
        f = TopoDS.Face_s(e.Current())
        ad = BRepAdaptor_Surface(f)
        if ad.GetType() == GeomAbs_Plane:
            pl = ad.Plane()
            n = pl.Axis().Direction()
            nv = np.array([n.X(), n.Y(), n.Z()])
            if f.Orientation() == TopAbs_REVERSED:
                nv = -nv
            want = np.zeros(3)
            want[axis] = -sign
            loc = pl.Location()
            c = [loc.X(), loc.Y(), loc.Z()][axis]
            if np.dot(nv, want) > 0.999 and abs(c - ext) < 0.05:
                p = GProp_GProps()
                BRepGProp.SurfaceProperties_s(f, p)
                area += p.Mass()
        e.Next()
    return area


def print_orient(s):
    """Rotate so the largest flat extreme face is on the bed (z=0), centred at origin."""
    best = None
    for axis in range(3):
        for sign in (+1, -1):
            a = planar_down_area(s, axis, sign)
            if best is None or a > best[0] + 1e-6:
                best = (a, axis, sign)
    _, axis, sign = best
    # rotation taking direction -(sign*axis) to -Z
    if axis == 2:
        t = s if sign > 0 else rotate(s, (0, 0, 0), (1, 0, 0), 180)
    elif axis == 0:
        t = rotate(s, (0, 0, 0), (0, 1, 0), -90 if sign > 0 else 90)
    else:
        t = rotate(s, (0, 0, 0), (1, 0, 0), 90 if sign > 0 else -90)
    b = bbox(t)
    return translate(t, (-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def rotate_matrix(s, R):
    """Apply the 3x3 rotation R (about the origin) to shape s."""
    from OCP.gp import gp_Trsf
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    t = gp_Trsf()
    R = np.asarray(R, float)
    t.SetValues(R[0, 0], R[0, 1], R[0, 2], 0.0, R[1, 0], R[1, 1], R[1, 2], 0.0, R[2, 0], R[2, 1], R[2, 2], 0.0)
    return BRepBuilderAPI_Transform(s, t, True).Shape()


_PO = None


def orient_for(stem, s):
    """Official Voron orientation when official_orient.py matched the part (print_orient.json, rotation from
    assembly to the official STL frame); else ORIENT_OVERRIDE (a down direction in assembly coordinates, set
    where the slicer showed another side prints better); else the largest flat face down."""
    global _PO
    if _PO is None:
        fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), "print_orient.json")
        _PO = json.load(open(fn)) if os.path.exists(fn) else {}
    down = ORIENT_OVERRIDE.get(stem)
    if down is not None:
        R = _rot_down(down)
    elif stem in _PO:
        R = np.asarray(_PO[stem]["R"], float)
    else:
        return print_orient(s), "flat face"
    c = bbox(s)
    t = rotate_matrix(translate(s, (-(c[0] + c[3]) / 2, -(c[1] + c[4]) / 2, -(c[2] + c[5]) / 2)), R)
    b = bbox(t)
    return translate(t, (-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2])), ("override" if down is not None else "official")


def _rot_down(d):
    """Rotation taking assembly direction d (a unit axis) to -Z."""
    d = np.asarray(d, float)
    z = np.array([0, 0, -1.0])
    if np.allclose(d, z):
        return np.eye(3)
    if np.allclose(d, -z):
        return np.diag([1.0, -1.0, -1.0])
    v = np.cross(d, z)
    c = float(np.dot(d, z))
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


# stem -> down direction in assembly coords, where the official STL is split differently from the model
ORIENT_OVERRIDE = {
    "Display_Mounts_2020_left": (0, 1, 0),      # official Display_Mount_Left/Right: rear face down
    "Display_Mounts_2020_right": (0, 1, 0),
}

RENAME = {"M2 Hex Adapter": "M2 Nut Strip", "Cam Lock": "Idler Cam Lock"}


def shape_key(s):
    b = bbox(s)
    dims = sorted([b[3] - b[0], b[4] - b[1], b[5] - b[2]])
    return (round(volume(s) / 5.0), tuple(round(v * 2) for v in dims))


def nice(nm):
    nm = re.sub(r"(\s*\(\d+\))+$", "", nm).strip()
    for k, v in RENAME.items():
        if nm.startswith(k):
            nm = v
    return nm


def export_stls(outdir):
    """Export every printed part whose geometry differs from stock (moving it doesn't count).
    Geometrically identical instances share one file."""
    import newparts as NP
    I = index()
    plan = {d["i"]: d for d in json.load(open(os.path.join(OUT, "plan.json")))}
    cols = json.load(open(os.path.join(ROOT, "work", "parts", "colors_raw.json")))
    stl_dir = os.path.join(outdir, "STLs")
    step_dir = os.path.join(outdir, "STEP_parts")
    for dd in (stl_dir, step_dir):
        os.makedirs(dd, exist_ok=True)
        for f in os.listdir(dd):
            os.remove(os.path.join(dd, f))
    groups = collections.OrderedDict()
    unchanged = collections.Counter()
    for r in I:
        d = plan[r["i"]]
        if d["kind"] not in ("warp", "xy", "cam", "strip", "bed", "deck", "midpanel") and \
                not (d["kind"] == "bed_hw" and "Printed Parts" in r["path"]):
            continue
        p = r["path"]
        if "Hardware" in p or "Electronics" in p or "Filament Spool" in p:
            continue
        nm = clean_name(leaf_name(p))
        if d["kind"] == "xy" and not any(k in nm for k in ("Upper", "Lower", "Spacers")):
            continue
        s = load(os.path.join(OUT, f"{r['i']:04d}.brep"))
        if d["kind"] in ("warp", "xy", "bed", "bed_hw") and shape_key(s) == shape_key(load(r)):
            unchanged[nice(nm)] += 1
            continue
        is_panel = "Panel" in nm and "Clip" not in nm
        groups.setdefault(((shape_key(s), nice(nm)), is_panel), []).append((nice(nm), s, cols[r["i"]], d["kind"]))
    # new parametric part with no stock counterpart
    ins = NP.deck_slot_insert(100.0).val().wrapped
    groups[("deck_insert", False)] = [("Deck Panel Slot Insert", ins, None, "new")] * 6
    report, used = [], collections.Counter()
    orient_used = {}
    for (key, is_panel), inst in groups.items():
        names = sorted({n for n, _, _, _ in inst}, key=len)
        nm = names[0]
        used[nm] += 1
        if used[nm] > 1:
            nm = f"{nm} {chr(ord('A') + used[nm] - 1)}"   # same name, different geometry (mirror / variant)
        s0, c0, kind = inst[0][1], inst[0][2], inst[0][3]
        accent = c0 is not None and c0[0] > 0.3 and c0[1] < 0.15
        fname = re.sub(r"[^A-Za-z0-9]+", "_", nm).strip("_") + "_2020"
        if is_panel:
            save_step(s0, os.path.join(step_dir, fname + ".step"))
        else:
            fname = ("[a]_" if accent else "") + fname
            ss = solids(s0)
            pieces = [(fname, s0)]
            if len(ss) == 2:                               # two bodies: printed as two files
                from OCP.BRepExtrema import BRepExtrema_DistShapeShape
                d = BRepExtrema_DistShapeShape(ss[0], ss[1]); d.Perform()
                if d.Value() < 1e-3:                       # halves that touch (side skirts): front / rear
                    ss = sorted(ss, key=lambda x: (bbox(x)[1] + bbox(x)[4]))
                    pieces = [(fname + "_front_half", ss[0]), (fname + "_rear_half", ss[1])]
                else:                                      # a left/right pair (display mounts)
                    ss = sorted(ss, key=lambda x: (bbox(x)[0] + bbox(x)[3]))
                    pieces = [(fname + "_left", ss[0]), (fname + "_right", ss[1])]
            for fn_i, piece in pieces:
                o, how_o = orient_for(fn_i, piece)
                orient_used[fn_i] = how_o
                save_step(o, os.path.join(step_dir, fn_i + ".step"))
                wt, how = write_stl(o, os.path.join(stl_dir, fn_i + ".stl"), step_copy=os.path.join(step_dir, fn_i + ".step"))
                if not wt:
                    print(f"WARN STL not watertight: {fn_i}", flush=True)
                elif how != (0.02, 0.3):
                    print(f"  {fn_i}: watertight with mesh setting {how}", flush=True)
            if len(pieces) == 2:
                fname = f"{pieces[0][0]} + {pieces[1][0]}"
        b = bbox(s0)
        report.append({"name": nm, "file": fname, "qty": len(inst), "panel": is_panel, "kind": kind,
                       "aliases": names, "size_mm": [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)],
                       "instances_congruent": True,
                       "print_orientation": sorted({orient_used.get(f) for f in fname.split(" + ")} - {None})})
    report.sort(key=lambda x: (x["panel"], x["name"]))
    json.dump({"exported": report, "unchanged_stock": dict(unchanged)}, open(os.path.join(os.makedirs(os.path.join(outdir, "docs"), exist_ok=True) or outdir, "docs", "parts_report.json"), "w"), indent=1)
    print(len(report), "unique changed parts exported;", sum(unchanged.values()), "instances unchanged (stock STL):", sorted(unchanged))
    return report


def save_step(s, fn):
    cq.exporters.export(cq.Workplane().add(cq.Shape(s)), fn)


if __name__ == "__main__":
    outdir = sys.argv[1]
    if "--stl-only" not in sys.argv:
        build_assembly(outdir)
    if "--step-only" not in sys.argv:
        export_stls(outdir)
