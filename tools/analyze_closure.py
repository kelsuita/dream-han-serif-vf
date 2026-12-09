"""How many glyphs would a merged font actually need?

Closure = cmap targets + everything reachable from GSUB/GPOS.
"""
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTCollection

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["SC", "TC", "HC", "J", "K"]

col = TTCollection(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), lazy=True)
union = set()
per = {}
for i, lang in enumerate(LANGS):
    font = col.fonts[i]
    cmap_glyphs = set(font.getBestCmap().values())
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.notdef_outline = True
    opts.name_IDs = ["*"]
    opts.drop_tables = []
    s = subset.Subsetter(options=opts)
    s.populate(glyphs=cmap_glyphs)
    s._closure_glyphs(font)
    got = set(s.glyphs)
    per[lang] = got
    union |= got
    print("%s: cmap %d -> closure %d" % (lang, len(cmap_glyphs), len(got)), flush=True)

print("union of closures:", len(union))
print("union of all glyph names in file:", len(set().union(*[set(f.getGlyphOrder()) for f in col.fonts])))
for a in LANGS:
    for b in LANGS:
        if a < b:
            print("  %s\\%s exclusive %d" % (a, b, len(per[a] - per[b])))