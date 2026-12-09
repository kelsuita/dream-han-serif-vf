import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTFont, TTCollection

SRC = r"C:\Users\28644\Documents\项目\dream_han_serif_font\src\DreamHanSerif-W%d.ttc"
for wt in (1, 7, 14, 27):
    f = TTCollection(SRC % wt, lazy=True).fonts[0]
    os2 = f["OS/2"]
    hh = f["hhea"]
    print("W%d" % wt,
          "| upem", f["head"].unitsPerEm,
          "| typo", os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap,
          "| win", os2.usWinAscent, os2.usWinDescent,
          "| hhea", hh.ascent, hh.descent, hh.lineGap,
          "| class", os2.usWeightClass,
          "| fsSel", bin(os2.fsSelection),
          "| post", f["post"].formatType,
          "| gasp", f["gasp"].gaspRange if "gasp" in f else None,
          "| vhea", f["vhea"].ascent, f["vhea"].descent,
          "| in-gvar", "gvar" in f)
    print("   name:", [(n.nameID, n.platformID, n.platEncID, n.langID, str(n)) for n in f["name"].names if n.nameID in (1,2,3,4,6,16,17,21,22,25)])
    print("   head.flags", f["head"].flags, "macStyle", f["head"].macStyle)
    f.close()