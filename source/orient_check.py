"""For parts that do not slice cleanly as exported: slice the stock part and the 2020 part lying on each of
their six sides, to tell an orientation problem (stock fails the same way) from one the conversion caused.

usage: python -I orient_check.py OUT_JSON name [name ...]     (names as in parts_report.json "name")
"""
import sys, os, json, tempfile, shutil
os.environ.setdefault("MMGT_OPT", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import trimesh
from concurrent.futures import ThreadPoolExecutor
from vlib import load, index, mesh, ROOT
import slice_all as S

SIDES = {"-Z": (0, 0, -1), "+Z": (0, 0, 1), "-X": (-1, 0, 0), "+X": (1, 0, 0), "-Y": (0, -1, 0), "+Y": (0, 1, 0)}


def lay(tm, d):
    """rotate so assembly direction d points down, drop on z=0, centre in xy"""
    R = trimesh.geometry.align_vectors(np.array(d, float), np.array([0, 0, -1.0]))
    m = tm.copy()
    m.apply_transform(R)
    b = m.bounds
    m.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    return m


def run(name):
    I = index()
    rec = [r for r in I if r["path"].split("/")[-1].split(":")[0].strip().rstrip(")").startswith(name)
           and os.path.exists(os.path.join(ROOT, "work", "out", f"{r['i']:04d}.brep"))]
    rec = [r for r in I if r["path"].split("/")[-1].startswith(name + ":") or r["path"].split("/")[-1].startswith(name + " (")]
    rec = rec[0]
    out = {"name": name, "i": rec["i"]}
    d = tempfile.mkdtemp(prefix="orient_")
    try:
        for tag, shp in (("stock", load(rec)), ("new", load(os.path.join(ROOT, "work", "out", f"{rec['i']:04d}.brep")))):
            V, F = mesh(shp, 0.02)
            tm = trimesh.Trimesh(V, F, process=True)
            res = {}
            for side, vec in SIDES.items():
                fn = os.path.join(d, f"{tag}_{side}.stl")
                lay(tm, vec).export(fn)
                r = S.slice_one(fn)
                res[side] = "ok" if r["rc"] == 0 else (r["warnings"][0][:60] if r["warnings"] else f"rc {r['rc']}")
            out[tag] = res
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return out


def main():
    outj, names = sys.argv[1], sys.argv[2:]
    with ThreadPoolExecutor(2) as ex:
        res = list(ex.map(run, names))
    json.dump(res, open(outj, "w"), indent=1)
    for r in res:
        print(f"== {r['name']} ({r['i']})")
        for side in SIDES:
            print(f"   {side}: stock {r['stock'][side][:45]:45s} | new {r['new'][side][:45]}")


if __name__ == "__main__":
    main()
