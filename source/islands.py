"""Layer-by-layer island check: regions of a layer that do not rest on the layer below (what a slicer calls
floating), for a part lying with assembly direction SIDE down.  usage: python -I islands.py i SIDE [stock|new]"""
import sys, os
os.environ.setdefault("MMGT_OPT", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, trimesh
from vlib import load, index, mesh, ROOT
from shapely.geometry import Polygon
from shapely.ops import unary_union
import build as B
SIDES = {"-Z": (0, 0, -1), "+Z": (0, 0, 1), "-X": (-1, 0, 0), "+X": (1, 0, 0), "-Y": (0, -1, 0), "+Y": (0, 1, 0)}

def layers(V, F, h=0.2):
    z0, z1 = V[:, 2].min(), V[:, 2].max()
    out = []
    for z in np.arange(z0 + h / 2, z1, h):
        out.append((z, B._mesh_section_poly(V, F, z)))
    return out

def main():
    i, side, which = int(sys.argv[1]), sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "new")
    s = load(index()[i]) if which == "stock" else load(os.path.join(ROOT, "work", "out", f"{i:04d}.brep"))
    V, F = mesh(s, 0.05)
    R = trimesh.geometry.align_vectors(np.array(SIDES[side], float), np.array([0, 0, -1.0]))[:3, :3]
    Vr = V @ R.T
    L = layers(Vr, F)
    prev = None
    for z, poly in L:
        if prev is not None and not poly.is_empty:
            geoms = getattr(poly, "geoms", [poly])
            for g in geoms:
                sup = g.intersection(prev.buffer(0.45)).area      # slicer-like: overlap with the layer below, 45deg-ish allowance
                if g.area > 0.5 and sup < 0.02 * g.area:
                    c = np.array([g.centroid.x, g.centroid.y, z]) @ R          # back to part coords
                    print(f"floating island at layer z={z - L[0][0]:.1f}: area {g.area:.1f} mm2, part coords ~{np.round(c, 1)}")
            over = poly.difference(prev.buffer(0.29))
            for g in getattr(over, "geoms", [over]):
                if g.area > 3.0:
                    # bridge test: does the overhang touch the previous layer on two opposite sides?
                    ring = g.buffer(0.6).difference(g).intersection(prev.buffer(0.29))
                    nparts = len(getattr(ring, "geoms", [ring])) if not ring.is_empty else 0
                    c = np.array([g.centroid.x, g.centroid.y, z]) @ R
                    b = g.bounds
                    print(f"overhang z={z - L[0][0]:5.1f} area {g.area:6.1f} size {b[2]-b[0]:4.1f}x{b[3]-b[1]:4.1f} anchors {nparts} at ~{np.round(c, 1)}")
        prev = poly if not poly.is_empty else prev
    print("done", which, i, side, len(L), "layers")

main()
