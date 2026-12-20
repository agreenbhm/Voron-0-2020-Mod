"""Plot planar sections of parts. usage: secplot.py out.png axis coord 'json [[i_or_file, color, label],...]' [xlim ylim]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def section_lines(s, axis, c):
    v, f = mesh(s, 0.05)
    m = trimesh.Trimesh(v, f, process=False)
    n = [0, 0, 0]; n[axis] = 1
    o = [0, 0, 0]; o[axis] = c
    sec = m.section(plane_origin=o, plane_normal=n)
    if sec is None:
        return []
    ax2 = [k for k in range(3) if k != axis]
    V = sec.vertices
    out = []
    for e in sec.entities:
        out.append(V[e.points][:, ax2])
    return out


def plot(out, axis, c, items, lim=None, title=None):
    fig, ax = plt.subplots(figsize=(10, 10))
    for it in items:
        src, col = it[0], it[1]
        s = load(index()[src]) if isinstance(src, int) else (load(src) if isinstance(src, str) else src)
        for k, d in enumerate(section_lines(s, axis, c)):
            ax.plot(d[:, 0], d[:, 1], color=col, lw=1, label=(it[2] if len(it) > 2 and k == 0 else None))
    ax.set_aspect("equal"); ax.grid(True, lw=0.3)
    if lim:
        ax.set_xlim(lim[0]); ax.set_ylim(lim[1])
    names = "xyz"; ax2 = [names[k] for k in range(3) if k != axis]
    ax.set_xlabel(ax2[0]); ax.set_ylabel(ax2[1])
    ax.set_title(title or f"section {names[axis]}={c}")
    ax.legend(fontsize=7, loc="best")
    fig.savefig(out, dpi=110, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    out, axis, c, items = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), json.loads(sys.argv[4])
    lim = json.loads(sys.argv[5]) if len(sys.argv) > 5 else None
    plot(out, axis, c, items, lim)
