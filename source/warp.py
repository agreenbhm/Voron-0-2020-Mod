"""1515 -> 2020 'band warp' for printed parts.

Each 15 mm frame band (old coordinates) becomes 20 mm. A band grows by inserting 2.5 mm of the
part's own cross-section at two planes inside the band, OFF mm either side of the slot centreline, so
features on the centreline (slot bolts, nut traps, bearing axles) move rigidly with the slot.

Net z mapping (old -> new):
  below bottom rails      -2.5      bottom rail band   centre kept (56.7)
  64.2 .. 140 (interior)  +2.5      140 .. 234.2       -5.0   (interior is 7.5 mm shorter)
  top side rail band      top face kept (249.2), centre 241.7 -> 239.2
  249.2 .. 282.2 (drive/idler layer, belts, gantry)  unchanged
  upper side rails        bottom kept, top +5;   above: +5 ; tophat ring band scaled; above +10
x: interior |x|<=100 fixed, band 100..115 -> 100..120, beyond +5 (mirrored for negative side).
y: front band -115..-100 -> -120..-100. The rear is region dependent (all-2020 frame, v2):
  inboard  (|x|<100, below the tophat): the rear cross rails (stock B, y 63..78) become 2020 (63..83),
           so everything behind them (A/B motors, pulleys, motor panel, rear skirt) moves +5.
  outboard (over the corner posts, and the whole tophat): rear post band 100..115 -> 100..120.
  Both give old y 115 -> 120 (rear face) and leave y < 66.37 untouched.

An op is (axis, plane, d, side) or (axis, plane, d, side, region); region = ("in"|"out", box in the
coordinates current when the op runs). Regional ops run first (in stock coordinates), in list order.
"""
from vlib import *

OFF = 4.13
D = 2.5
Z_MID = 140.0
Z_OFFSET = -2.5


def _band(ax, lo, hi, side):
    c = (lo + hi) / 2
    return [(ax, c - OFF, D, side), (ax, c + OFF, D, side)]


X_OPS = _band(0, 100.0, 115.0, +1) + _band(0, -115.0, -100.0, -1)
BIG = 1e4


def rear_y_ops(xb=100.0):
    """Region-dependent rear y map. xb: half-width of the inboard region (stock coords)."""
    box_in = (-xb, -BIG, -BIG, xb, BIG, 297.4)          # below the tophat (starts at z 297.55)
    r_in, r_out = ("in", box_in), ("out", box_in)
    return ([(1, 70.5 + OFF, D, +1, r_in), (1, 70.5 - OFF, D, +1, r_in)]          # stock B rails 63..78
            + [(1, 107.5 + OFF, D, +1, r_out), (1, 107.5 - OFF, D, +1, r_out)])   # rear posts 100..115


def drive_y_ops():
    """A/B drive frames: inboard as rear_y_ops; outboard everything behind y 101.6 moves +5 too, so the rear
    corner idler stacks (y 107.5) stay in line with the motors and the belt's rear run clears the tensioners."""
    box_in = (-100.0, -BIG, -BIG, 100.0, BIG, 297.4)
    r_in, r_out = ("in", box_in), ("out", box_in)
    return ([(1, 70.5 + OFF, D, +1, r_in), (1, 70.5 - OFF, D, +1, r_in)]
            + [(1, 103.37, D, +1, r_out), (1, 101.6, D, +1, r_out)])


Y_FRONT_OPS = _band(1, -115.0, -100.0, -1)
Y_OPS = Y_FRONT_OPS + rear_y_ops(100.0)
Z_OPS = (_band(2, 49.2, 64.2, +1) + [(2, Z_MID, -3 * D, +1)] + _band(2, 234.2, 249.2, +1)
         + _band(2, 282.2, 297.2, +1) + _band(2, 362.55, 377.55, +1))
ALL_OPS = X_OPS + Y_OPS + Z_OPS


def all_ops(xb=100.0):
    return X_OPS + Y_FRONT_OPS + rear_y_ops(xb) + Z_OPS


def insert(s, axis, c, d, side=+1):
    """d>0: insert d mm of the cross-section at plane coord[axis]=c, moving the `side` half.
    d<0: remove the slab of width |d| on the `side` of c (part must be prismatic there)."""
    bb = bbox(s)
    if bb[axis] > 1e29:
        return s
    vec = [0.0, 0.0, 0.0]
    vec[axis] = d * side
    if side > 0:
        if bb[axis] >= c + max(-d, 0):
            return translate(s, vec)
        if bb[axis + 3] <= c:
            return s
    else:
        if bb[axis + 3] <= c - max(-d, 0):
            return translate(s, vec)
        if bb[axis] >= c:
            return s
    if d < 0:
        w = -d
        if side > 0:
            keep = common(s, halfspace(axis, c, -1))
            mov = translate(common(s, halfspace(axis, c + w, +1)), vec)
        else:
            keep = common(s, halfspace(axis, c, +1))
            mov = translate(common(s, halfspace(axis, c - w, -1)), vec)
        return clean(fuse(keep, mov))
    s = _valid(s)
    v0 = volume(s)
    best = None
    for dc in (0.0, 0.01, -0.01, 0.05, -0.05, 0.1, -0.1):
        out, got, exp = _insert_once(s, axis, c + dc, d, side, vec)
        exp = max(exp, v0 + d * 0)          # the two halves must also add up to the whole
        err = abs(got - exp)
        if best is None or err < best[0]:
            best = (err, out, got, exp, dc)
        if err <= max(0.5, 0.002 * abs(exp)):
            break
    err, out, got, exp, dc = best
    if err > max(0.5, 0.002 * abs(exp)):
        print(f"WARN insert axis={axis} c={c}: volume {got:.1f} != expected {exp:.1f}", flush=True)
    elif dc:
        print(f"  insert axis={axis} c={c}: fused cleanly with the plane nudged {dc:+.2f}", flush=True)
    return out


