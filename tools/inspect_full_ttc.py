"""Inspect the merged TTC: sharing, naming, metrics, shaping."""
import os
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTCollection

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["SC", "TC", "HC", "J", "K"]

path = os.path.join(ROOT, "out", "DreamHanSerifFullVF.ttc")
col = TTCollection(path, lazy=True)
print("faces:", len(col.fonts), "file %.1f MB" % (os.path.getsize(path) / 1048576))

offsets = {}
for i, f in enumerate(col.fonts):
    print(i, "|", f["name"].getDebugName(1), "|", f["name"].getDebugName(4),
          "| glyphs", f["maxp"].numGlyphs, "| inst", len(f["fvar"].instances),
          "| cmap", len(f.getBestCmap()), "| ps", f["name"].getDebugName(6))
    for tag in ("glyf", "loca", "gvar", "hmtx", "vmtx", "HVAR", "VVAR", "GSUB", "GPOS"):
        offsets.setdefault(tag, []).append(f.reader.tables[tag].offset)
for tag, offs in offsets.items():
    print("%-5s shared by %d/%d faces (offset %s)" % (
        tag, offs.count(offs[0]), len(offs), offs[0]))

with open(path, "rb") as fh:
    data = fh.read()
for i, lang in enumerate(LANGS):
    hbf = hb.Font(hb.Face(data, i))
    buf = hb.Buffer()
    buf.add_str("\u9aa8\u6b21\u4ee4")
    buf.guess_segment_properties()
    hb.shape(hbf, buf)
    print(lang, "shape 骨次令:", [gi.codepoint for gi in buf.glyph_infos],
          [p.x_advance for p in buf.glyph_positions])