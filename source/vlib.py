"""Shared OCC helpers for the V0 1515->2020 conversion."""
import json, os
import numpy as np
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Shape, TopoDS_Compound
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Pnt, gp_Vec, gp_Dir, gp_Pln, gp_Trsf, gp_Ax1
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakePrism
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform, BRepBuilderAPI_MakeFace
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.TopTools import TopTools_ListOfShape

ROOT = os.path.dirname(os.path.abspath(__file__))
PARTS = os.path.join(ROOT, "work", "parts")
_index = None


def index():
    global _index
    if _index is None:
        _index = json.load(open(os.path.join(PARTS, "index.json")))
    return _index


def find(substr, exclude=()):
    return [r for r in index() if substr in r["path"] and not any(e in r["path"] for e in exclude)]


def load(rec_or_file):
    fn = rec_or_file["file"] if isinstance(rec_or_file, dict) else rec_or_file
    s = TopoDS_Shape()
    BRepTools.Read_s(s, os.path.join(PARTS, fn) if not os.path.isabs(fn) else fn, BRep_Builder())
    return s


def save(shape, path):
    BRepTools.Write_s(shape, path)


def bbox(s):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(s, b, False, False)
    if b.IsVoid():
        return np.array([1e30, 1e30, 1e30, -1e30, -1e30, -1e30])
    return np.array(b.Get())


def volume(s):
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, p)
    return p.Mass()


def compound(shapes):
    c = TopoDS_Compound()
    bb = BRep_Builder()
    bb.MakeCompound(c)
    for s in shapes:
        bb.Add(c, s)
    return c


def box(x0, y0, z0, x1, y1, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def translate(s, v):
    t = gp_Trsf()
    t.SetTranslation(gp_Vec(*v))
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def rotate(s, axis_pt, axis_dir, deg):
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(*axis_pt), gp_Dir(*axis_dir)), np.radians(deg))
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def _bool(cls, a, b):
    op = cls()
    la, lb = TopTools_ListOfShape(), TopTools_ListOfShape()
    la.Append(a)
    lb.Append(b)
    op.SetArguments(la)
    op.SetTools(lb)
    op.SetFuzzyValue(1e-4)
    op.Build()
    if not op.IsDone():
        raise RuntimeError(f"{cls.__name__} failed")
    return op.Shape()


def common(a, b):
    return _bool(BRepAlgoAPI_Common, a, b)


def fuse(a, b):
    return _bool(BRepAlgoAPI_Fuse, a, b)


def cut(a, b):
    return _bool(BRepAlgoAPI_Cut, a, b)


def clean(s):
    try:
        u = ShapeUpgrade_UnifySameDomain(s, True, True, True)
        u.Build()
        return u.Shape()
    except Exception:
        return s


BIG = 2000.0


def halfspace(axis, c, side):
    """Box covering coordinate `axis` >= c (side=+1) or <= c (side=-1)."""
    lo, hi = [-BIG] * 3, [BIG] * 3
    if side > 0:
        lo[axis] = c
    else:
        hi[axis] = c
    return box(*lo, *hi)


def stretch(s, axis, c, d, region=None):
    """Cut s at plane coord[axis]=c, move the + side by d (d>0 grows, d<0 shrinks).

    Growing fills the gap with a prism of the cross-section at the plane.
    Shrinking removes the slab [c, c+|d|] (it must be prismatic there).
    `region` (x0,y0,z0,x1,y1,z1) limits the operation; geometry outside it is untouched.
    """
    vec = [0.0, 0.0, 0.0]
    vec[axis] = d
    if region is not None:
        reg = box(*region)
        inside = common(s, reg)
        outside = cut(s, reg)
        return clean(fuse(outside, stretch(inside, axis, c, d))) if volume(outside) > 1e-6 else stretch(inside, axis, c, d)
    if d >= 0:
        lo = common(s, halfspace(axis, c, -1))
        hi = translate(common(s, halfspace(axis, c, +1)), vec)
        lo_ = [-BIG] * 3
        hi_ = [BIG] * 3
        lo_[axis] = c - 1e-3
        hi_[axis] = c + 1e-3
        sliver = common(s, box(*lo_, *hi_))
        # cross-section faces at the plane: take the faces of the sliver lying on the plane c-1e-3
        slab = section_prism(s, axis, c, d)
        out = fuse(fuse(lo, hi), slab) if slab is not None else fuse(lo, hi)
        return clean(out)
    else:
        lo = common(s, halfspace(axis, c, -1))
        hi = translate(common(s, halfspace(axis, c - d, +1)), vec)
        return clean(fuse(lo, hi))


