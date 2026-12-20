"""Slice every STL with OrcaSlicer (Voron print settings, ABS) to prove it prints as exported.

--strict makes OrcaSlicer fail on non-critical warnings too, e.g. a part that needs support while support
is off, empty layers, or a part off the 120 x 120 bed. Each STL is sliced on its own; the result per part
is print time, filament and any warning. Parts that fail in the exported orientation are retried lying
on each of their other five sides, to report which orientation would work.

usage: python -I slice_all.py STL_DIR OUT_JSON [jobs]
"""
import sys, os, json, subprocess, tempfile, shutil, re, glob
from concurrent.futures import ThreadPoolExecutor

ORCA = "/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer"
HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE = os.path.join(HERE, "slicer")
# parts that print in their stock orientation with build-plate-only support (the only supported region is the
# 2020 X beam's seat pocket, 5 mm above the bed; side cheeks that would make it a bridge collide at Y max)
SUPPORT_OK = {"XY_Joint_Left_Lower_2020", "XY_Joint_Right_Lower_2020"}
SIDES = ["0,0,-1", "0,0,1", "1,0,0", "-1,0,0", "0,1,0", "0,-1,0"]


def slice_one(stl, ground=None):
    d = tempfile.mkdtemp(prefix="orca_")
    proc = "process_voron_support.json" if os.path.basename(stl)[:-4] in SUPPORT_OK else "process_voron.json"
    cmd = [ORCA, "--load-settings", f"{PROFILE}/machine_v0.json;{PROFILE}/{proc}",
           "--load-filaments", f"{PROFILE}/filament_abs.json"]
    if ground:
        cmd += ["--ground-face-normal", ground]
    cmd += ["--arrange", "1", "--allow-rotations", "--slice", "0", "--export-statistics", "--strict",
            "--debug", "2", "--logfile", os.path.join(d, "orca.log"), "--outputdir", d, stl]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=900, cwd=d)
        log = (p.stdout + p.stderr)
        st = os.path.join(d, "plate_1.statistics.json")
        stats = json.load(open(st))["summary"] if os.path.exists(st) else None
        for f in glob.glob(os.path.join(d, "orca.log*")):
            log += open(f, errors="replace").read()
        warn = []
        for l in log.splitlines():
            m = re.search(r"found (NON_)?CRITICAL slicing warnings?: (.*)|(No object is fully inside.*)|(is too (?:large|tall).*)", l)
            if m:
                w = (m.group(2) or m.group(3) or m.group(4)).strip()
                if w not in warn:
                    warn.append(w)
        return {"rc": p.returncode, "support": proc != "process_voron.json", "time_s": stats and stats["time"], "grams": stats and stats["weight"],
                "layers": stats and stats["layer_count"], "warnings": warn[-6:]}
    except subprocess.TimeoutExpired:
        return {"rc": -9, "warnings": ["timeout"]}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def job(stl):
    r = slice_one(stl)
    r["stl"] = os.path.basename(stl)
    if r["rc"] != 0 and not r.get("support"):
        r["alternatives"] = {}
        for g in SIDES[1:]:
            a = slice_one(stl, g)
            r["alternatives"][g] = a["rc"]
            if a["rc"] == 0:
                r["works_on_side"] = g
                r["alt_time_s"], r["alt_grams"] = a["time_s"], a["grams"]
                break
    return r


def main():
    stl_dir, out = sys.argv[1], sys.argv[2]
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    stls = sorted(glob.glob(os.path.join(os.path.abspath(stl_dir), "*.stl")))
    res = []
    with ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(job, stls):
            flag = ("SUP" if r.get("support") else "OK ") if r["rc"] == 0 else ("ALT" if r.get("works_on_side") else "BAD")
            t = r.get("time_s") or r.get("alt_time_s") or 0
            g = r.get("grams") or r.get("alt_grams") or 0
            print(f"{flag} {r['stl']:50s} {t / 60:6.1f} min {g:6.1f} g  {'; '.join(r['warnings'][-2:]) if r['rc'] else ''}", flush=True)
            res.append(r)
    json.dump(res, open(out, "w"), indent=1)
    ok = sum(r["rc"] == 0 for r in res)
    tt = sum((r.get("time_s") or r.get("alt_time_s") or 0) for r in res)
    gg = sum((r.get("grams") or r.get("alt_grams") or 0) for r in res)
    print(f"== {ok}/{len(res)} slice clean as exported; total {tt / 3600:.1f} h, {gg:.0f} g (one of each file)")


if __name__ == "__main__":
    main()
