"""Find Voron's own print orientation for every exported part.

The official Voron-0 STLs (git clone of VoronDesign/Voron-0, folder STLs/) come lying in their print
orientation. For each part we export, its STOCK geometry (from the stock STEP) is matched against the
official STLs of similar size under the 24 axis-aligned rotations; the best match gives the rotation from
assembly coordinates to print orientation, which is then applied to the 2020 part (same design, bigger).
Writes print_orient.json: {stl file stem: {"R": 3x3, "official": file, "score_mm": mean surface distance}}.

usage: python -I official_orient.py OFFICIAL_STL_DIR PARTS_REPORT_JSON
"""
import sys, os, json, glob, itertools, re
os.environ.setdefault("MMGT_OPT", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from vlib import load, index, mesh, solids, compound

HERE = os.path.dirname(os.path.abspath(__file__))


def rotations24():
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            R = np.zeros((3, 3))
            for r, (c, s) in enumerate(zip(perm, signs)):
                R[r, c] = s
            if np.linalg.det(R) > 0:
                out.append(R)
    return out


ROTS = rotations24()


def samples(tm, n=4000, seed=0):
    p, _ = trimesh.sample.sample_surface_even(tm, n, seed=seed) if hasattr(trimesh.sample, "sample_surface_even") else trimesh.sample.sample_surface(tm, n)
    return np.asarray(p)


def centred(p, tm):
    b = tm.bounds
    return p - (b[0] + b[1]) / 2


def score(a_pts, b_pts, b_tree):
    d1, _ = b_tree.query(a_pts)
    d2, _ = cKDTree(a_pts).query(b_pts)
    return (d1.mean() + d2.mean()) / 2


def main():
    off_dir, report = sys.argv[1], sys.argv[2]
    rep = json.load(open(report))["exported"]
    offs = []
    for f in glob.glob(os.path.join(off_dir, "**", "*.stl"), recursive=True) + glob.glob(os.path.join(off_dir, "**", "*.STL"), recursive=True):
        if "Multibody" in f:
            continue
        try:
            tm = trimesh.load(f, force="mesh")
        except Exception:
            continue
        if len(tm.faces) == 0:
            continue
        offs.append((f, tm, abs(tm.volume), np.sort(tm.extents)))
    print(len(offs), "official STLs", flush=True)
    import assemble as A
    I = index()
    res = {}
    for e in rep:
        if e.get("panel") or e["kind"] == "new":
            continue
        names = set(e["aliases"])
        recs = [r for r in I if A.nice(A.leaf_name(r["path"]).split(":")[0]) in names
                and not any(h in r["path"] for h in ("/Hardware", "Hardware ("))]
        if not recs:
            print("  no stock record for", e["name"]); continue
        s = load(recs[0])
        V, F = mesh(s, 0.05)
        tm = trimesh.Trimesh(V, F, process=True)
        vol, ext = abs(tm.volume), np.sort(tm.extents)
        pts = centred(samples(tm, 6000), tm)
        best = None                                   # (score, R, file, second-best score for that file)
        for f, otm, ov, oext in offs:
            if not (0.7 < ov / vol < 1.4) or np.any(np.abs(oext - ext) > 0.2 * ext + 2.0):
                continue
            opts = centred(samples(otm, 6000), otm)
            tree = cKDTree(opts)
            sc = sorted(((score(pts @ R.T, opts, tree), k) for k, R in enumerate(ROTS)), key=lambda t: t[0])
            if best is None or sc[0][0] < best[0]:
                best = (sc[0][0], ROTS[sc[0][1]], f, sc[1][0])
        for fstem in e["file"].split(" + "):
            if best is None:
                print(f"  {fstem:45s} no official match", flush=True)
                continue
            sc, R, f, sc2 = best
            ok = sc < 1.2 and sc < 0.75 * sc2
            down = R.T @ np.array([0, 0, -1.0])
            print(f"  {fstem:45s} {'OK ' if ok else 'BAD'} {sc:5.2f} (next {sc2:5.2f}) down={np.round(down).astype(int)}  {os.path.relpath(f, off_dir)}", flush=True)
            if ok:
                res[fstem] = {"R": R.tolist(), "official": os.path.relpath(f, off_dir), "score_mm": round(float(sc), 3),
                              "next_mm": round(float(sc2), 3), "down_in_assembly": down.round().astype(int).tolist()}
    json.dump(res, open(os.path.join(HERE, "print_orient.json"), "w"), indent=1)
    print(len(res), "parts with an official orientation -> print_orient.json")


if __name__ == "__main__":
    main()