def _valid(s):
    from OCP.BRepCheck import BRepCheck_Analyzer
    if BRepCheck_Analyzer(s).IsValid():
        return s
    from OCP.ShapeFix import ShapeFix_Shape
    f = ShapeFix_Shape(s)
    f.Perform()
    return f.Shape()


def _insert_once(s, axis, c, d, side, vec):
    lo = common(s, halfspace(axis, c, -1))
    hi = common(s, halfspace(axis, c, +1))
    if abs(volume(lo) + volume(hi) - volume(s)) > max(0.5, 0.002 * volume(s)):
        return s, 0.0, volume(s) + 1e9          # split lost material: report failure
    slab = section_prism(s, axis, c, d)
    if side > 0:
        hi = translate(hi, vec)
    else:
        lo = translate(lo, vec)
        if slab is not None:
            slab = translate(slab, vec)
    out = fuse(lo, hi)
    if slab is not None:
        out = fuse(out, slab)
    exp = volume(lo) + volume(hi) + (volume(slab) if slab is not None else 0.0)
    out = clean(out)
    return out, volume(out), exp


def _in_box(b, bx):
    return all(b[k] >= bx[k] - 1e-6 and b[k + 3] <= bx[k + 3] + 1e-6 for k in range(3))


def _disjoint(b, bx):
    return any(b[k] >= bx[k + 3] - 1e-6 or b[k + 3] <= bx[k] + 1e-6 for k in range(3))


def insert_region(s, axis, c, d, side, region):
    """insert() applied only to the part of s inside region box (or outside it: region=("out", box))."""
    if isinstance(region[0], str):
        mode, bx = region
    else:
        mode, bx = "in", region
    b = bbox(s)
    if b[0] > 1e29:
        return s
    if (side > 0 and b[axis + 3] <= c) or (side < 0 and b[axis] >= c):
        return s                      # nothing of the part lies on the moving side: no-op (avoid split + fuse)
    inside_all, outside_all = _in_box(b, bx), _disjoint(b, bx)
    if mode == "out":
        inside_all, outside_all = outside_all, inside_all
    if inside_all:
        return insert(s, axis, c, d, side)
    if outside_all:
        return s
    s = _valid(s)
    v0 = volume(s)
    best = None
    for eps in (0.0, 0.01, -0.01, 0.05):
        bxe = tuple(v - eps if k < 3 else v + eps for k, v in enumerate(bx))
        reg = box(*bxe)
        a_in, a_out = common(s, reg), cut(s, reg)
        if mode == "out":
            a_in, a_out = a_out, a_in
        if abs(volume(a_in) + volume(a_out) - v0) > max(0.5, 0.002 * v0):
            continue
        moved = insert(a_in, axis, c, d, side) if volume(a_in) > 1e-6 else a_in
        if volume(a_out) <= 1e-6:
            return moved
        exp = volume(a_out) + volume(moved)
        for out in (fuse(a_out, moved), fuse(moved, a_out)):
            out = _valid(clean(out))
            err = abs(volume(out) - exp)
            if best is None or err < best[0]:
                best = (err, out, exp)
            if err <= max(0.5, 0.002 * abs(exp)):
                return out
    if best is None:
        print(f"WARN insert_region axis={axis} c={c}: region split lost material", flush=True)
        return s
    err, out, exp = best
    print(f"WARN insert_region axis={axis} c={c}: fused volume {volume(out):.1f} != {exp:.1f}", flush=True)
    return out


def apply_op(s, op):
    if len(op) > 4 and op[4] is not None:
        return insert_region(s, *op[:4], op[4])
    return insert(s, *op[:4])


def point_in_region(q, region):
    mode, bx = region if isinstance(region[0], str) else ("in", region)
    inside = all(bx[k] <= q[k] <= bx[k + 3] for k in range(3))
    return inside if mode == "in" else not inside


def _ordered(ops):
    regional = [o for o in ops if len(o) > 4 and o[4] is not None]
    plain = [o for o in ops if not (len(o) > 4 and o[4] is not None)]
    plus = sorted([o for o in plain if o[3] > 0], key=lambda o: -o[1])
    minus = sorted([o for o in plain if o[3] < 0], key=lambda o: o[1])
    return regional + plus + minus


def ops_with(overrides=None, drop=()):
    """overrides: {(axis, old_plane_rounded): new_plane}; drop: planes (axis, rounded) to skip."""
    overrides = overrides or {}
    out = []
    for op in ALL_OPS:
        ax, p = op[0], op[1]
        key = (ax, round(p, 2))
        if key in drop:
            continue
        out.append((ax, overrides.get(key, p)) + tuple(op[2:]))
    return out


def warp(s, ops=None, z_offset=Z_OFFSET):
    for op in _ordered(ops if ops is not None else ALL_OPS):
        s = apply_op(s, op)
    return translate(s, (0, 0, z_offset)) if z_offset else s


def warp_point(pt, ops=None, z_offset=Z_OFFSET):
    q = list(pt)
    for op in _ordered(ops if ops is not None else ALL_OPS):
        ax, p, d, side = op[:4]
        if len(op) > 4 and op[4] is not None and not point_in_region(q, op[4]):
            continue
        if d > 0:
            if side > 0 and q[ax] > p:
                q[ax] += d
            elif side < 0 and q[ax] < p:
                q[ax] -= d
        else:
            if side > 0 and q[ax] > p:
                q[ax] += d
            elif side < 0 and q[ax] < p:
                q[ax] -= d
    q[2] += z_offset
    return q
