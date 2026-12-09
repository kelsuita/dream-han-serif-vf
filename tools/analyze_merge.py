"""Analyse whether the five language faces can be merged into one font."""
import os
import sys
from collections import Counter

from fontTools.ttLib import TTCollection
from fontTools.pens.recordingPen import RecordingPen

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LANGS = ["SC", "TC", "HC", "J", "K"]
IDX = dict(zip(LANGS, range(5)))

col = TTCollection(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), lazy=True)
fonts = {l: col.fonts[IDX[l]] for l in LANGS}

orders = {l: f.getGlyphOrder() for l, f in fonts.items()}
base = orders["SC"]
print("glyph counts:", {l: len(o) for l, o in orders.items()})
print("name sets identical:", all(set(o) == set(base) for o in orders.values()))
print("orders identical:", all(o == base for o in orders.values()))
if not all(o == base for o in orders.values()):
    for l in LANGS:
        same = sum(1 for a, b in zip(orders[l], base) if a == b)
        print("  %s identical positions: %d/%d" % (l, same, len(base)))

cmaps = {l: f.getBestCmap() for l, f in fonts.items()}
keys = set().union(*[set(c) for c in cmaps.values()])
print("cmap sizes:", {l: len(c) for l, c in cmaps.items()}, "union", len(keys))

conflicts = []
for cp in sorted(keys):
    names = {l: cmaps[l].get(cp) for l in LANGS}
    if len(set(v for v in names.values() if v)) > 1:
        conflicts.append((cp, names))
print("conflicting codepoints:", len(conflicts))
groups = Counter()
for cp, names in conflicts:
    sig = (names["SC"] == names["TC"], names["TC"] == names["HC"],
           names["SC"] == names["J"], names["J"] == names["K"])
    groups[sig] += 1
print("  (SC==TC, TC==HC, SC==J, J==K) ->", dict(groups))

print("\nGSUB structure per language:")
for l in LANGS:
    g = fonts[l]["GSUB"].table
    tags = sorted({fr.FeatureTag for fr in g.FeatureList.FeatureRecord})
    print(" ", l, "scripts", [s.ScriptTag for s in g.ScriptList.ScriptRecord],
          "features", len(g.FeatureList.FeatureRecord), "lookups", len(g.LookupList.Lookup))
    print("     tags", tags[:40])

g = fonts["SC"]["GSUB"].table
for sr in g.ScriptList.ScriptRecord:
    if sr.ScriptTag == "hani":
        script = sr.Script
        langs = [lr.LangSysTag for lr in script.LangSysRecord]
        print("hani lang systems:", langs, "default:", script.DefaultLangSys is not None)
        for lr in script.LangSysRecord:
            feats = [g.FeatureList.FeatureRecord[i].FeatureTag for i in lr.LangSys.FeatureIndex]
            print("  ", lr.LangSysTag, feats[:14])

# outlines compared by glyph index: faces share the drawing order position but
# assign different names to it, so name lookups would compare different glyphs
def outline_at(glyphSet, order, i):
    p = RecordingPen()
    glyphSet[order[i]].draw(p)
    return tuple(p.value)


gsets = {l: fonts[l].getGlyphSet() for l in LANGS}
ref = [outline_at(gsets["SC"], base, i) for i in range(len(base))]
print("\noutline check, index aligned, full %d glyphs:" % len(base))
print("  SC: %d unique outlines" % len(set(ref)))
for l in ("TC", "HC", "J", "K"):
    cur = [outline_at(gsets[l], orders[l], i) for i in range(len(orders[l]))]
    bad = [i for i in range(len(cur)) if ref[i] != cur[i]]
    print("  %s vs SC: %d/%d index mismatch" % (l, len(bad), len(cur)),
          "first:", bad[:5])

# conflicting codepoints whose glyphs exist in all five faces
present = [cp for cp, names in conflicts
           if all(names[l] in orders[l] for l in LANGS)]
print("\nconflicting codepoints with glyph present in all faces: %d/%d"
      % (len(present), len(conflicts)))