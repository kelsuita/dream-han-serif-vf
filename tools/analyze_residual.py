"""Measure the residual gap between (SC font + lang tag) and each face."""
import os
import sys

import uharfbuzz as hb

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["SC", "TC", "HC", "J", "K"]
TAGS = {"TC": "zh-hant", "HC": "zh-hk", "J": "ja", "K": "ko"}


def load(lang):
    with open(os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % lang), "rb") as fh:
        data = fh.read()
    face = hb.Face(data)
    return hb.Font(face)


def shape(font, cp, lang=None, vertical=False):
    buf = hb.Buffer()
    buf.add_codepoints([cp])
    buf.guess_segment_properties()
    if lang:
        buf.language = lang
    if vertical:
        buf.direction = "ttb"
    hb.shape(font, buf)
    return [i.codepoint for i in buf.glyph_infos]


fonts = {l: load(l) for l in LANGS}
codepoints = sorted({cp for cp in range(0x110000)
                     if 0x20 <= cp and shape(fonts["SC"], cp)})
print("codepoints with glyphs:", len(codepoints), flush=True)

totals = {}
for vertical in (False, True):
    for l in ("TC", "HC", "J", "K"):
        bad = []
        for cp in codepoints:
            want = shape(fonts[l], cp, vertical=vertical)
            got = shape(fonts["SC"], cp, lang=TAGS[l], vertical=vertical)
            if got != want:
                bad.append(cp)
        totals[(vertical, l)] = bad
        print("%s %s residual %d" % ("vertical" if vertical else "horizontal", l, len(bad)), flush=True)
        print("   e.g.", [hex(c) for c in bad[:10]])

print()
union = set()
for k, v in totals.items():
    union |= set(v)
print("union of residual codepoints:", len(union))