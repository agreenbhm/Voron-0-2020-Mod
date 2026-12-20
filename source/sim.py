"""Kinematic interference simulation on the B-rep model.

Motion groups (relative to the as-modelled pose):
  gantry  : moves in Y  (XY joints, X beam, X rail, Y carriages, toolhead)
  toolhead: moves in X on top of the gantry (toolhead + X carriage)
  bed     : moves in Z  (bed assembly + Z carriages + leadscrew nut)
Belts, drag chain, filament, cables and decorative alternates are excluded (they flex or are optional).

A pose is given by nozzle coordinates (nx, ny) and bed height (flex-plate top) bz.
"""
import sys, os, json, math, itertools, collections
os.environ.setdefault("MMGT_OPT", "0")   # OCC: plain malloc so memory is returned between tasks
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *

NOZZLE0 = (0.0, -24.56, 223.15)      # as-modelled nozzle tip (stock and conversion: toolhead unchanged)
FLEX_TOP0 = 218.95                   # as-modelled flex plate top
EXCLUDE = ("Belts:1/", "IGUS Drag Chain", "Filament Spool", "Banana", "Filament Guide Path", "Cable",
           "Rear Right Foot:1", "Headless Skirt Insert", "Tools:1/")   # alternates that overlap by design


STATIC_IDS = {455, 464, 490, 504, 530}     # drag-chain fixed bracket + its screws/nuts: in the bed sub-assembly, bolted to C:4


def group_of(path):
    if path.startswith("Gantry:1/Mini Stealthburner") or "MGN7 Rail 150mm:1/MGN7 Rail (4):1/MGN7H Carriage" in path:
        return "toolhead"
    if path.startswith("Gantry:1/X Axis") or ("Y Axis" in path and "MGN7H Carriage" in path):
        return "gantry"
    if path.startswith("Z Axis:1/Bed Assembly") or ("Z Axis (1)" in path and "MGN7H Carriage" in path):
        return "bed"
    return "static"


def _bbox_cache(which):
    """Per-part bbox (without keeping shapes in memory), cached on disk."""
    fn = os.path.join(ROOT, "work", f"bbox_{which}.json")
    I = index()
    if which == "stock":
        return {r["i"]: r["bbox"] for r in I}
    cache = json.load(open(fn)) if os.path.exists(fn) else {}
    changed = False
    for r in I:
        f = os.path.join(ROOT, "work", "out", f"{r['i']:04d}.brep")
        if not os.path.exists(f):
            continue
        key = str(r["i"])
        mt = os.path.getmtime(f)
        if key in cache and cache[key][0] == mt:
            continue
        cache[key] = [mt, list(map(float, bbox(load(f))))]
        changed = True
    if changed:
        json.dump(cache, open(fn, "w"))
    return {int(k): v[1] for k, v in cache.items()}


def swept_envelopes(bbs, groups, pose_list):
    env = {}
    for g in ("gantry", "toolhead", "bed"):
        bb = [b for i, b in bbs.items() if groups[i] == g and b[0] < 1e29]
        if not bb:
            continue
        bb = np.array(bb)
        lo, hi = bb[:, :3].min(0), bb[:, 3:].max(0)
        offs = np.array([offsets(*p)[g] for p in pose_list])
        env[g] = np.concatenate([lo + offs.min(0), hi + offs.max(0)])
    return env


def load_model(which, extra=(), pose_list=None):
    """which = 'stock' or 'new'. Returns list of dict(name, group, shape, bbox).
    Static parts that no moving group can reach over pose_list are skipped (memory)."""
    I = index()
    plan = {}
    if which == "new":
        plan = {d["i"]: d for d in json.load(open(os.path.join(ROOT, "work", "out", "plan.json")))}
    bbs = _bbox_cache(which)
    groups = {r["i"]: ("static" if r["i"] in STATIC_IDS else group_of(r["path"])) for r in I}
    env = swept_envelopes(bbs, groups, pose_list) if pose_list else None
    def reachable(b):
        if env is None:
            return True
        return any(all(b[k] < e[k + 3] and b[k + 3] > e[k] for k in range(3)) for e in env.values())
    parts = []
    for r in I:
        p = r["path"]
        if any(k in p for k in EXCLUDE) or r["i"] not in bbs:
            continue
        if which == "new" and plan[r["i"]]["kind"] == "drop":
            continue
        b = bbs[r["i"]]
        if b[0] > 1e29 or (groups[r["i"]] == "static" and not reachable(b)):
            continue
        src = os.path.join(ROOT, "work", "out", f"{r['i']:04d}.brep") if which == "new" else r
        parts.append({"name": p, "group": groups[r["i"]], "src": src, "bbox": np.array(b), "i": r["i"]})
    for name, group, s in extra:
        b = bbox(s)
        if group == "static" and not reachable(b):
            continue
        parts.append({"name": name, "group": group, "shape": s, "bbox": np.array(b), "i": -1})
    return parts


