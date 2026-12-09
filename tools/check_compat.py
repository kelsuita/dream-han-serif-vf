import sys, io, os, glob, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTCollection

SRC = r"C:\Users\28644\Documents\项目\dream_han_serif_font\src"

def wfiles():
    fs = glob.glob(os.path.join(SRC, "*.ttc"))
    return sorted(fs, key=lambda p: int(os.path.basename(p).split("-W")[1][:-4]))

def signature(font, face=0):
    f = font.fonts[face]
    order = f.getGlyphOrder()
    glyf = f["glyf"]
    sig = {}
    for gname in order:
        g = glyf[gname]
        if g.numberOfContours == 0:
            sig[gname] = (0,)
        elif g.isComposite():
            sig[gname] = (1, tuple((c.glyphName, c.x, c.y, bool(c.flags & 0x2)) for c in g.components))
        else:
            sig[gname] = (2, len(g.coordinates), tuple(g.endPtsOfContours),
                          tuple(1 if fl & 1 else 0 for fl in g.flags))
    return order, sig

files = wfiles()
ref_order, ref_sig = signature(TTCollection(files[0], lazy=True))
print("reference:", os.path.basename(files[0]), "glyphs:", len(ref_order), flush=True)

bad = 0
for f in files[1:]:
    t0 = time.time()
    order, sig = signature(TTCollection(f, lazy=True))
    name = os.path.basename(f)
    if order != ref_order:
        print("ORDER MISMATCH", name)
        bad += 1
        continue
    diffs = [g for g in ref_order if ref_sig.get(g) != sig.get(g)]
    print("%-24s glyphs=%d diffs=%d  (%.1fs)" % (name, len(order), len(diffs), time.time() - t0), flush=True)
    if diffs:
        bad += 1
        for g in diffs[:10]:
            a, b = ref_sig.get(g), sig.get(g)
            print("   ", g, "ref:", (a[0], a[1] if len(a) > 1 else None),
                  "this:", (b[0], b[1] if len(b) > 1 else None))
print("masters with mismatches:", bad)