"""Frame stiffness: stock 1515 frame vs the 2020 frame, as a 3D beam (frame-element) model.

Section properties (area, bending inertia, Saint-Venant torsion constant) are computed from the real
cross-sections: the stock STEP's 1515 extrusion and the 2020 profile in profile.json (rasterised at
0.1 mm; torsion by a finite-difference Prandtl stress function). Members are the frame extrusions of each
model (tophat, gantry and bed excluded) on their centrelines; where two members meet, a rigid link joins
their centrelines. Joints are rigid in both models, so the result is the stiffness the extrusions allow
(real blind joints are softer; the ratio between the two frames is the meaningful number).
The four post bottoms stand on the feet (pinned).

usage: python -I stiffness.py [out.md]
"""
import sys, os, json, itertools
os.environ.setdefault("MMGT_OPT", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

E_AL, G_AL = 69000.0, 26000.0      # MPa (6063-T5 / 6061)
H = 0.1                             # raster step, mm


# ------------------------------------------------------------------ section properties
def raster(solid, w, z):
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    n = int(round(w / H))
    xs = (np.arange(n) + 0.5) * H - w / 2
    m = np.zeros((n, n), bool)
    cl = BRepClass3d_SolidClassifier(solid)
    for a, x in enumerate(xs):
        for b, y in enumerate(xs):
            cl.Perform(gp_Pnt(x, y, z), 1e-7)
            m[a, b] = cl.State() == 0          # TopAbs_IN
    return m, xs


def section_props(m, xs):
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    dA = H * H
    A = m.sum() * dA
    cx, cy = (X[m].sum() * dA) / A, (Y[m].sum() * dA) / A
    Ix = (((Y - cy) ** 2)[m]).sum() * dA
    Iy = (((X - cx) ** 2)[m]).sum() * dA
    # Prandtl: lap(phi) = -2 in the section, phi = 0 outside (outer boundary and the centre bore)
    idx = -np.ones(m.shape, int)
    idx[m] = np.arange(m.sum())
    rows, cols, vals = [], [], []
    n = m.shape[0]
    for a, b in zip(*np.nonzero(m)):
        k = idx[a, b]
        rows.append(k); cols.append(k); vals.append(-4.0)
        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            aa, bb = a + da, b + db
            if 0 <= aa < n and 0 <= bb < n and m[aa, bb]:
                rows.append(k); cols.append(idx[aa, bb]); vals.append(1.0)
    L = sp.csr_matrix((vals, (rows, cols)), shape=(m.sum(), m.sum())) / (H * H)
    phi = spla.spsolve(L.tocsc(), -2.0 * np.ones(m.sum()))
    J = 2.0 * phi.sum() * dA
    return dict(A=A, Ix=Ix, Iy=Iy, J=J)


def props_1515():
    from vlib import load, index, bbox, translate
    r = [q for q in index() if q["path"] == "Frame:1/Extrusions (1):1/1515_200mm - C:3"][0]   # vertical Z post
    s = load(r)
    b = bbox(s)
    c = (b[:3] + b[3:]) / 2
    s = translate(s, (-c[0], -c[1], -c[2]))
    return section_props(*raster(s, 15.0, 0.0))


def props_2020():
    import frame2020 as F
    s = F.extrusion(20.0).translate((0, 0, -10.0)).val().wrapped
    return section_props(*raster(s, F.W, 0.0))


# ------------------------------------------------------------------ members
def members_stock():
    from vlib import index
    out = []
    for q in index():
        if q["path"].startswith("Frame:1/Extrusions"):
            out.append((q["path"].split("/")[-1], np.array(q["bbox"]), 15.0))
    return out


def members_2020():
    import frame2020 as F
    from vlib import bbox
    return [(nm, bbox(wp.val().wrapped), F.W) for nm, L, wp in F.frame_members()]


def segment(b):
    d = b[3:] - b[:3]
    ax = int(np.argmax(d))
    c = (b[:3] + b[3:]) / 2
    p0, p1 = c.copy(), c.copy()
    p0[ax], p1[ax] = b[ax], b[ax + 3]
    return p0, p1, ax


def closest(p0, p1, q0, q1):
    u, v, w0 = p1 - p0, q1 - q0, p0 - q0
    a, b, c, d, e = u @ u, u @ v, v @ v, u @ w0, v @ w0
    den = a * c - b * b
    s = 0.0 if den < 1e-12 else np.clip((b * e - c * d) / den, 0, 1)
    t = np.clip((b * s + e) / c, 0, 1)
    s = np.clip((b * t - d) / a, 0, 1)
    return s, t, p0 + s * u, q0 + t * v


# ------------------------------------------------------------------ frame FE
def beam_k(L, A, Iy, Iz, J, E=E_AL, G=G_AL):
    k = np.zeros((12, 12))
    def put(i, j, v):
        k[i, j] += v
        if i != j:
            k[j, i] += v
    ea, gj = E * A / L, G * J / L
    put(0, 0, ea); put(6, 6, ea); put(0, 6, -ea)
    put(3, 3, gj); put(9, 9, gj); put(3, 9, -gj)
    for (v, th, I, sg) in ((1, 5, Iz, 1), (2, 4, Iy, -1)):
        a = E * I / L ** 3
        put(v, v, 12 * a); put(v + 6, v + 6, 12 * a); put(v, v + 6, -12 * a)
        put(v, th, sg * 6 * a * L); put(v, th + 6, sg * 6 * a * L)
        put(v + 6, th, -sg * 6 * a * L); put(v + 6, th + 6, -sg * 6 * a * L)
        put(th, th, 4 * a * L * L); put(th + 6, th + 6, 4 * a * L * L); put(th, th + 6, 2 * a * L * L)
    return k


def rot(p, q):
    ex = (q - p) / np.linalg.norm(q - p)
    ref = np.array([0, 0, 1.0]) if abs(ex[2]) < 0.9 else np.array([1.0, 0, 0])
    ey = np.cross(ref, ex); ey /= np.linalg.norm(ey)
    ez = np.cross(ex, ey)
    R = np.array([ex, ey, ez])
    T = np.zeros((12, 12))
    for k in range(4):
        T[3 * k:3 * k + 3, 3 * k:3 * k + 3] = R
    return T


def build(members, sec):
    """nodes + elements: members split at every connection, rigid links between centrelines."""
    segs = [segment(b) + (w,) for _, b, w in members]
    pts = {k: [0.0, 0.25, 0.5, 0.75, 1.0] for k in range(len(segs))}
    links = []
    for i, j in itertools.combinations(range(len(segs)), 2):
        p0, p1, _, wi = segs[i]
        q0, q1, _, wj = segs[j]
        s, t, a, b = closest(p0, p1, q0, q1)
        dist = np.linalg.norm(a - b)
        interior = 1e-3 < s < 1 - 1e-3 or 1e-3 < t < 1 - 1e-3
        # end butting on a face (centrelines half a width apart), or two members bolted side by side
        if dist <= max(wi, wj) / 2 + 0.5 or (interior and dist <= (wi + wj) / 2 + 0.5):
            pts[i].append(s); pts[j].append(t)
            links.append((i, s, j, t))
    # keep the members connected to the posts (the upper side rails hang on printed drive/idler blocks,
    # identical in both builds: left out)
    adj = {k: set() for k in range(len(segs))}
    for i, s_, j, t_ in links:
        adj[i].add(j); adj[j].add(i)
    start = max(range(len(segs)), key=lambda k: len(adj[k]))
    comp, todo = {start}, [start]
    while todo:
        k = todo.pop()
        for j in adj[k] - comp:
            comp.add(j); todo.append(j)
    pts = {k: v for k, v in pts.items() if k in comp}
    links = [l for l in links if l[0] in comp and l[2] in comp]
    nodes, nid, elems = [], {}, []
    def node(k, s):
        p0, p1 = segs[k][0], segs[k][1]
        key = (k, round(s * (np.linalg.norm(p1 - p0)) / 0.5))
        if key not in nid:
            nid[key] = len(nodes)
            nodes.append(p0 + s * (p1 - p0))
        return nid[key]
    for k, ss in pts.items():
        ss = sorted(set(round(v, 6) for v in ss))
        ids = [node(k, s) for s in ss]
        for a, b in zip(ids, ids[1:]):
            if a != b:
                elems.append((a, b, sec, False))
    for i, s, j, t in links:
        a, b = node(i, s), node(j, t)
        if a != b:
            elems.append((a, b, sec, True))
    return np.array(nodes), elems, {k: segs[k] for k in comp}


def solve(nodes, elems, fixed, loads):
    n = len(nodes)
    K = sp.lil_matrix((6 * n, 6 * n))
    for a, b, sec, rigid in elems:
        p, q = nodes[a], nodes[b]
        L = np.linalg.norm(q - p)
        if rigid:
            k = beam_k(L, sec["A"] * 100, sec["Ix"] * 100, sec["Iy"] * 100, sec["J"] * 100)
        else:
            k = beam_k(L, sec["A"], sec["Ix"], sec["Iy"], sec["J"])
        T = rot(p, q)
        kg = T.T @ k @ T
        dof = list(range(6 * a, 6 * a + 6)) + list(range(6 * b, 6 * b + 6))
        for r_, i in enumerate(dof):
            for c_, j in enumerate(dof):
                if kg[r_, c_]:
                    K[i, j] += kg[r_, c_]
    F = np.zeros(6 * n)
    for nd, f in loads:
        F[6 * nd:6 * nd + 3] += f
    fix = sorted(set(6 * nd + d for nd in fixed for d in range(3)))
    free = np.setdiff1d(np.arange(6 * n), fix)
    K = K.tocsr()
    u = np.zeros(6 * n)
    u[free] = spla.spsolve(K[free][:, free].tocsc(), F[free])
    return u.reshape(n, 6)


def analyse(members, sec):
    nodes, elems, segs = build(members, sec)
    # posts = vertical members at the 4 corners (largest |x|+|y|)
    vert = [k for k, s in segs.items() if s[2] == 2]
    corner = sorted(vert, key=lambda k: -(abs(segs[k][0][0]) + abs(segs[k][0][1])))[:4]
    def nearest(p):
        return int(np.argmin(np.linalg.norm(nodes - p, axis=1)))
    feet = [nearest(segs[k][0]) for k in corner]
    tops = [nearest(segs[k][1]) for k in corner]
    res = {}
    # racking: 100 N at the top of the frame, shared by the four post tops
    for nm, d in (("Racking X (100 N at the top)", np.array([1, 0, 0.0])), ("Racking Y (100 N at the top)", np.array([0, 1, 0.0]))):
        u = solve(nodes, elems, feet, [(t, 25.0 * d) for t in tops])
        res[nm] = 100.0 / np.mean([u[t, :3] @ d for t in tops])
    # torsion: 25 N tangential at each post top
    loads = []
    for t in tops:
        p = nodes[t]
        tang = np.array([-p[1], p[0], 0.0]); tang /= np.linalg.norm(tang)
        loads.append((t, 25.0 * tang))
    u = solve(nodes, elems, feet, loads)
    rr = np.mean([np.linalg.norm(nodes[t][:2]) for t in tops])
    twist = np.mean([u[t, :3] @ (np.array([-nodes[t][1], nodes[t][0], 0]) / np.linalg.norm(nodes[t][:2])) for t in tops]) / rr
    res["Twist about Z (N*m per degree)"] = (4 * 25.0 * rr / 1000.0) / np.degrees(twist)
    # gantry: the Y rails sit on the top side rails; 20 N in y on each at mid-span (gantry decelerating)
    top_side = [k for k, s in segs.items() if s[2] == 1 and s[0][2] > 200]
    mids = [nearest((segs[k][0] + segs[k][1]) / 2) for k in top_side]
    u = solve(nodes, elems, feet, [(m, np.array([0, 20.0, 0])) for m in mids])
    res["Gantry Y load (20 N per top side rail, mid-span)"] = 20.0 / np.mean([u[m, 1] for m in mids])
    u = solve(nodes, elems, feet, [(m, np.array([20.0 * np.sign(nodes[m][0]), 0, 0])) for m in mids])
    res["Top side rails pushed apart (20 N each)"] = 20.0 / np.mean([abs(u[m, 0]) for m in mids])
    res["_members"] = len(segs)
    return res, len(nodes), len(elems)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else None
    s15, s20 = props_1515(), props_2020()
    lines = ["| Section | Area mm² | I mm⁴ (each axis) | J mm⁴ | Mass g/m |", "|---|---|---|---|---|"]
    for nm, s in (("1515 (stock STEP)", s15), ("2020 (profile.json)", s20)):
        lines.append(f"| {nm} | {s['A']:.1f} | {s['Ix']:.0f} / {s['Iy']:.0f} | {s['J']:.0f} | {s['A'] * 2.7:.0f} |")
    r15, n15, e15 = analyse(members_stock(), s15)
    r20, n20, e20 = analyse(members_2020(), s20)
    lines += ["", "| Load case (frame only, rigid joints) | Stock 1515 | 2020 | Ratio |", "|---|---|---|---|"]
    for k in [k for k in r15 if not k.startswith("_")]:
        unit = "N·m/°" if "Twist" in k else "N/mm"
        lines.append(f"| {k} | {r15[k]:.0f} {unit} | {r20[k]:.0f} {unit} | {r20[k] / r15[k]:.2f}x |")
    m15 = sum(np.max(b[3:] - b[:3]) for _, b, _ in members_stock()) * s15["A"] * 2.7e-6
    m20 = sum(np.max(b[3:] - b[:3]) for _, b, _ in members_2020()) * s20["A"] * 2.7e-6
    lines += ["", f"Frame extrusion mass: stock {m15 * 1000:.0f} g, 2020 {m20 * 1000:.0f} g. "
              f"Model: {r15['_members']}/{r20['_members']} members, {n15}/{n20} nodes, {e15}/{e20} elements."]
    txt = "\n".join(lines)
    print(txt)
    if out:
        open(out, "w").write(txt + "\n")


if __name__ == "__main__":
    main()
