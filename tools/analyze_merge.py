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
        langs = [lr.LangSysTag for lr in sr.ScriptRecord.LangSysRecord]
        print("hani lang systems:", langs)
        for lr in sr.ScriptRecord.LangSysRecord:
            feats = [g.FeatureList.FeatureRecord[i].FeatureTag for i in lr.LangSys.FeatureIndex]
            print("  ", lr.LangSysTag, feats[:14])

# outlines by name, full sample
def outline(font, name, gs):
    p = RecordingPen()
    gs[name].draw(p)
    return p.value


sample = base[::293]
print("\noutline check on %d sampled glyphs:" % len(sample))
for l in ("TC", "HC", "J", "K"):
    gl = fonts[l].getGlyphSet()
    gs = fonts["SC"].getGlyphSet()
    bad = [n for n in sample if outline(fonts[l], n, gl) != outline(fonts["SC"], n, gs)]
    print("  %s vs SC: %d mismatch" % (l, len(bad)), bad[:5])

# also the conflicting glyphs specifically
print("\nconflicting glyphs present in all fonts:",
      all(all(v in set(base) for v in names.values() if v) for _, names in conflicts))