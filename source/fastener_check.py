"""Fastener engagement check: does every screw, insert and nut keep the plastic around it?

The interference check (qa.py) only sees parts that collide. A stretch plane that passes through a hole
turns it into a slot: nothing collides, but a self-tapper has nothing to bite and a nut can spin.
For every (hardware, printed part) pair that engages in stock, this compares the plastic inside a sleeve
around the hardware (its bounding cylinder + 1 mm) in stock and in the 2020 build. A loss means the hole
or trap opened up; a gain means the part now crowds the hardware.

usage: python -I fastener_check.py [out.json]
"""
import sys, os, json, math
os.environ.setdefault("MMGT_OPT", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import multiprocessing as mp

OUT = os.path.join(ROOT, "work", "out")
HW_KEYS = ("BHCS", "SHCS", "FHCS", "Self Tap", "Threaded Insert", "Hexnut", "Hex Nut", "Heatset", "Heat Set")
SKIN = 1.0
_T = None


def tree():
    global _T
    if _T is None:
        _T = json.load(open(os.path.join(ROOT, "work", "tree.json")))
    return _T


def is_hw(path):
    leaf = path.split("/")[-1]
    return any(w in path for w in ("/Hardware", "Hardware (")) or any(
        w in leaf for w in ("BHCS", "SHCS", "FHCS", "Hexnut", "Hex Nut", "Threaded Insert", "Self Tap", "Nut", "Washer",
                            "Magnet", "Bearing", "Nema", "Pulley", "PCB", "Microswitch", "Fan", "Spring", "Revo"))


def new_shape(i):
    f = os.path.join(OUT, f"{i:04d}.brep")
    return load(f) if os.path.exists(f) else None


def axis_frame(s):
    """(centre, unit axis, half length, radius) of a fastener: axis = least-inertia principal direction."""
    V, F = mesh(s, 0.05)
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, p)
    c = p.CentreOfMass()
    c = np.array([c.X(), c.Y(), c.Z()])
    M = p.MatrixOfInertia()
    I = np.array([[M.Value(r, k) for k in (1, 2, 3)] for r in (1, 2, 3)])
    w, vec = np.linalg.eigh(I)
    # a rod has one small and two equal large moments; a nut/insert disc has one LARGE and two equal small:
    # take the eigenvector whose eigenvalue is the odd one out
    gaps = [abs(w[0] - w[1]) + abs(w[0] - w[2]), abs(w[1] - w[0]) + abs(w[1] - w[2]), abs(w[2] - w[0]) + abs(w[2] - w[1])]
    u = vec[:, int(np.argmax(gaps))]
    d = V - c
    t = d @ u
    rad = np.linalg.norm(d - np.outer(t, u), axis=1)
    mid = c + u * (t.max() + t.min()) / 2
    return mid, u, (t.max() - t.min()) / 2, rad.max()


def sleeve(mid, u, half, r):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    base = mid - u * half
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*base), gp_Dir(*u)), r + SKIN, 2 * half).Shape()


def _job(args):
    h, parts = args
    T = tree()
    res = []
    try:
        hs, hn = load(index()[h]), new_shape(h)
        if hn is None:
            return h, res, "no new shape"
        fs, fn = axis_frame(hs), axis_frame(hn)
        sl_s, sl_n = sleeve(*fs), sleeve(*fn)
        hs_b, hn_b = bbox(sl_s), bbox(sl_n)
        for j in parts:
            ps = load(index()[j])
            if not all(hs_b[k] < bbox(ps)[k + 3] and bbox(ps)[k] < hs_b[k + 3] for k in range(3)):
                continue
            vs = volume(common(ps, sl_s))
            if vs < 1.0:
                continue
            pn = new_shape(j)
            if pn is None:
                continue
            vn = volume(common(pn, sl_n))
            res.append((j, round(vs, 2), round(vn, 2)))
    except Exception as e:  # noqa
        return h, res, "ERR " + repr(e)[:120]
    return h, res, ""


def main():
    out_json = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "work", "fastener_check.json")
    T = tree()
    I = index()
    hw = [r["i"] for r in I if any(k in r["path"].split("/")[-1] for k in HW_KEYS)
          and os.path.exists(os.path.join(OUT, f"{r['i']:04d}.brep"))]
    printed = [r["i"] for r in I if not is_hw(r["path"]) and "Extrusions" not in r["path"]
               and "Panel" not in r["path"].split("/")[-1] and os.path.exists(os.path.join(OUT, f"{r['i']:04d}.brep"))]
    pb = {j: np.array(I[j]["bbox"]) for j in printed}
    jobs = []
    for h in hw:
        hb = np.array(I[h]["bbox"])
        cand = [j for j in printed if all(hb[k] - 1.5 < pb[j][k + 3] and pb[j][k] < hb[k + 3] + 1.5 for k in range(3))]
        if cand:
            jobs.append((h, cand))
    print(f"{len(jobs)} fasteners, {sum(len(c) for _, c in jobs)} candidate pairs", flush=True)
    rows = []
    with mp.get_context("spawn").Pool(3, maxtasksperchild=25) as pool:
        for n, (h, res, err) in enumerate(pool.imap_unordered(_job, jobs, chunksize=2)):
            if err:
                print("  ", h, err, flush=True)
            for j, vs, vn in res:
                rows.append({"hw": h, "part": j, "stock": vs, "new": vn, "loss": round(vs - vn, 2),
                             "hw_path": I[h]["path"], "part_path": I[j]["path"]})
            if n % 100 == 0:
                print(f"  {n}/{len(jobs)}", flush=True)
    json.dump(rows, open(out_json, "w"), indent=1)
    bad = [r for r in rows if abs(r["loss"]) > max(0.5, 0.04 * r["stock"])]
    print(f"== {len(rows)} engaged pairs; {len(bad)} changed by > max(0.5 mm3, 4%)")
    for r in sorted(bad, key=lambda r: -abs(r["loss"])):
        print(f"  {r['loss']:+8.2f} ({r['stock']:.1f} -> {r['new']:.1f})  {r['hw']:4d} {r['hw_path'][-45:]:45s} | {r['part']:4d} {r['part_path'][-45:]}")


if __name__ == "__main__":
    main()
