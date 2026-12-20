"""usage: diag.py i:member [i:member ...]  -> overlap volume and bbox of new part i with 2020 member"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import frame2020 as F
O = os.path.join(ROOT, "work", "out")
M = {nm: wp.val().wrapped for nm, L, wp in F.frame_members() + F.tophat_members() + F.gantry_members() + F.bed_members()}
for a in sys.argv[1:]:
    i, nm = a.split(":", 1)
    s = load(os.path.join(O, f"{int(i):04d}.brep"))
    other = M[nm] if nm in M else load(os.path.join(O, f"{int(nm):04d}.brep"))
    c = common(s, other)
    print(i, nm, f"vol {volume(c):.2f}", "ovl", bbox(c).round(2), "part", bbox(s).round(2), "other", bbox(other).round(2))
