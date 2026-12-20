"""Probe: which stock parts would intersect candidate boxes (fast bbox prefilter + exact boolean)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *

def probe(boxes, skip=(), use_new=False, minv=0.05):
    I = index()
    out = {}
    for name, bx in boxes.items():
        B = box(*bx)
        hits = []
        for r in I:
            b = r["bbox"]
            if any(k in r["path"] for k in skip):
                continue
            if not all(b[k] < bx[k + 3] and b[k + 3] > bx[k] for k in range(3)):
                continue
            s = load(os.path.join(ROOT, "work", "out", f"{r['i']:04d}.brep")) if use_new else load(r)
            v = volume(common(s, B))
            if v > minv:
                hits.append((round(v, 1), r["i"], r["path"][-70:]))
        out[name] = sorted(hits, reverse=True)
    return out

if __name__ == "__main__":
    boxes = json.loads(sys.argv[1])
    skip = json.loads(sys.argv[2]) if len(sys.argv) > 2 else []
    for k, v in probe(boxes, skip).items():
        print("==", k)
        for h in v:
            print("  ", h)
