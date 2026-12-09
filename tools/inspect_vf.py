import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTFont

f = TTFont(r"C:\Users\28644\Documents\项目\dream_han_serif_font\vf_src\SourceHanSerifSC-VF.otf", lazy=True)
print("sfnt", f.sfntVersion, "tables", sorted(f.keys()))
print("glyphs", len(f.getGlyphOrder()))
fvar = f["fvar"]
for a in fvar.axes:
    print("axis", a.axisTag, a.minValue, a.defaultValue, a.maxValue, a.axisNameID, hex(a.flags))
print("instances:")
for inst in fvar.instances:
    print("  ", inst.coordinates, inst.subfamilyNameID, f["name"].getDebugName(inst.subfamilyNameID))
if "avar" in f:
    av = f["avar"]
    print("avar segments:", dict(av.segments))
else:
    print("no avar")
mv = f["MVAR"] if "MVAR" in f else None
if mv:
    print("MVAR records:", len(mv.table.ValueRecord))

os2 = f["OS/2"]
print("OS/2: upem", f["head"].unitsPerEm, "typo", os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap,
      "win", os2.usWinAscent, os2.usWinDescent, "hhea", f["hhea"].ascent, f["hhea"].descent, f["hhea"].lineGap)
print("OS/2 fsSelection", bin(os2.fsSelection), "usWeightClass", os2.usWeightClass)

gvar = f["gvar"] if "gvar" in f else None
if gvar is None:
    print("no gvar (CFF2)")
    cff2 = f["CFF2"]
    td = cff2.cff.topDictIndex[0]
    print("CFF2 varstore?", hasattr(td, "VarStore"))
    vs = td.VarStore
    print("region count", len(vs.VarData[0].VarRegionIndex) if vs else None)
    # dump regions
    if vs:
        regions = vs.VarRegionList.Region
        print("unique regions:", len(regions))
        for i, r in enumerate(regions[:40]):
            print("  ", i, [(ax.axis if hasattr(ax,'axis') else '?', ax.startCoord, ax.peakCoord, ax.endCoord) for ax in r.VarRegionAxis])