_LRU = collections.OrderedDict()
CACHE_CAP = 150                 # parts kept loaded per worker (memory vs reload time)


def shape_of(p, cap=None):
    """B-rep of a sim part, loaded lazily (only parts whose boxes actually meet are ever read)."""
    if "shape" in p:
        return p["shape"]
    key = p["i"]
    if key in _LRU:
        _LRU.move_to_end(key)
        return _LRU[key]
    s = load(p["src"])
    _LRU[key] = s
    if len(_LRU) > (cap or CACHE_CAP):
        _LRU.popitem(last=False)
    return s


def offsets(nx, ny, bz):
    return {"static": (0, 0, 0), "gantry": (0, ny - NOZZLE0[1], 0),
            "toolhead": (nx - NOZZLE0[0], ny - NOZZLE0[1], 0), "bed": (0, 0, bz - FLEX_TOP0)}


def check_pose(parts, nx, ny, bz, tol=0.05):
    """Overlaps between parts that move relative to each other at this pose: list of (vol, nameA, nameB)."""
    off = offsets(nx, ny, bz)
    groups = collections.defaultdict(list)
    for p in parts:
        groups[p["group"]].append(p)
    hits = []
    for ga, gb in itertools.combinations(sorted(groups), 2):
        oa = np.array(off[ga], float); ob = np.array(off[gb], float)
        if np.allclose(oa, ob):
            continue
        A = groups[ga]; B = groups[gb]
        ba = np.array([p["bbox"] for p in A]) + np.concatenate([oa, oa])
        bb = np.array([p["bbox"] for p in B]) + np.concatenate([ob, ob])
        m = np.ones((len(A), len(B)), bool)
        for k in range(3):
            m &= (ba[:, None, k] < bb[None, :, k + 3] - 1e-6) & (ba[:, None, k + 3] > bb[None, :, k] + 1e-6)
        for ia, ib in zip(*np.nonzero(m)):
            a, b = A[ia], B[ib]
            sa = translate(shape_of(a), tuple(oa)) if np.any(oa) else shape_of(a)
            sb = translate(shape_of(b), tuple(ob)) if np.any(ob) else shape_of(b)
            v = volume(common(sa, sb))
            if v > tol:
                hits.append((round(v, 2), a["name"], b["name"]))
    return sorted(hits, reverse=True)


_P = None


def _init(which, pose_list):
    global _P
    _P = load_model(which, extra_parts(which), pose_list)


def _run(pose):
    return pose, check_pose(_P, *pose)


def extra_parts(which):
    """The 2020 members (built by frame2020.py), cached as B-reps so worker start-up is cheap."""
    if which != "new":
        return []
    import frame2020 as F
    cdir = os.path.join(ROOT, "work", "members_cache")
    here = os.path.dirname(os.path.abspath(__file__))
    stamp = max(os.path.getmtime(os.path.join(here, f)) for f in ("frame2020.py", "profile.json"))
    idx = os.path.join(cdir, "index.json")
    if os.path.exists(idx) and json.load(open(idx)).get("stamp") == stamp:
        return [(nm, g, load(os.path.join(cdir, fn))) for nm, g, fn in json.load(open(idx))["parts"]]
    out = [(f"FRAME {nm}", "static", wp.val().wrapped) for nm, L, wp in F.frame_members() + F.tophat_members()] + \
          [(f"GANTRY {nm}", "gantry", wp.val().wrapped) for nm, L, wp in getattr(F, "gantry_members", lambda: [])()] + \
          [(f"BED {nm}", "bed", wp.val().wrapped) for nm, L, wp in getattr(F, "bed_members", lambda: [])()]
    os.makedirs(cdir, exist_ok=True)
    rows = []
    for k, (nm, g, sh) in enumerate(out):
        fn = f"m{k:02d}.brep"
        save(sh, os.path.join(cdir, fn))
        rows.append((nm, g, fn))
    json.dump({"stamp": stamp, "parts": rows}, open(idx, "w"))
    return out