def section_prism(s, axis, c, d):
    n = [0, 0, 0]
    n[axis] = 1
    pln = gp_Pln(gp_Pnt(*[c if i == axis else 0 for i in range(3)]), gp_Dir(*n))
    face = BRepBuilderAPI_MakeFace(pln, -BIG, BIG, -BIG, BIG).Face()
    sec = common(s, face)
    if bbox(sec)[0] > 1e20:
        return None
    vec = [0.0, 0.0, 0.0]
    vec[axis] = d
    return BRepPrimAPI_MakePrism(sec, gp_Vec(*vec)).Shape()


def solids(s):
    out = []
    e = TopExp_Explorer(s, TopAbs_SOLID)
    while e.More():
        out.append(e.Current())
        e.Next()
    return out


def mesh(s, tol=0.1, angle=0.3, clean_first=False):
    """Return (verts Nx3, faces Mx3) triangulation."""
    if clean_first:
        BRepTools.Clean_s(s)
    BRepMesh_IncrementalMesh(s, tol, False, angle, True)
    V, F, off = [], [], 0
    e = TopExp_Explorer(s, TopAbs_FACE)
    while e.More():
        f = TopoDS.Face_s(e.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr = loc.Transformation()
            n = tri.NbNodes()
            for i in range(1, n + 1):
                p = tri.Node(i).Transformed(tr)
                V.append((p.X(), p.Y(), p.Z()))
            rev = f.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                F.append((off + a - 1, off + c - 1, off + b - 1) if rev else (off + a - 1, off + b - 1, off + c - 1))
            off += n
        e.Next()
    return np.array(V, float), np.array(F, int)


STL_LADDER = ((0.02, 0.3), (0.03, 0.4), (0.025, 0.35), (0.015, 0.25), (0.04, 0.4), (0.05, 0.5))


def _clean_mesh(V, F):
    import trimesh
    m = trimesh.Trimesh(V, F, process=True)
    m.update_faces(m.nondegenerate_faces())
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    return m


def write_stl(s, path, tol=0.02, step_copy=None):
    """Watertight STL: OCC's mesher occasionally leaves a face untriangulated (small cones in the stock model),
    which opens a hole. Try a short ladder of deflection/angle settings (and ShapeFix as a last resort), drop
    degenerate/duplicate triangles, and keep the first watertight result. Returns (watertight, setting)."""
    from OCP.ShapeFix import ShapeFix_Shape
    best = None
    ladder = ((tol, 0.3),) + tuple(x for x in STL_LADDER if x != (tol, 0.3))
    def attempts():
        for t, a in ladder:
            yield s, t, a
        if step_copy:                                       # STEP write/read rebuilds edges and tolerances
            from OCP.STEPControl import STEPControl_Reader
            r = STEPControl_Reader(); r.ReadFile(step_copy); r.TransferRoots(); rs = r.OneShape()
            for t, a in ladder:
                yield rs, t, a
        sf = ShapeFix_Shape(s); sf.Perform(); fixed = sf.Shape()
        for t, a in ladder:
            yield fixed, t, a
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    import trimesh, meshrepair as MR
    for sh, t, a in attempts():
        sh = BRepBuilderAPI_Copy(sh, True, False).Shape()     # fresh TShapes: no triangulation shared with other copies
        m = _clean_mesh(*mesh(sh, t, a, clean_first=True))
        if not m.is_watertight:                           # exact repairs: T-junction splits, skipped-face fills
            V2, F2 = MR.fix_tjunctions(m.vertices, m.faces)
            V2, F2, _, _ = MR.fill_face_holes(sh, V2, F2)
            m2 = trimesh.Trimesh(V2, F2, process=True)
            if m2.is_watertight and m2.is_winding_consistent:
                m = m2
        if m.is_watertight:
            if m.volume < 0:
                m.invert()
            m.export(path)
            return True, (t, a)
        if best is None:
            best = m
    # last resort: MeshFix on the best mesh, accepted only if it stays on the original surface
    rep = meshfix_checked(best)
    if rep is not None:
        rep.export(path)
        return True, "meshfix"
    best.export(path)
    return False, None


def meshfix_checked(m, max_dev=0.05, max_dvol=0.002):
    """MeshFix repair of a nearly-closed mesh. Returns the repaired trimesh, or None if the repair moved the
    surface more than max_dev mm (sampled both ways) or changed the volume by more than max_dvol (relative)."""
    import pymeshfix, trimesh
    from trimesh.proximity import ProximityQuery
    v, f = pymeshfix.clean_from_arrays(np.asarray(m.vertices), np.asarray(m.faces))
    r = trimesh.Trimesh(v, f, process=True)
    if not r.is_watertight or len(r.faces) == 0:
        return None
    if r.volume < 0:
        r.invert()
    ref = abs(m.volume) if abs(m.volume) > 0 else r.volume
    if abs(r.volume - ref) / ref > max_dvol:
        return None
    rng = np.random.default_rng(0)
    d1 = np.abs(ProximityQuery(m).signed_distance(r.sample(4000, seed=1)))
    d2 = np.abs(ProximityQuery(r).signed_distance(np.asarray(m.vertices)[rng.choice(len(m.vertices), min(4000, len(m.vertices)), replace=False)]))
    if max(d1.max(), d2.max()) > max_dev:
        return None
    return r


def render_focus(items, path, focus, views=((30, 25),), size=(800, 800), labels=None, clip=True, edges=False):
    """Orthographic render looking at focus box (x0,y0,z0,x1,y1,z1); views are (azimuth, elevation) degrees.
    azimuth 0 = looking from +X toward -X... measured from +X axis counter-clockwise; elevation from horizontal."""
    import pyvista as pv
    f = np.array(focus, float)
    c = (f[:3] + f[3:]) / 2
    r = np.linalg.norm(f[3:] - f[:3]) / 2
    n = len(views)
    pl = pv.Plotter(off_screen=True, shape=(1, n), window_size=(size[0] * n, size[1]))
    meshes = []
    pad = np.array([-1, -1, -1, 1, 1, 1]) * 0.5
    for it in items:
        s, col = it[0], it[1]
        op = it[2] if len(it) > 2 else 1.0
        bb = bbox(s)
        if np.any(bb[:3] > f[3:]) or np.any(bb[3:] < f[:3]):
            continue
        if clip and (np.any(bb[:3] < f[:3] - 1) or np.any(bb[3:] > f[3:] + 1)):
            s = common(s, box(*(f + pad)))
        V, F = mesh(s, 0.1)
        if len(F) == 0:
            continue
        m = pv.PolyData(V, np.hstack([np.full((len(F), 1), 3), F]).ravel())
        meshes.append((m, col, op))
    for k, (az, el) in enumerate(views):
        pl.subplot(0, k)
        for m, col, op in meshes:
            pl.add_mesh(m, color=col, opacity=op, show_edges=edges, edge_color="black", line_width=0.3)
        a, e = np.radians(az), np.radians(el)
        d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
        up = (0, 0, 1) if abs(el) < 89 else (0, 1, 0)
        pl.camera_position = [tuple(c + d * r * 6), tuple(c), up]
        pl.enable_parallel_projection()
        pl.camera.parallel_scale = r * 1.05
        pl.add_axes()
        pl.add_text(f"az{az} el{el}" if labels is None else labels[k], font_size=9)
    pl.screenshot(path)
    pl.close()
    return path


def render(items, path, views=("iso",), size=(1000, 800), labels=None, zoom=1.0):
    """items: list of (shape, color[, opacity]). Writes one PNG with one subplot per view."""
    import pyvista as pv
    pv.OFF_SCREEN = True
    n = len(views)
    pl = pv.Plotter(off_screen=True, shape=(1, n), window_size=(size[0] * n, size[1]))
    meshes = []
    for it in items:
        s, col = it[0], it[1]
        op = it[2] if len(it) > 2 else 1.0
        V, F = mesh(s, 0.2)
        if len(F) == 0:
            continue
        m = pv.PolyData(V, np.hstack([np.full((len(F), 1), 3), F]).ravel())
        meshes.append((m, col, op))
    for k, v in enumerate(views):
        pl.subplot(0, k)
        for m, col, op in meshes:
            pl.add_mesh(m, color=col, opacity=op, smooth_shading=False, show_edges=False)
        pl.add_axes()
        if isinstance(v, str):
            {"iso": pl.view_isometric, "xy": pl.view_xy, "xz": pl.view_xz, "yz": pl.view_yz,
             "top": pl.view_xy, "front": pl.view_xz, "side": pl.view_yz}[v]()
            if v in ("front",):
                pass
        else:
            pl.camera_position = "iso"
            pl.camera.azimuth, pl.camera.elevation = v
            pl.view_isometric()
            pl.camera.azimuth = v[0]
            pl.camera.elevation = v[1]
        pl.camera.zoom(zoom)
        pl.add_text(str(v) if labels is None else labels[k], font_size=10)
    pl.screenshot(path)
    pl.close()
    return path
