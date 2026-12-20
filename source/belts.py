"""Parametric GT2 belt paths (smooth band, teeth omitted) for the A and B belts.

A belt is a closed loop around a list of pulleys/idlers given as (cx, cy, r_signed): r is the radius of the
belt centreline, + when the loop wraps the circle counter-clockwise (circle on the left of travel), - when
clockwise. Straight runs are the common tangents; wraps are annular sectors.
"""
import sys, os, math, cmath
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import cadquery as cq

T = 1.38            # GT2 belt thickness (back + teeth)
H = 6.0             # belt width
R_IDLER = 5.85 + T / 2      # F623 stack, smooth back on the bearing
R_PULLEY = 6.37 - 0.06      # GT2 20T pitch radius, teeth in the grooves
Z0 = {"A": 258.2, "B": 267.2}

# stock layout, belt A, in loop order (see module docstring)
_A_STOCK = [(-107.5, -1.11, -1), (-107.5, 107.5, -1), (107.5, 107.5, -1), (82.5, 95.5, +1, "p"),
            (107.5, 87.5, -1), (107.5, -107.5, -1), (96.12, -12.49, +1)]
# 2020 layout: XY joint stacks -5 in y (+2.5 x outboard), corners +2.5 x, rear corners and motors +5 y
_A_NEW = [(-110.0, -6.11, -1), (-110.0, 112.5, -1), (110.0, 112.5, -1), (82.5, 100.5, +1, "p"),
          (110.0, 87.5, -1), (110.0, -110.0, -1), (98.62, -17.49, +1)]


def _circles(spec, mirror=False):
    out = []
    for c in spec:
        r = R_PULLEY if len(c) > 3 else R_IDLER
        x, y, sgn = c[0], c[1], c[2]
        if mirror:
            x, sgn = -x, -sgn
        out.append((complex(x, y), sgn * r))
    return out


def _tangent(c1, r1, c2, r2):
    D = c2 - c1
    dl = r2 - r1
    L = math.sqrt(abs(D) ** 2 - dl ** 2)
    d = D / complex(L, dl)
    left = d * 1j
    return c1 - r1 * left, c2 - r2 * left, d


def path(spec, mirror=False):
    """-> list of ('line', p0, p1) and ('arc', centre, r_signed, a0, a1) in loop order."""
    cs = _circles(spec, mirror)
    n = len(cs)
    tans = [_tangent(*cs[k], *cs[(k + 1) % n]) for k in range(n)]
    segs = []
    for k in range(n):
        p0, p1, d = tans[k]
        segs.append(("line", p0, p1))
        c, r = cs[(k + 1) % n]
        q0 = p1
        q1 = tans[(k + 1) % n][0]
        a0 = cmath.phase(q0 - c)
        a1 = cmath.phase(q1 - c)
        if r > 0:      # ccw: angle increases
            while a1 <= a0:
                a1 += 2 * math.pi
        else:
            while a1 >= a0:
                a1 -= 2 * math.pi
        segs.append(("arc", c, r, a0, a1))
    return segs


def _pt(c):
    return (c.real, c.imag)


def band(segs, z0, t=T, h=H):
    pieces = []
    for sg in segs:
        if sg[0] == "line":
            p0, p1 = sg[1], sg[2]
            L = abs(p1 - p0)
            if L < 1e-6:
                continue
            d = (p1 - p0) / L
            n = d * 1j * (t / 2)
            pts = [_pt(p0 + n), _pt(p1 + n), _pt(p1 - n), _pt(p0 - n)]
            w = cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(h)
        else:
            c, r, a0, a1 = sg[1], sg[2], sg[3], sg[4]
            ro, ri = abs(r) + t / 2, abs(r) - t / 2
            am = (a0 + a1) / 2
            P = lambda rad, a: _pt(c + cmath.rect(rad, a))
            w = (cq.Workplane("XY").workplane(offset=z0).moveTo(*P(ro, a0)).threePointArc(P(ro, am), P(ro, a1))
                 .lineTo(*P(ri, a1)).threePointArc(P(ri, am), P(ri, a0)).close().extrude(h))
        pieces.append(w.val().wrapped)
    s = pieces[0]
    for q in pieces[1:]:
        s = fuse(s, q)
    return clean(s)


def belt(which, layout):
    spec = _A_NEW if layout == "new" else _A_STOCK
    return band(path(spec, mirror=(which == "B")), Z0[which])


def belt_new(which):
    return belt(which, "new")


def length(which, layout):
    spec = _A_NEW if layout == "new" else _A_STOCK
    tot = 0.0
    for sg in path(spec, mirror=(which == "B")):
        tot += abs(sg[2] - sg[1]) if sg[0] == "line" else abs(sg[2]) * abs(sg[4] - sg[3])
    return tot


if __name__ == "__main__":
    for w in "AB":
        st = load(index()[156 if w == "A" else 155])
        mine = belt(w, "stock")
        v_st, v_m, v_c = volume(st), volume(mine), volume(common(st, mine))
        print(w, f"stock {v_st:.0f} mm3, regenerated-stock {v_m:.0f}, common {v_c:.0f};",
              f"length stock-layout {length(w, 'stock'):.1f} new-layout {length(w, 'new'):.1f} mm")
