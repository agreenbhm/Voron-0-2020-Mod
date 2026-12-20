"""Geometry-preserving mesh repairs for STL export (no remeshing, no vertex moves).

fix_tjunctions(V, F)   : a boundary vertex lying on the interior of a boundary edge (T-junction left by
                         non-conforming face triangulations) -> split the triangle owning that edge there.
split_nonmanifold(V, F): edges used by more than 2 faces (a solid touching itself along a line) -> pair the
                         faces around the edge by the solid wedge they bound and give each pair its own copy
                         of the edge's vertices. The surface is unchanged; every edge then has exactly 2 faces.
"""
import collections
import numpy as np


def _edge_faces(F):
    ef = collections.defaultdict(list)
    for fi, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            ef[(min(a, b), max(a, b))].append(fi)
    return ef


def fix_tjunctions(V, F, tol=1e-3, rounds=20):
    V = np.asarray(V, float)
    F = [list(map(int, f)) for f in F]
    for _ in range(rounds):
        ef = _edge_faces(F)
        bnd = [e for e, fs in ef.items() if len(fs) == 1]
        if not bnd:
            break
        bverts = np.array(sorted({v for e in bnd for v in e}))
        P = V[bverts]
        changed = False
        used = set()
        for a, b in bnd:
            fi = ef[(a, b)][0]
            if fi in used:
                continue
            A, B = V[a], V[b]
            AB = B - A
            L2 = AB @ AB
            if L2 < 1e-12:
                continue
            t = (P - A) @ AB / L2
            d = np.linalg.norm(A + np.outer(t, AB) - P, axis=1)
            ok = (t > 1e-6) & (t < 1 - 1e-6) & (d < tol)
            if not ok.any():
                continue
            # split at the vertex closest to the edge midpoint (others get handled next round)
            cand = bverts[ok]
            v = int(cand[np.argmin(np.abs(t[ok] - 0.5))])
            f = F[fi]
            k = [i for i in range(3) if {f[i], f[(i + 1) % 3]} == {a, b}][0]
            p, q, r = f[k], f[(k + 1) % 3], f[(k + 2) % 3]
            F[fi] = [p, v, r]
            F.append([v, q, r])
            used.add(fi)
            changed = True
        if not changed:
            break
    return V, np.array(F, int)


def split_nonmanifold(V, F):
    V = np.asarray(V, float)
    F = np.asarray(F, int)
    ef = _edge_faces(F)
    # union-find over face corners (fi, k)
    parent = list(range(len(F) * 3))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        x, y = find(x), find(y)
        if x != y:
            parent[x] = y

    def corner(fi, v):
        f = F[fi]
        return fi * 3 + int(np.nonzero(f == v)[0][0])

    def pair(f1, f2, a, b):
        union(corner(f1, a), corner(f2, a))
        union(corner(f1, b), corner(f2, b))

    nonmf = 0
    for (a, b), fs in ef.items():
        if len(fs) == 2:
            pair(fs[0], fs[1], a, b)
        elif len(fs) > 2:
            nonmf += 1
            A, B = V[a], V[b]
            ax = (B - A) / np.linalg.norm(B - A)
            u = None
            items = []
            for fi in fs:
                f = F[fi]
                c = [v for v in f if v != a and v != b][0]
                w = V[c] - A
                w = w - (w @ ax) * ax
                w /= np.linalg.norm(w) + 1e-30
                if u is None:
                    u = w
                    vv = np.cross(ax, u)
                ang = np.arctan2(w @ vv, w @ u)
                n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
                items.append((ang, fi, w, n))
            items.sort(key=lambda x: x[0])
            m = len(items)
            done = set()
            for i in range(m):
                ang, fi, w, n = items[i]
                ang2, fj, w2, n2 = items[(i + 1) % m]
                if fi in done or fj in done:
                    continue
                # wedge between fi and fj (going counter-clockwise) is solid if fi's normal points away from it
                mid = w + w2
                if np.linalg.norm(mid) < 1e-9:
                    mid = np.cross(ax, w)
                if n @ mid < 0 and n2 @ mid < 0:
                    pair(fi, fj, a, b)
                    done.update((fi, fj))
    # rebuild vertices: one per corner class, but corners not joined across any edge still share position
    # with their original vertex; classes are only split where needed
    roots = {}
    NV = []
    NF = np.empty_like(F)
    for fi in range(len(F)):
        for k in range(3):
            r = find(fi * 3 + k)
            if r not in roots:
                roots[r] = len(NV)
                NV.append(V[F[fi, k]])
            NF[fi, k] = roots[r]
    return np.array(NV), NF, nonmf


