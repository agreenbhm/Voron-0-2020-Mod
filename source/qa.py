"""Interference QA: changed parts vs 2020 frame, and changed parts vs neighbours (new overlap vs stock overlap)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import frame2020 as F
from concurrent.futures import ProcessPoolExecutor
from build import cyl

OUT = os.path.join(ROOT, "work", "out")


def bb_overlap(a, b, tol=0.0):
    return all(a[k] < b[k + 3] - tol and b[k] < a[k + 3] - tol for k in range(3))


def tapped(m, depth=16.0, r=2.6):
    """Member with its M5 end taps opened up (4.2 bore -> 5 mm thread envelope, 16 mm deep at both ends),
    so a screw threaded into an end tap is not counted as interference but a head or shank anywhere else is."""
    b = bbox(m)
    ax = int(np.argmax(b[3:] - b[:3]))
    c = (b[:3] + b[3:]) / 2
    for end, sgn in ((b[ax], 1), (b[ax + 3], -1)):
        p = c.copy(); p[ax] = end - sgn * 0.5
        u = np.zeros(3); u[ax] = sgn
        m = cut(m, cyl(tuple(p), tuple(u), r, depth + 0.5))
    return m


def frame_shapes():
    return [(nm, tapped(wp.val().wrapped)) for nm, _, wp in
            F.frame_members() + F.tophat_members() + F.gantry_members() + F.bed_members()]


SKIP_FRAME = ("keep",)


_FR = None


def _frame_job(i):
    global _FR
    if _FR is None:
        _FR = [(nm, f, bbox(f)) for nm, f in frame_shapes()]
    fr = [(nm, f) for nm, f, _ in _FR]
    s = load(os.path.join(OUT, f"{i:04d}.brep"))
    b = bbox(s)
    res = []
    for nm, f in fr:
        if not bb_overlap(b, bbox(f)):
            continue
        c = common(s, f)
        v = volume(c)
        if v > 0.5:
            cb = bbox(c)
            res.append((nm, round(v, 1), round(float(min(cb[3:] - cb[:3])), 3)))   # thickness: < 0.1 = face contact
    return i, res


def _pair_job(args):
    i, j = args
    I = index()
    a_new, b_new = load(os.path.join(OUT, f"{i:04d}.brep")), load(os.path.join(OUT, f"{j:04d}.brep"))
    if not bb_overlap(bbox(a_new), bbox(b_new), 0.05):
        return i, j, 0, 0
    vn = volume(common(a_new, b_new))
    vo = volume(common(load(I[i]), load(I[j])))
    return i, j, round(vn, 1), round(vo, 1)


ALTERNATES = [("Filament Runout Sensor Foot (1)", "Rear Right Foot:1"), ("Headless Skirt Insert", "Display:1")]


def classify(a, b):
    """'alternate' = mutually exclusive stock options; 'flexible' = belts / filament (not rigid bodies)."""
    for x, y in ALTERNATES:
        if (x in a and y in b) or (y in a and x in b):
            return "alternate"
    if any(k in a or k in b for k in ("Belts:1/", "Filament Spool")):
        return "flexible"
    return "rigid"


def main():
    I = index()
    plan = {d["i"]: d for d in json.load(open(os.path.join(OUT, "plan.json")))}
    changed = [i for i, d in plan.items() if d["kind"] not in ("drop", "keep")]
    printed = [i for i in changed if plan[i]["kind"] in ("warp", "xy", "cam", "strip", "bed", "deck", "midpanel", "belt")]
    fr = frame_shapes()
    print("== 2020 members intersecting each other (>0.5 mm3)")
    for a in range(len(fr)):
        for b in range(a + 1, len(fr)):
            if bb_overlap(bbox(fr[a][1]), bbox(fr[b][1])):
                v = volume(common(fr[a][1], fr[b][1]))
                if v > 0.5:
                    print("  ", fr[a][0], "<>", fr[b][0], round(v, 1))
    to_check = [i for i in plan if plan[i]["kind"] not in ("drop",) + SKIP_FRAME]
    import multiprocessing as mp
    os.environ["MMGT_OPT"] = "0"                           # OCC: plain malloc, memory returned between tasks
    with mp.get_context("spawn").Pool(4, maxtasksperchild=40) as ex:
        fr_hits = {i: r for i, r in ex.imap(_frame_job, to_check, chunksize=4) if r}
    print("== parts intersecting 2020 extrusions (>0.5 mm3)")
    for i, r in fr_hits.items():
        print(i, plan[i]["kind"], I[i]["path"][-60:], r)
    # neighbour pairs: every changed printed part vs every non-dropped part whose new bbox overlaps
    bbs = {}
    for i, d in plan.items():
        if d["kind"] != "drop":
            bbs[i] = bbox(load(os.path.join(OUT, f"{i:04d}.brep")))
    pairs = set()
    for i in printed:
        for j, bj in bbs.items():
            if j != i and bb_overlap(bbs[i], bj, 0.05):
                pairs.add((min(i, j), max(i, j)))
    print(len(pairs), "candidate pairs")
    bad = []
    with mp.get_context("spawn").Pool(4, maxtasksperchild=80) as ex:
        for i, j, vn, vo in ex.imap(_pair_job, sorted(pairs), chunksize=8):
            if vn > vo + 1.0:
                bad.append((vn - vo, i, j, vn, vo))
    bad.sort(reverse=True)
    print("== new overlaps (new - stock > 1 mm3)")
    cls = []
    for dv, i, j, vn, vo in bad:
        c = classify(I[i]["path"], I[j]["path"])
        cls.append((dv, i, j, vn, vo, c))
        print(f"{dv:8.1f}  [{c:9s}] {I[i]['path'][-50:]:50s} <> {I[j]['path'][-50:]:50s} new {vn} stock {vo}")
    bad = cls
    json.dump({"frame": fr_hits, "pairs": bad}, open(os.path.join(OUT, "qa.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
