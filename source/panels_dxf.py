"""Panel DXFs for laser/router cutting: for every panel STEP in OUTDIR/STEP_parts (panels have no STL), take the
largest planar face (outline + all cut-outs), lay it flat in XY with its lower-left corner at the origin, and
write OUTDIR/DXF/<name>.dxf (mm). Prints size and hole count per panel; checks the face area against
volume / thickness.
usage: panels_dxf.py OUTDIR"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cadquery as cq
from vlib import *
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_WIRE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.gp import gp_Trsf, gp_Ax3, gp_Pnt, gp_Dir
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform


def largest_plane(s):
    best = None
    e = TopExp_Explorer(s, TopAbs_FACE)
    while e.More():
        f = TopoDS.Face_s(e.Current())
        a = BRepAdaptor_Surface(f)
        if a.GetType() == GeomAbs_Plane:
            g = GProp_GProps(); BRepGProp.SurfaceProperties_s(f, g)
            if best is None or g.Mass() > best[0]:
                best = (g.Mass(), f, a.Plane())
        e.Next()
    return best


def main(outdir):
    stl = {os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(outdir, "STLs", "*.stl"))}
    os.makedirs(os.path.join(outdir, "DXF"), exist_ok=True)
    for f in sorted(glob.glob(os.path.join(outdir, "STEP_parts", "*.step"))):
        name = os.path.splitext(os.path.basename(f))[0]
        if name in stl or "Panel" not in name:
            continue
        s = cq.importers.importStep(f).val().wrapped
        area, face, pl = largest_plane(s)
        ax = pl.Position()
        n = np.array([ax.Direction().X(), ax.Direction().Y(), ax.Direction().Z()])
        # which side is material? probe just off the face centroid
        from OCP.BRepClass3d import BRepClass3d_SolidClassifier
        from OCP.TopAbs import TopAbs_IN
        g = GProp_GProps(); BRepGProp.SurfaceProperties_s(face, g); c = g.CentreOfMass()
        c = np.array([c.X(), c.Y(), c.Z()])
        inward = -n if BRepClass3d_SolidClassifier(s, gp_Pnt(*(c - 0.3 * n)), 1e-6).State() == TopAbs_IN else n
        # thin slab 1.5 mm inside the face: its cut face is the full outline with every cut-out
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
        from OCP.gp import gp_Pln, gp_Vec
        p0 = c + 1.5 * inward
        sf = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(*p0), gp_Dir(*inward)), -600, 600, -600, 600).Face()
        slab = BRepPrimAPI_MakePrism(sf, gp_Vec(*(inward * 0.01))).Shape()
        sec = common(s, slab)
        _, face2, _ = largest_plane(sec)
        t = gp_Trsf(); t.SetTransformation(gp_Ax3(gp_Pnt(*p0), gp_Dir(*inward), ax.XDirection()))   # global -> plane coords
        flat = BRepBuilderAPI_Transform(face2, t, True).Shape()
        b = bbox(flat)
        t2 = gp_Trsf(); t2.SetTranslation(gp_Pnt(*b[:3]), gp_Pnt(0, 0, 0))
        flat = BRepBuilderAPI_Transform(flat, t2, True).Shape()
        b = bbox(flat)
        area = GProp_GProps(); BRepGProp.SurfaceProperties_s(face2, area); area = area.Mass()
        nw = 0
        e = TopExp_Explorer(flat, TopAbs_WIRE)
        while e.More():
            nw += 1; e.Next()
        thick = volume(s) / area                           # >3 means the panel has raised features
        out = os.path.join(outdir, "DXF", name + ".dxf")
        cq.exporters.export(cq.Workplane("XY").add(cq.Face(flat)), out, exportType="DXF")
        print(f"{name:32s} {b[3] - b[0]:7.1f} x {b[4] - b[1]:7.1f} mm  cut-outs {nw - 1:3d}  "
              f"thickness from volume/area {thick:.2f} mm (flat {abs(b[5] - b[2]):.3f})", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
