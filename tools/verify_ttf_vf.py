"""Verify DreamHanSerif<L>VF.ttf against the original static DreamHan TTCs."""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import os
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANG = sys.argv[1] if len(sys.argv) > 1 else "SC"
WEIGHTS = [1, 7, 14, 27]  # 250, 400, 575, 900
SAMPLE_CPS = [0x41, 0x61, 0x67, 0x73, 0x31, 0x4E00, 0x6C38, 0x56FD,
              0x5B57, 0x4E2D, 0x9ED1, 0x9F98, 0x9F50, 0x7676]


def bounds(gs, name):
    pen = BoundsPen(gs)
    gs[name].draw(pen)
    return pen.bounds


def main():
    vf = TTFont(os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % LANG))
    print("tables:", " ".join(sorted(t for t in vf.keys() if not t.startswith("Glyph"))))
    print("head upem", vf["head"].unitsPerEm, "bbox",
          (vf["head"].xMin, vf["head"].yMin, vf["head"].xMax, vf["head"].yMax))
    print("hhea", vf["hhea"].ascent, vf["hhea"].descent, vf["hhea"].lineGap,
          "advMax", vf["hhea"].advanceWidthMax)
    print("vhea", vf["vhea"].ascent, vf["vhea"].descent, vf["vhea"].lineGap)
    o = vf["OS/2"]
    print("OS/2 v%d fsSel %s wght %d typo %d/%d/%d win %d/%d" % (
        o.version, bin(o.fsSelection), o.usWeightClass, o.sTypoAscender,
        o.sTypoDescender, o.sTypoLineGap, o.usWinAscent, o.usWinDescent))
    print("fvar", [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in vf["fvar"].axes],
          "instances", len(vf["fvar"].instances))
    print("avar", "yes" if "avar" in vf else "no",
          "gvar", len(vf["gvar"].variations), "HVAR", "HVAR" in vf, "VVAR", "VVAR" in vf,
          "GDEF/GPOS/GSUB", all(t in vf for t in ("GDEF", "GPOS", "GSUB")))
    print("names", [(r.nameID, str(r)) for r in vf["name"].names
                    if r.platformID == 3 and r.langID == 0x409 and r.nameID < 20])

    names = vf.getGlyphOrder()
    print("glyphs", len(names))

    for wk in WEIGHTS:
        w = 250 + 25 * (wk - 1)
        dream = TTFont(os.path.join(ROOT, "src", "DreamHanSerif-W%d.ttc" % wk), fontNumber=0)
        dgs = dream.getGlyphSet()
        vgs = vf.getGlyphSet(location={"wght": w})
        bad_bounds = []
        bad_adv = []
        maxdiff = 0.0
        for name in names:
            if name not in dream.getGlyphOrder():
                continue
            db, vb = bounds(dgs, name), bounds(vgs, name)
            if (db is None) != (vb is None):
                bad_bounds.append((name, db, vb))
                continue
            if db is not None:
                d = max(abs(a - b) for a, b in zip(db, vb))
                maxdiff = max(maxdiff, d)
                if d > 2.0:
                    bad_bounds.append((name, db, vb))
            da, va = dgs[name].width, vgs[name].width
            if abs(da - va) > 1.0:
                bad_adv.append((name, da, va))
        print("W%d (wght %d): bbox>2units %d/%d maxdiff %.2f, advance mismatch %d"
              % (wk, w, len(bad_bounds), len(names), maxdiff, len(bad_adv)), flush=True)
        for row in bad_bounds[:6]:
            print("   bbox", row)
        for row in bad_adv[:6]:
            print("   adv", row)
        del dream

    vgs = vf.getGlyphSet(location={"wght": 250})
    d1f = TTFont(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), fontNumber=0)
    d1 = d1f.getGlyphSet()
    vcmap, dcmap = vf.getBestCmap(), d1f.getBestCmap()
    for cp in SAMPLE_CPS:
        vn, dn = vcmap.get(cp), dcmap.get(cp)
        if not vn or not dn:
            print("U+%04X missing %s %s" % (cp, vn, dn))
            continue
        vg, dg = vgs[vn], d1[dn]
        print("U+%04X %s adv vf/dream %s/%s bounds %s %s" % (
            cp, vn, vg.width, dg.width, bounds(vgs, vn), bounds(d1, dn)))


if __name__ == "__main__":
    main()