def boundary_loops(F):
    """Closed loops of boundary (single-use) edges, oriented as in their faces."""
    nxt = {}
    ef = _edge_faces(F)
    for (a, b), fs in ef.items():
        if len(fs) == 1:
            f = list(F[fs[0]])
            k = [i for i in range(3) if {f[i], f[(i + 1) % 3]} == {a, b}][0]
            u, v = f[k], f[(k + 1) % 3]
            nxt[v] = u                                     # hole loop runs opposite to the face's edge
    loops, seen = [], set()
    for s in list(nxt):
        if s in seen:
            continue
        loop, v = [], s
        while v not in seen and v in nxt:
            seen.add(v)
            loop.append(v)
            v = nxt[v]
        if v == s and len(loop) >= 3:
            loops.append(loop)
    return loops


def _earclip(P):
    """Ear clipping of a simple 2D polygon (list of (x,y)); returns index triangles, CCW."""
    idx = list(range(len(P)))
    area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if area < 0:
        idx.reverse()
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(p, a, b, c):
        return cross(a, b, p) >= -1e-12 and cross(b, c, p) >= -1e-12 and cross(c, a, p) >= -1e-12

    tris, guard = [], 0
    while len(idx) > 3 and guard < 100000:
        guard += 1
        n = len(idx)
        best = None
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            a, b, c = P[i0], P[i1], P[i2]
            if cross(a, b, c) <= 1e-14:
                continue
            if any(inside(P[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            # prefer the fattest ear
            q = cross(a, b, c) / (max(np.hypot(b[0] - a[0], b[1] - a[1]), np.hypot(c[0] - b[0], c[1] - b[1]), np.hypot(a[0] - c[0], a[1] - c[1])) ** 2 + 1e-30)
            if best is None or q > best[0]:
                best = (q, k, (i0, i1, i2))
        if best is None:
            return None
        tris.append(best[2])
        idx.pop(best[1])
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def fill_face_holes(shape, V, F, max_dev=0.02, rounds=3):
    """Triangulate B-rep faces OCC's mesher skipped: find each mesh hole whose loop lies on a skipped face,
    ear-clip it in that face's (u,v) space, refine by centroid insertion on the true surface, and accept it
    only if the triangles stay within max_dev mm of the surface. Returns (V, F, n_filled, n_holes)."""
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopoDS import TopoDS
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location
    from OCP.ShapeAnalysis import ShapeAnalysis_Surface
    from OCP.gp import gp_Pnt
    V = [tuple(v) for v in np.asarray(V, float)]
    F = [list(map(int, f)) for f in F]
    loops = boundary_loops(np.array(F))
    skipped = []
    e = TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        f = TopoDS.Face_s(e.Current())
        if BRep_Tool.Triangulation_s(f, TopLoc_Location()) is None:
            skipped.append(f)
        e.Next()
    filled = 0
    nb = set()
    for fa in F:
        for k in range(3):
            nb.add((fa[k], fa[(k + 1) % 3]))

    def orient(out):
        agree = sum(1 for t in out for k in range(3) if (t[k], t[(k + 1) % 3]) in nb)
        return [[a, c, b] for a, b, c in out] if agree > 0 else out

    for f in skipped:
        surf = BRep_Tool.Surface_s(f)
        sas = ShapeAnalysis_Surface(surf)
        # full-revolution band (periodic in u, two boundary circles): zipper the two loops in u
        on = []
        for loop in loops:
            pts = [gp_Pnt(*V[i]) for i in loop]
            uv = [sas.ValueOfUV(p, 1e-4) for p in pts]
            if max(surf.Value(q.X(), q.Y()).Distance(p) for q, p in zip(uv, pts)) < 1e-3:
                on.append((loop, np.array([[q.X(), q.Y()] for q in uv])))
        if surf.IsUPeriodic() and len(on) == 2:
            per = surf.UPeriod()
            seqs = []
            for loop, U in on:
                u = np.mod(U[:, 0] - U[0, 0], per)
                order = np.argsort(u)
                seqs.append(([loop[k] for k in order], u[order], U[order]))
            (la, ua, Ua), (lb, ub, Ub) = seqs
            ub = np.mod(ub + (Ub[0, 0] - Ua[0, 0]) * 0 , per)          # both measured from their own start
            # common u origin: shift b to a's start
            ub = np.mod(Ub[:, 0] - Ua[0, 0], per); ob = np.argsort(ub); lb = [lb[k] for k in ob]; ub = ub[ob]; Ub = Ub[ob]
            ua = np.mod(Ua[:, 0] - Ua[0, 0], per)
            na, nb_ = len(la), len(lb)
            ia = ib = 0
            out = []
            ua_ext = np.append(ua, per); ub_ext = np.append(ub, ub[0] + per)
            while ia < na or ib < nb_:
                a0, a1 = la[ia % na], la[(ia + 1) % na]
                b0, b1 = lb[ib % nb_], lb[(ib + 1) % nb_]
                if ib >= nb_ or (ia < na and ua_ext[ia + 1] <= ub_ext[ib + 1]):
                    out.append([a0, a1, b0]); ia += 1
                else:
                    out.append([a0, b1, b0]); ib += 1
            out = orient(out)
            # deviation check on the true surface
            worst = 0.0
            for t in out:
                P = np.array([V[i] for i in t])
                for w in ((1/3, 1/3, 1/3), (0.5, 0.5, 0), (0, 0.5, 0.5), (0.5, 0, 0.5)):
                    q = w[0] * P[0] + w[1] * P[1] + w[2] * P[2]
                    uvq = sas.ValueOfUV(gp_Pnt(*q), 1e-6)
                    worst = max(worst, surf.Value(uvq.X(), uvq.Y()).Distance(gp_Pnt(*q)))
            if worst <= max_dev:
                F += out
                filled += 2
                loops = [l for l in loops if l is not on[0][0] and l is not on[1][0]]
                continue
            print(f"   band fill rejected: deviation {worst:.3f} mm", flush=True)
        for loop in loops:
            pts = [gp_Pnt(*V[i]) for i in loop]
            uv = [sas.ValueOfUV(p, 1e-4) for p in pts]
            if max(sas.Gap() for _ in [0]) > 1e-2:
                pass
            dev = max(surf.Value(q.X(), q.Y()).Distance(p) for q, p in zip(uv, pts))
            if dev > 1e-3:
                continue                                   # loop not on this face
            U = np.array([[q.X(), q.Y()] for q in uv])
            if surf.IsUPeriodic():                        # unwrap across the seam
                per = surf.UPeriod()
                for k in range(1, len(U)):
                    while U[k, 0] - U[k - 1, 0] > per / 2: U[k, 0] -= per
                    while U[k, 0] - U[k - 1, 0] < -per / 2: U[k, 0] += per
            # scale u,v to comparable lengths for well-shaped ears
            p0 = surf.Value(*U.mean(0))
            du = surf.Value(U.mean(0)[0] + 1e-3, U.mean(0)[1]).Distance(p0) / 1e-3
            dv = surf.Value(U.mean(0)[0], U.mean(0)[1] + 1e-3).Distance(p0) / 1e-3
            S = U * [du, dv]
            tris = _earclip([tuple(x) for x in S])
            if tris is None:
                continue
            # local triangle list over UV points (indices into Ul), refine by centroid insertion
            Ul = [tuple(x) for x in U]
            gid = list(loop)
            T = [list(t) for t in tris]
            def P3(u):
                q = surf.Value(u[0], u[1]); return np.array([q.X(), q.Y(), q.Z()])
            def tri_dev(t):
                A, B, C = (np.array(P3(Ul[i])) for i in t)
                worst = 0.0
                for w in ((1/3, 1/3, 1/3), (0.5, 0.5, 0), (0, 0.5, 0.5), (0.5, 0, 0.5)):
                    flat = w[0] * A + w[1] * B + w[2] * C
                    uu = tuple(w[0] * np.array(Ul[t[0]]) + w[1] * np.array(Ul[t[1]]) + w[2] * np.array(Ul[t[2]]))
                    worst = max(worst, np.linalg.norm(P3(uu) - flat))
                return worst
            for _ in range(rounds):
                newT = []
                for t in T:
                    if tri_dev(t) > max_dev * 0.5:
                        c = tuple(np.mean([Ul[i] for i in t], axis=0))
                        Ul.append(c); gid.append(None); ci = len(Ul) - 1
                        newT += [[t[0], t[1], ci], [t[1], t[2], ci], [t[2], t[0], ci]]
                    else:
                        newT.append(t)
                T = newT
            worst = max(tri_dev(t) for t in T)
            if worst > max_dev:
                print(f"   hole fill rejected: deviation {worst:.3f} mm", flush=True)
                continue
            # emit: map local -> global vertex ids (new interior points appended)
            for k in range(len(Ul)):
                if gid[k] is None:
                    V.append(tuple(P3(Ul[k]))); gid[k] = len(V) - 1
            # orientation: the loop runs opposite to its neighbours' edges, so CCW ears over the loop order
            # give triangles consistent with the neighbours iff the loop was CCW in UV; fix by testing one edge
            out = orient([[gid[a], gid[b], gid[c]] for a, b, c in T])
            F += out
            filled += 1
    return np.array(V), np.array(F, int), filled, len(loops)
