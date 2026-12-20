"""(1) Seat every screw whose head ended up in a slot lip: slide it along its own axis (<= 2 mm) to the nearest
position clear of the extrusion (end taps count as free, see qa.tapped). (2) Seat every hex nut that ended up inside a 2020 extrusion: slide it along its own axis (the screw axis)
to the nearest position where it is free, i.e. into the T-slot cavity behind the 1.8 mm lip.
The 1515 slots the stock nuts sat in have different lip/cavity depths, so a rigid move is not enough.
Runs after build.py; rewrites work/out/NNNN.brep in place and logs work/out/nutfix.json."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import frame2020 as F

OUT = os.path.join(ROOT, "work", "out")
STATIC_MEMBERS = F.frame_members() + F.tophat_members() + F.gantry_members() + F.bed_members()


def overlap(s, sb, members):
    v = 0.0
    for nm, m, mb in members:
        if all(sb[k] < mb[k + 3] and mb[k] < sb[k + 3] for k in range(3)):
            v += volume(common(s, m))
    return v


def seat_screws(I, plan, log):
    import qa
    from build import screw_axis
    tm = [(nm, qa.tapped(wp.val().wrapped)) for nm, L, wp in STATIC_MEMBERS]
    tm = [(nm, m, bbox(m)) for nm, m in tm]
    for r in I:
        leaf = r["path"].split("/")[-1]
        if plan[r["i"]]["kind"] == "drop" or not any(k in leaf for k in ("BHCS", "SHCS", "FHCS")):
            continue
        fn = os.path.join(OUT, f"{r['i']:04d}.brep")
        s = load(fn)
        v0 = overlap(s, bbox(s), tm)
        if v0 < 0.05:
            continue
        hp, u, L = screw_axis(s)
        best = None
        for k in range(1, 41):
            for sgn in (-1, 1):
                d = sgn * 0.05 * k
                t = translate(s, tuple(u * d))
                if overlap(t, bbox(t), tm) < 0.05:
                    best = (d, t)
                    break
            if best:
                break
        if best is None:
            log[r["i"]] = {"path": r["path"], "overlap": round(v0, 2), "fixed": False}
            print("SCREW NOT SEATED", r["i"], r["path"][-60:], round(v0, 2), flush=True)
            continue
        save(best[1], fn)
        log[r["i"]] = {"path": r["path"], "overlap": round(v0, 2), "slide_along_axis": round(best[0], 2)}
        print(r["i"], r["path"][-60:], f"screw overlap {v0:.1f} -> slide {best[0]:+.2f} along its axis", flush=True)


def main():
    I = index()
    plan = {d["i"]: d for d in json.load(open(os.path.join(OUT, "plan.json")))}
    members = [(nm, wp.val().wrapped, None) for nm, L, wp in STATIC_MEMBERS]
    members = [(nm, m, bbox(m)) for nm, m, _ in members]
    log = {}
    seat_screws(I, plan, log)
    for r in I:
        leaf = r["path"].split("/")[-1]
        if plan[r["i"]]["kind"] == "drop" or not ("Hexnut" in leaf or "Hex Nut" in leaf):
            continue
        if "Hex Nut" in leaf and "M2" in leaf:
            continue                                   # M2 rail nuts sit in the printed nut strips
        fn = os.path.join(OUT, f"{r['i']:04d}.brep")
        s = load(fn)
        b = bbox(s)
        v0 = overlap(s, b, members)
        if v0 < 0.05:
            continue
        ax = int(np.argmin(b[3:] - b[:3]))
        best = None
        for k in range(1, 81):
            for sgn in (1, -1):
                d = sgn * 0.05 * k
                vec = [0.0, 0.0, 0.0]
                vec[ax] = d
                t = translate(s, tuple(vec))
                if overlap(t, bbox(t), members) < 0.01:
                    best = (d, t)
                    break
            if best:
                break
        if best is None:
            log[r["i"]] = {"path": r["path"], "overlap": round(v0, 2), "fixed": False}
            print("NOT FIXED", r["i"], r["path"][-60:], round(v0, 2), flush=True)
            continue
        save(best[1], fn)
        log[r["i"]] = {"path": r["path"], "overlap": round(v0, 2), "axis": "xyz"[ax], "shift": round(best[0], 2)}
        print(r["i"], r["path"][-60:], f"overlap {v0:.1f} -> shift {'xyz'[ax]} {best[0]:+.2f}", flush=True)
    json.dump(log, open(os.path.join(OUT, "nutfix.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
