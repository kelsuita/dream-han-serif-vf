import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTFont

f = TTFont(r"C:\Users\28644\Documents\项目\dream_han_serif_font\vf_src\SourceHanSerifSC-VF.otf", lazy=True)
td = f["CFF2"].cff.topDictIndex[0]
vs = td.VarStore.otVarStore if hasattr(td.VarStore, "otVarStore") else td.VarStore
print(type(vs))
regions = vs.VarRegionList.Region
print("regions:", len(regions))
for i, r in enumerate(regions):
    print(i, [(ax.axis if isinstance(ax.axis, str) else ax.axis, ax.startCoord, ax.peakCoord, ax.endCoord) for ax in r.VarRegionAxis])
print("VarDataCount", vs.VarDataCount)
for i, vd in enumerate(vs.VarData[:3]):
    print("vardata", i, "items", vd.ItemCount, "regions", vd.VarRegionIndex)