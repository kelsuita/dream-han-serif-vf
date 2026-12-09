import sys, io, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTFont, TTCollection
from fontTools.varLib import instancer

VF = r"C:\Users\28644\Documents\项目\dream_han_serif_font\vf_src\SourceHanSerifSC-VF.otf"

def outline_points(font, glyphname):
    gs = font.getGlyphSet()
    g = gs[glyphname]
    pen_pts = []
    from fontTools.pens.recordingPen import RecordingPen
    rec = RecordingPen()
    g.draw(rec)
    bb = g.width, None
    # bbox via bounds pen
    from fontTools.pens.boundsPen import BoundsPen
    bp = BoundsPen(gs)
    g.draw(bp)
    return bp.bounds

def gname(font, cp):
    return font.getBestCmap().get(cp, None)

def inst(t):
    f = TTFont(VF)
    if "avar" in f:
        del f["avar"]
    u = 250 + 650 * t
    t0 = time.time()
    out = instancer.instantiateVariableFont(f, {"wght": u}, inplace=True, optimize=True)
    print("instantiated t=%.4f (wght %.1f) in %.1fs" % (t, u, time.time() - t0), flush=True)
    return out

cps = [0x6C38, 0x4E00, 0x56FD, 0x0041, 0x4E2D, 0x5B57]
targets = {"W7": 6 / 26, "W14": 13 / 26, "W27": 1.0, "W1": 0.0}

vh = {k: inst(t) for k, t in targets.items()}
for wt in [7, 14, 27, 1]:
    f = TTCollection(rf"C:\Users\28644\Documents\项目\dream_han_serif_font\src\DreamHanSerif-W{wt}.ttc", lazy=True).fonts[0]
    key = "W%d" % wt
    print("==", key)
    for cp in cps:
        gn = gname(f, cp)
        gn2 = gname(vh[key], cp)
        if gn is None or gn2 is None:
            print("  cp %04X missing" % cp, gn, gn2)
            continue
        b1 = outline_points(f, gn)
        b2 = outline_points(vh[key], gn2)
        s = 1000.0 / 2048.0
        b1s = tuple(round(v * s, 1) for v in b1) if b1 else b1
        print("  U+%04X dream=%s vf=%s" % (cp, b1s, tuple(round(v, 1) for v in b2) if b2 else b2))