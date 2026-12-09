import sys, io, glob, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTCollection

rows = []
for f in sorted(glob.glob(r"C:\Users\28644\Documents\项目\dream_han_serif_font\src\*.ttc"),
                key=lambda p: int(os.path.basename(p).split("-W")[1][:-4])):
    c = TTCollection(f, lazy=True)
    f0 = c.fonts[0]
    rows.append((os.path.basename(f), f0["OS/2"].usWeightClass,
                 f0["OS/2"].usWidthClass, len(f0.getGlyphOrder()),
                 c.fonts[0]["name"].getDebugName(4)))
    c.close()
for r in rows:
    print("%-24s wclass=%3d width=%d glyphs=%d  %s" % r)
print("distinct glyph counts:", sorted({r[3] for r in rows}))
print("weight classes:", [r[1] for r in rows])