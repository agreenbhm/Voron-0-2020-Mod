"""Wire-length change per harness run, stock V0.2 R1 vs the 2020 build.

Each run is routed along the frame (Manhattan path between its two ends, as wires are tied along
extrusions). The SKR Pico and the Pi stay where they are in stock; everything else is read from the
built model (work/bbox_new.json), so the numbers follow the real part positions. The toolhead umbilical
is checked over the whole XY travel (straight line from the rear tie point to the toolhead exit).

usage: python -I wires.py [out.md]
"""
import sys, os, json, itertools
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(ROOT, "work", "tree.json")))
BN = json.load(open(os.path.join(ROOT, "work", "bbox_new.json")))


def find(sub, excl=()):
    return [k for k, r in enumerate(T) if sub in r["path"] and not any(e in r["path"] for e in excl)]


def bb(i, new):
    return np.array(BN[str(i)][1] if new else T[i]["bbox"])


def group_bb(ids, new):
    a = np.array([bb(i, new) for i in ids if (str(i) in BN or not new)])
    return np.r_[a[:, :3].min(0), a[:, 3:].max(0)]


def ctr(b):
    return (b[:3] + b[3:]) / 2


def pt(ids, new, where="c"):
    b = group_bb(ids if isinstance(ids, list) else [ids], new)
    c = ctr(b)
    if where == "rear":       # connector on the rear face (motors)
        c[1] = b[4]
    if where == "bottom":
        c[2] = b[2]
    return c


def manh(a, b):
    return float(np.abs(np.asarray(a) - np.asarray(b)).sum())


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else None
    skr = find("Electronics:1/BTT SKR Pico:1/BTT SKR Pico MCU")
    pi = find("Electronics:1/Raspberry Pi 4:1/=>")
    psu = find("Electronics:1/LRS-150:1/=>")
    runs = []

    def run(name, a_ids, b_ids, a_where="c", b_where="c", note=""):
        s = manh(pt(a_ids, False, a_where), pt(b_ids, False, b_where))
        n = manh(pt(a_ids, True, a_where), pt(b_ids, True, b_where))
        runs.append((name, s, n, note))

    run("A motor -> SKR Pico", find("A Drive:1/Motor Assembly:1/Nema14:1"), skr, "rear")
    run("B motor -> SKR Pico", find("B Drive:1/Motor Assembly (1):1/Nema14 (1):1"), skr, "rear")
    zmot = find("Z Motor Assembly:1/200mm Integrated Leadscrew Stepper")
    run("Z motor -> SKR Pico", zmot, skr, "bottom")
    run("Z endstop switch -> SKR Pico", find("Z Endstop Assembly:1/Omron D2F Microswitch"), skr)
    run("Runout switch (rear right foot) -> SKR Pico", find("Runout Sensor Hardware:1/Omron D2F Microswitch"), skr)
    run("Electronics fan -> SKR Pico", find("Electronics Fan:1/3010 Axial Fan"), skr)
    run("Display -> SKR Pico / Pi", find("Display:1/V0 Display PCB"), skr, note="front skirt display moved 5 mm forward")
    run("Mains inlet -> PSU", find("Mains Inlet Foot:1/Mains Inlet:1"), psu)
    run("PSU -> SKR Pico", psu, skr, note="PSU and boards are not moved")
    chain_fix = find("IGUS Drag Chain:1/040-07-12:1")
    chain_mov = find("IGUS Drag Chain:1/040-07-12 (1):1")
    heater = find("100x100mm Silicone Bed Heater")
    run("Bed heater/thermistor -> drag chain (bed end)", heater, chain_mov, note="chain itself unchanged")
    run("Drag chain (frame end) -> SKR Pico", chain_fix, skr)
    tie = find("Frame:1/Printed Parts (13):1/Cable Tie")
    run("Umbilical tie (rear top) -> SKR Pico", tie, skr)

    # umbilical: tie point -> toolhead exit (top rear of the extruder motor), over the XY travel
    mot = find("Mini Stealthburner:1/36mm Round Stepper Motor")
    def exit_pt(new):
        b = group_bb(mot, new)
        c = ctr(b); c[1] = b[4]; c[2] = b[5]
        return c
    tie_s, tie_n = pt(tie, False), pt(tie, True)
    # travel relative to the modelled pose (stock nozzle y -91.85..28.15 with the model at y -1.85 +- ...):
    # sim.py works in nozzle coordinates; the modelled stock pose has the nozzle at NOZZLE0
    sys.path.insert(0, ROOT)
    nozzle0_s = np.array([0.0, -1.85, 0.0])
    xs, ys = (-60.0, 60.0), (-91.85, 28.15)
    def umb(new):
        e0, t = exit_pt(new), (tie_n if new else tie_s)
        best = 0.0
        for nx, ny in itertools.product(xs, ys):
            d = np.array([nx - nozzle0_s[0], ny - nozzle0_s[1], 0.0])
            e = e0 + d
            best = max(best, float(np.linalg.norm(e - t)))
        return best
    us, un = umb(False), umb(True)
    runs.append(("Umbilical tie -> toolhead (longest reach)", us, un, "straight line at the worst XY corner"))

    lines = ["| Run | Stock (mm, routed) | 2020 (mm) | Change | Add to stock harness |", "|---|---|---|---|---|"]
    for name, s, n, note in runs:
        d = n - s
        add = 0 if d <= 1.0 else int(np.ceil((d + 5) / 10.0) * 10)
        lines.append(f"| {name} | {s:.0f} | {n:.0f} | {d:+.1f} | {('+' + str(add) + ' mm') if add else 'none'} |")
    txt = "\n".join(lines)
    print(txt)
    if out:
        open(out, "w").write(txt + "\n")


if __name__ == "__main__":
    main()
