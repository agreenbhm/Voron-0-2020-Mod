import sys, json
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorTool, XCAFDoc_ColorGen, XCAFDoc_ColorSurf
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
path, idx = sys.argv[1], sys.argv[2]
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True)
r.ReadFile(path); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
def col(lab, shape=None):
    c = Quantity_Color()
    for t in (XCAFDoc_ColorSurf, XCAFDoc_ColorGen):
        if XCAFDoc_ColorTool.GetColor_s(lab, t, c):
            return c
    return None
out = []
def walk(lab, inherited):
    proto = lab
    c = col(lab)
    if st.IsReference_s(lab):
        ref = TDF_Label(); st.GetReferredShape_s(lab, ref); proto = ref
        c = c or col(proto)
    c = c or inherited
    if st.IsAssembly_s(proto):
        comps = TDF_LabelSequence(); st.GetComponents_s(proto, comps)
        for i in range(1, comps.Length() + 1):
            walk(comps.Value(i), c)
        return
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    bb = Bnd_Box(); BRepBndLib.Add_s(st.GetShape_s(proto), bb, True)
    if bb.IsVoid():
        return
    if c is None:  # try first face colour
        shp = st.GetShape_s(proto); e = TopExp_Explorer(shp, TopAbs_FACE)
        if e.More():
            cc = Quantity_Color()
            if ct.GetColor(e.Current(), XCAFDoc_ColorSurf, cc): c = cc
    out.append(None if c is None else [round(c.Red(), 3), round(c.Green(), 3), round(c.Blue(), 3)])
free = TDF_LabelSequence(); st.GetFreeShapes(free)
for i in range(1, free.Length() + 1):
    walk(free.Value(i), None)
I = json.load(open(idx))
print(len(out), len(I))
assert len(out) == len(I)
# leaf order matches extract_parts (same traversal, but extract skips void shapes) -> align by count
json.dump(out, open(idx.replace('index.json', 'colors_raw.json'), 'w'))
