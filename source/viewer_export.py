"""Lightweight viewing copy of the assembly: one GLB (opens in a browser, Blender, Windows 3D Viewer,
macOS Preview/Quick Look via Reality Converter) instead of the 700 MB STEP. Coarse tessellation, one mesh per
colour per top-level group and per state (node name "group|new|rrggbb" for parts reshaped or made for 2020,
"group|stock|rrggbb" for parts only moved or untouched), fasteners kept.

usage: python -I viewer_export.py OUTDIR
"""
import sys, os, json, collections
os.environ.setdefault("MMGT_OPT", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import multiprocessing as mp
from vlib import load, index, mesh, ROOT

OUT = os.path.join(ROOT, "work", "out")
SILVER = (0.72, 0.73, 0.76)
# plan kinds whose geometry was reshaped or newly made for 2020 (the viewer can highlight them)
MODIFIED = {"warp", "xy", "cam", "strip", "bed", "deck", "midpanel", "new", "m5", "tophat_cam_screw"}
HW = ("BHCS", "SHCS", "FHCS", "Hexnut", "Hex Nut", "Nut", "Washer", "Insert", "Self Tap", "Screw", "Pin", "Magnet")


def _job(args):
    i, path, col, kind = args
    s = load(os.path.join(OUT, f"{i:04d}.brep"))
    leaf = path.split("/")[-1]
    tol = 0.5 if any(h in leaf for h in HW) or "Leadscrew" in path or "Belt" in path else 0.2
    try:
        V, F = mesh(s, tol, angle=0.8)
    except Exception:
        return i, None, None, col, path
    return i, V.astype(np.float32), F.astype(np.int32), col, path


def main():
    import trimesh
    outdir = sys.argv[1]
    I = index()
    plan = {d["i"]: d for d in json.load(open(os.path.join(OUT, "plan.json")))}
    cols = json.load(open(os.path.join(ROOT, "work", "parts", "colors_raw.json")))
    jobs = []
    for r in I:
        d = plan.get(r["i"])
        if d is None or d["kind"] == "drop" or not os.path.exists(os.path.join(OUT, f"{r['i']:04d}.brep")):
            continue
        c = cols[r["i"]] or [0.6, 0.6, 0.6]
        if d["kind"] in ("m5", "tophat_cam_screw"):
            c = [0.05, 0.05, 0.05]
        jobs.append((r["i"], r["path"], tuple(round(v, 3) for v in c), d["kind"]))
    buckets = collections.defaultdict(list)          # (group, colour) -> [(V, F)]
    with mp.get_context("spawn").Pool(3, maxtasksperchild=80) as pool:
        for i, V, F, col, path in pool.imap_unordered(_job, jobs, chunksize=8):
            if V is None or len(F) == 0:
                continue
            grp = path.split("/")[0].split(":")[0]
            mod = "new" if plan[i]["kind"] in MODIFIED else "stock"
            buckets[(grp, col, mod)].append((V, F))
    import frame2020 as Fr
    from vlib import mesh as m_
    for nm, L, wp in Fr.frame_members() + Fr.tophat_members() + Fr.gantry_members() + Fr.bed_members():
        V, F = m_(wp.val().wrapped, 0.1, angle=0.6)
        buckets[("Frame 2020 extrusions", SILVER, "new")].append((V.astype(np.float32), F.astype(np.int32)))
    scene = trimesh.Scene()
    ntri = 0
    for (grp, col, mod), lst in sorted(buckets.items()):
        Vs, Fs, off = [], [], 0
        for V, F in lst:
            Vs.append(V); Fs.append(F + off); off += len(V)
        V = np.concatenate(Vs) / 1000.0           # glTF is in metres
        F = np.concatenate(Fs)
        tm = trimesh.Trimesh(V, F, process=False)
        rgba = np.array([*col, 1.0]) * 255
        tm.visual = trimesh.visual.ColorVisuals(tm, face_colors=np.tile(rgba.astype(np.uint8), (len(F), 1)))
        mat = trimesh.visual.material.PBRMaterial(baseColorFactor=[*col, 1.0], metallicFactor=0.1 if col != SILVER else 0.6,
                                                  roughnessFactor=0.6)
        tm.visual = trimesh.visual.TextureVisuals(material=mat)
        nm = f"{grp}|{mod}|{'%02x%02x%02x' % tuple(int(round(c * 255)) for c in col)}"
        scene.add_geometry(tm, node_name=nm, geom_name=nm)
        ntri += len(F)
    # z-up (CAD) -> y-up (glTF)
    scene.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    os.makedirs(os.path.join(outdir, "docs", "viewer"), exist_ok=True)
    fn = os.path.join(outdir, "docs", "viewer", "model.glb")
    # vertex normals: each B-rep face has its own vertices, so shading is smooth within a face and sharp at
    # its edges. Without them the viewer's lighting has nothing to work with and every surface renders black.
    scene.export(fn, include_normals=True)
    print(f"wrote {fn}: {os.path.getsize(fn) / 1e6:.1f} MB, {ntri / 1e6:.2f} M triangles, {len(buckets)} meshes")


if __name__ == "__main__":
    main()
