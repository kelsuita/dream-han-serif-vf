"""Fast spot-check: compare a sample of glyph bboxes/advances between an output
VF and the DreamHan static TTCs at W1/W7/W14/W27."""
import os
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def bounds(glyphset, name):
    pen = BoundsPen(glyphset)
    glyphset[name].draw(pen)
    return pen.bounds


LANG_IDX = {"SC": 0, "TC": 1, "HC": 2, "J": 3, "K": 4}


def check(lang, n=3000):
    idx = LANG_IDX[lang]
    vf = TTFont(os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % lang))
    order = vf.getGlyphOrder()
    step = max(1, len(order) // n)
    sample = order[::step][:n]
    ref = TTFont(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), fontNumber=idx)
    ref_names = set(ref.getGlyphOrder())
    sample = [g for g in sample if g in ref_names]
    print("%s: sampling %d glyphs" % (lang, len(sample)), flush=True)
    rows = []
    for wk, w in ((1, 250), (7, 400), (14, 575), (27, 900)):
        f = TTFont(os.path.join(ROOT, "src", "DreamHanSerif-W%d.ttc" % wk), fontNumber=idx)
        dgs = f.getGlyphSet()
        vgs = vf.getGlyphSet(location={"wght": w})
        bad = 0
        adv = 0
        worst = 0.0
        for name in sample:
            b1, b2 = bounds(dgs, name), bounds(vgs, name)
            if (b1 is None) != (b2 is None):
                bad += 1
                continue
            if b1:
                dd = max(abs(a - b) for a, b in zip(b1, b2))
                worst = max(worst, dd)
                if dd > 2:
                    bad += 1
            if abs(dgs[name].width - vgs[name].width) > 1.0:
                adv += 1
        rows.append((wk, w, bad, worst, adv))
        print("  W%d wght %d: bbox>2 %d/%d worst %.2f advance>1 %d"
              % (wk, w, bad, len(sample), worst, adv), flush=True)
        del f, dgs
    return rows


if __name__ == "__main__":
    check(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3000)