SKIP_PAIRS = [tuple(x.split("~")) for x in os.environ.get("SIM_SKIP_PAIRS", "").split(",") if "~" in x]


def poses(full=False):
    xs = (-60.0, 0.0, 60.0) if not full else (-60.0, -30.0, 0.0, 30.0, 60.0)
    ys = (-91.85, -31.85, 28.15) if not full else (-91.85, -61.85, -31.85, -1.85, 28.15)
    zs = (0.0, -120.0) if not full else (0.0, -60.0, -120.0)   # bed top relative to nozzle tip
    for nx, ny, dz in itertools.product(xs, ys, zs):
        yield nx, ny, NOZZLE0[2] + dz


def _rel_tasks(pose_list):
    """Unique (groupA, groupB, relative offset of B w.r.t. A) over all poses."""
    tasks = set()
    gs = ("static", "gantry", "toolhead", "bed")
    for pose in pose_list:
        off = offsets(*pose)
        for ga, gb in itertools.combinations(gs, 2):
            rel = tuple(round(v, 4) for v in np.subtract(off[gb], off[ga]))
            if any(abs(v) > 1e-9 for v in rel):
                tasks.add((ga, gb, rel))
    return sorted(tasks)


def _run_task(task):
    ga, gb, rel = task
    A = [p for p in _P if p["group"] == ga]
    B = [p for p in _P if p["group"] == gb]
    ob = np.array(rel, float)
    hits = []
    if not A or not B:
        return task, hits
    ba = np.array([p["bbox"] for p in A])
    bb = np.array([p["bbox"] for p in B]) + np.concatenate([ob, ob])
    m = np.ones((len(A), len(B)), bool)
    for k in range(3):
        m &= (ba[:, None, k] < bb[None, :, k + 3] - 1e-6) & (ba[:, None, k + 3] > bb[None, :, k] + 1e-6)
    for ia, ib in zip(*np.nonzero(m)):
        na, nb = A[ia]["name"], B[ib]["name"]
        if any((x in na and y in nb) or (x in nb and y in na) for x, y in SKIP_PAIRS):
            continue
        v = volume(common(shape_of(A[ia]), translate(shape_of(B[ib]), tuple(ob))))
        if v > 0.05:
            hits.append((round(v, 2), A[ia]["name"], B[ib]["name"]))
    return task, hits


def run(which, pose_list, jobs=3):
    from concurrent.futures import ProcessPoolExecutor
    tasks = _rel_tasks(pose_list)
    print(len(tasks), "unique relative placements", flush=True)
    done = {}
    with ProcessPoolExecutor(jobs, initializer=_init, initargs=(which, pose_list)) as ex:
        for task, h in ex.map(_run_task, tasks):
            done[task] = h
            print(which, task, len(h), flush=True)
    res = {}
    gs = ("static", "gantry", "toolhead", "bed")
    for pose in pose_list:
        off = offsets(*pose)
        hits = []
        for ga, gb in itertools.combinations(gs, 2):
            rel = tuple(round(v, 4) for v in np.subtract(off[gb], off[ga]))
            if (ga, gb, rel) in done:
                hits += done[(ga, gb, rel)]
        res[",".join(f"{v:g}" for v in pose)] = sorted(hits, reverse=True)
    return res


if __name__ == "__main__":
    which = sys.argv[1]
    pl = list(poses(full="--full" in sys.argv))
    if "--home" in sys.argv:
        pl = [(NOZZLE0[0], NOZZLE0[1], FLEX_TOP0)]
    res = run(which, pl)
    json.dump(res, open(os.path.join(ROOT, "work", f"sim_{which}.json"), "w"), indent=1)
