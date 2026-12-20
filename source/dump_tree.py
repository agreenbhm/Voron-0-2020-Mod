import sys, json, pickle
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.IFSelect import IFSelect_RetDone

path, out = sys.argv[1], sys.argv[2]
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

rows = []
def walk(lab, loc, path, depth):
    ref = TDF_Label()
    nm = name(lab)
    if st.IsReference_s(lab):
        st.GetReferredShape_s(lab, ref)
        loc = loc.Multiplied(st.GetLocation_s(lab))
        proto = ref
        nm = name(lab) or name(ref)
    else:
        proto = lab
    p = path + [nm]
    if st.IsAssembly_s(proto):
        comps = TDF_LabelSequence()
        st.GetComponents_s(proto, comps)
        for i in range(1, comps.Length() + 1):
            walk(comps.Value(i), loc, p, depth + 1)
    else:
        shp = st.GetShape_s(proto).Moved(loc)
        b = Bnd_Box()
        BRepBndLib.Add_s(shp, b, True)
        if b.IsVoid():
            return
        bb = b.Get()
        rows.append({"path": "/".join(p), "proto": name(proto), "bbox": [round(v, 2) for v in bb]})

free = TDF_LabelSequence()
st.GetFreeShapes(free)
for i in range(1, free.Length() + 1):
    walk(free.Value(i), TopLoc_Location(), [], 0)
json.dump(rows, open(out, "w"), indent=0)
print(len(rows), "leaf solids")
