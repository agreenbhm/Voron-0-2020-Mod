"""Export every leaf solid of the STEP assembly (world placement) to BREP, with an index."""
import sys, json, os, re
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.BRepTools import BRepTools
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.IFSelect import IFSelect_RetDone

path, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader()
r.SetNameMode(True)
assert r.ReadFile(path) == IFSelect_RetDone
r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())


def name(lab):
    a = TDataStd_Name()
    if lab.FindAttribute(TDataStd_Name.GetID_s(), a):
        return a.Get().ToExtString()
    return "?"


index = []


def walk(lab, loc, path):
    nm = name(lab)
    proto = lab
    if st.IsReference_s(lab):
        ref = TDF_Label()
        st.GetReferredShape_s(lab, ref)
        loc = loc.Multiplied(st.GetLocation_s(lab))
        proto = ref
    p = path + [nm]
    if st.IsAssembly_s(proto):
        comps = TDF_LabelSequence()
        st.GetComponents_s(proto, comps)
        for i in range(1, comps.Length() + 1):
            walk(comps.Value(i), loc, p)
        return
    shp = st.GetShape_s(proto).Moved(loc)
    b = Bnd_Box()
    BRepBndLib.Add_s(shp, b, True)
    if b.IsVoid():
        return
    i = len(index)
    fn = f"{i:04d}_" + re.sub(r"[^A-Za-z0-9]+", "_", nm)[:40] + ".brep"
    BRepTools.Write_s(shp, os.path.join(outdir, fn))
    index.append({"i": i, "file": fn, "path": "/".join(p[1:]), "proto": name(proto),
                  "bbox": [round(v, 3) for v in b.Get()]})


free = TDF_LabelSequence()
st.GetFreeShapes(free)
for i in range(1, free.Length() + 1):
    walk(free.Value(i), TopLoc_Location(), [])
json.dump(index, open(os.path.join(outdir, "index.json"), "w"), indent=1)
print(len(index), "parts written")
