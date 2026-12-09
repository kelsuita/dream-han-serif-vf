import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTFont
from collections import Counter

f = TTFont(r"C:\Users\28644\Documents\项目\dream_han_serif_font\vf_src\SourceHanSerifSC-VF.otf")
td = f["CFF2"].cff.topDictIndex[0]
print("FDArray len", len(td.FDArray))
fd0 = td.FDArray[0]
print("FD0 rawDict", fd0.rawDict.keys())
print("FD0 Private", fd0.Private)
if fd0.Private is not None:
    print("FD0 Private rawDict", fd0.Private.rawDict.keys())
    print("FD0 Private VarStore", getattr(fd0.Private, "VarStore", None))
cs = td.CharStrings
print("charstrings", len(cs.charStrings))
for name in ["A", "uni4E00".replace("uni4E00", "A")][:1]:
    pass
name = "A"
g = cs.charStrings[name]
g.decompile()
prog = g.program
ops = Counter(x for x in prog if isinstance(x, str))
print(name, "ops:", ops)
print("vsindex:", [(i, prog[i + 1]) for i, x in enumerate(prog) if x == "vsindex"][:10])
for i, x in enumerate(prog):
    if x == "blend":
        print("blend at", i, "prev:", prog[max(0, i - 8):i + 1])
        break
print("numRegions top", len(td.VarStore.otVarStore.VarRegionList.Region),
      "VarDataCount", td.VarStore.otVarStore.VarDataCount)