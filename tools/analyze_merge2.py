"""Check whether the five faces are the same drawings in a different order/name."""
import os
import sys
from collections import Counter

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTCollection

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["SC", "TC", "HC", "J", "K"]
IDX = dict(zip(LANGS, range(5)))

col = TTCollection(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), lazy=True)
fonts = {l: col.fonts[IDX[l]] for l in LANGS}
orders = {l: f.getGlyphOrder() for l, f in fonts.items()}
gsets = {l: f.getGlyphSet() for l, f in fonts.items()}


def outline(gs, name):
    p = RecordingPen()
    gs[name].draw(p)
    return p.value


base = orders["SC"]
print("== same drawing at same index? (full scan, W1) ==")
for l in ("TC", "HC", "J", "K"):
    diff = []
    for i, name in enumerate(base):
        if outline(gsets[l], orders[l][i]) != outline(gsets["SC"], name):
            diff.append(i)
    print(" %s: %d/%d indices differ" % (l, len(diff), len(base)), diff[:10])

print("\n== outline sets equal? (name -> outline digest) ==")
digests = {}
for l in LANGS:
    d = Counter()
    for name in orders[l]:
        p = outline(gsets[l], name)
        d[repr(p)] += 1
    digests[l] = d
for l in LANGS:
    only = digests["SC"] - digests[l]
    extra = digests[l] - digests["SC"]
    print(" %s: outlines only in SC %d, only in %s %d" % (l, sum(only.values()), l, sum(extra.values())))

print("\n== conflicting codepoints: do the two glyphs differ? ==")
cmaps = {l: f.getBestCmap() for l, f in fonts.items()}
keys = set().union(*[set(c) for c in cmaps.values()])
same_shape = 0
diff_shape = 0
samples = []
for cp in sorted(keys):
    names = {l: cmaps[l].get(cp) for l in LANGS}
    vals = [v for v in names.values() if v]
    if len(set(vals)) == 1:
        continue
    shapes = {}
    for l, n in names.items():
        if n:
            shapes[l] = repr(outline(gsets[l], n))
    if len(set(shapes.values())) == 1:
        same_shape += 1
    else:
        diff_shape += 1
        if len(samples) < 10:
            samples.append((hex(cp), len(set(shapes.values())), {l: names[l] for l in LANGS}))
print(" identical outline despite different glyph name: %d" % same_shape)
print(" genuinely different outline: %d" % diff_shape)
for s in samples:
    print("  ", s[0], "distinct shapes", s[1], s[2])