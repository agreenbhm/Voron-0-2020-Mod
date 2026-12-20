"""Dense motion sweep (complements sim.py's 18 extreme poses): every relative placement along each axis
in small steps, so nothing passing *between* the extremes is missed.
  static-bed      : bed Z over the full 120 mm in 5 mm steps
  static-gantry   : gantry Y over the full travel in 4 mm steps
  static-toolhead : X in 15 mm x Y in 10 mm steps
  gantry-toolhead : X in 7.5 mm steps
  gantry-bed      : Y in 4 mm steps at the top 3 bed heights (the only heights where they come close)
  toolhead-bed    : X x Y grid with the bed at Z0
usage: sim_dense.py new|stock  -> work/sim_dense_<which>.json"""
import sys, os, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
os.environ.setdefault("SIM_SKIP_PAIRS", "Integrated Leadscrew~TR8x8")
import sim as S
from vlib import ROOT


def frange(a, b, step):
    n = int(round(abs(b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def tasks():
    y0, y1 = -91.85 - S.NOZZLE0[1], 28.15 - S.NOZZLE0[1]          # gantry/toolhead Y offsets
    z0, z1 = S.NOZZLE0[2] - S.FLEX_TOP0, S.NOZZLE0[2] - 120 - S.FLEX_TOP0   # bed Z offsets (top, bottom)
    T = set()
    r = lambda v: tuple(round(x, 4) for x in v)
    for dz in frange(z0, z1, 5.0):
        T.add(("static", "bed", r((0, 0, dz))))
    for dy in frange(y0, y1, 4.0):
        T.add(("static", "gantry", r((0, dy, 0))))
        for dz in (z0, z0 - 5, z0 - 10):
            T.add(("gantry", "bed", r((0, -dy, dz))))
    for dx in frange(-60, 60, 15.0):
        for dy in frange(y0, y1, 10.0):
            T.add(("static", "toolhead", r((dx, dy, 0))))
            T.add(("toolhead", "bed", r((-dx, -dy, z0))))
    for dx in frange(-60, 60, 7.5):
        T.add(("gantry", "toolhead", r((dx, 0, 0))))
    return sorted(T)


def poses():
    """Pose list only used to decide which parts can ever be reached (model loading)."""
    return [(x, y, z) for x in (-60.0, 0.0, 60.0) for y in (-91.85, -31.85, 28.15)
            for z in (S.NOZZLE0[2], S.NOZZLE0[2] - 120)]


if __name__ == "__main__":
    which = sys.argv[1]
    T = tasks()
    if len(sys.argv) > 2:                                  # only these groups, e.g. static-bed,static-gantry
        want = set(tuple(g.split("-")) for g in sys.argv[2].split(","))
        T = [t for t in T if (t[0], t[1]) in want]
    print(len(T), "relative placements", flush=True)
    res = {}
    os.environ["MMGT_OPT"] = "0"                           # OCC: use malloc, so freed boolean memory is returned
    # leadscrew threads vs TR8 nut: coaxial by construction, checked at the extremes by sim.py; minutes per boolean
    os.environ["SIM_SKIP_PAIRS"] = "Integrated Leadscrew~TR8x8"
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(3, initializer=S._init, initargs=(which, poses()), maxtasksperchild=4) as pool:
        for k, (task, h) in enumerate(pool.imap_unordered(S._run_task, T), 1):
            res["|".join([task[0], task[1], ",".join(f"{v:g}" for v in task[2])])] = h
            print(f"[{k}/{len(T)}]", task, h[:3] if h else 0, flush=True)
    json.dump(res, open(os.path.join(ROOT, "work", f"sim_dense_{which}.json"), "w"), indent=1)
    print("done", flush=True)
