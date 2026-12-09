"""Verify the merged Full VF against the five single-language faces.

Every probe is shaped inside Han text ([一, U+XXXX, 一]) and the middle glyph is
compared: characters such as U+3001 / U+2264 / U+2018 are Common script, and
shaped on their own they get the DFLT script, which never reaches the
per-language locl rules.  Isolated shaping is reported separately as an
informational check.
"""
import os
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["SC", "TC", "HC", "J", "K"]
TAGS = {"TC": "zh-hant", "HC": "zh-hk", "J": "ja", "K": "ko"}
CONTEXT = 0x4E00


def hb_font(path):
    with open(path, "rb") as fh:
        return hb.Font(hb.Face(fh.read()))


def shape(font, cp, lang=None, vertical=False, features=None, isolated=False):
    buf = hb.Buffer()
    buf.add_codepoints([cp] if isolated else [CONTEXT, cp, CONTEXT])
    buf.guess_segment_properties()
    if lang:
        buf.language = lang
    if vertical:
        buf.direction = "ttb"
    hb.shape(font, buf, features)
    glyphs = [i.codepoint for i in buf.glyph_infos]
    return glyphs[0] if isolated else (glyphs[1] if len(glyphs) == 3 else None)


def block_summary(cps):
    """How many residual codepoints fall in each Unicode block (rough labels)."""
    blocks = [
        (0x2000, 0x206F, "General Punctuation"),
        (0x2E80, 0x2EFF, "CJK Radicals Supplement"),
        (0x2F00, 0x2FDF, "Kangxi Radicals"),
        (0x3000, 0x303F, "CJK Symbols"),
        (0x3200, 0x33FF, "Enclosed CJK"),
        (0x3400, 0x4DBF, "Ext-A"),
        (0x4E00, 0x9FFF, "CJK Unified"),
        (0xF900, 0xFAFF, "CJK Compat"),
        (0xFF00, 0xFFEF, "Half/Full Forms"),
        (0x20000, 0x3FFFF, "Ext-B+"),
    ]
    out = {}
    for cp in cps:
        label = "other"
        for lo, hi, name in blocks:
            if lo <= cp <= hi:
                label = name
                break
        out[label] = out.get(label, 0) + 1
    return out


def main():
    full_path = os.path.join(ROOT, "out", "DreamHanSerifFullVF.ttf")
    full = hb_font(full_path)
    faces = {l: hb_font(os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % l)) for l in LANGS}

    tt = TTFont(full_path, lazy=True)
    cmap = tt.getBestCmap()
    try:  # checkChecksums=1 makes the reader raise on a bad checksum
        TTFont(full_path, checkChecksums=1)
        ck = "ok"
    except Exception as exc:
        ck = "BAD: %s" % exc
    print("cmap %d, glyphs %d, checksums %s" % (len(cmap), tt["maxp"].numGlyphs, ck))
    print("axes", [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in tt["fvar"].axes],
          "instances", len(tt["fvar"].instances))
    tags = {r.FeatureTag for r in tt["GSUB"].table.FeatureList.FeatureRecord}
    print("GSUB features %d, tags %d" % (
        len(tt["GSUB"].table.FeatureList.FeatureRecord), len(tags)))
    print("  extra tags present:", [t for t in ("jp78", "jp83", "jp90", "nlck") if t in tags])
    print("  core tags present:", [t for t in ("locl", "vert", "vrt2", "ccmp", "calt", "liga",
                                               "dlig", "aalt", "hist", "fwid", "hwid", "pwid",
                                               "ruby", "ljmo", "tjmo", "vjmo") if t in tags])
    print("tables", " ".join(sorted(tt.reader.keys())))

    cps = sorted(cmap)
    bad = {}
    missing = {}
    for vertical in (False, True):
        # default (no language tag) must match the SC face
        diff = [cp for cp in cps if shape(full, cp, vertical=vertical) !=
                shape(faces["SC"], cp, vertical=vertical)]
        print("%s default vs SC: %d mismatch" % ("V" if vertical else "H", len(diff)), diff[:5])
        for lang in ("TC", "HC", "J", "K"):
            face = faces[lang]
            d, miss = [], 0
            for cp in cps:
                # the face is shaped with its own language tag: the default
                # LangSys of the TC/HC/J/K faces is the simplified/default one
                want = shape(face, cp, lang=TAGS[lang], vertical=vertical)
                if not want:  # codepoint absent from this face
                    miss += 1
                    continue
                got = shape(full, cp, lang=TAGS[lang], vertical=vertical)
                if got != want:
                    d.append(cp)
            bad[(vertical, lang)] = d
            missing[(vertical, lang)] = miss
            print("%s %s: %d mismatch, %d cps absent from face" % (
                "V" if vertical else "H", lang, len(d), miss),
                [hex(c) for c in d[:5]])

    # optional Japanese features: compare with the J face using the same feature
    jface = faces["J"]
    for tag in ("jp78", "jp83", "jp90"):
        d = [cp for cp in cps
             if shape(full, cp, lang="ja", features={tag: True}) !=
             shape(jface, cp, lang="ja", features={tag: True})]
        print("feature %s vs J face: %d mismatch" % (tag, len(d)), [hex(c) for c in d[:5]])

    # informational: isolated shaping only reaches DFLT-script rules, so
    # Common-script punctuation is expected to differ from the per-language
    # faces.  These numbers are not failures.
    for lang in ("TC", "HC", "J", "K"):
        d = [cp for cp in cps
             if shape(full, cp, lang=TAGS[lang], isolated=True) !=
             shape(faces[lang], cp, isolated=True)]
        print("(info) %s isolated: %d differs from face" % (lang, len(d)),
              [hex(c) for c in d[:5]])

    total = sum(len(v) for v in bad.values())

    # A single substitution cannot send one glyph to two targets, so a codepoint
    # whose pre-rule glyph is shared with a codepoint that wants another target
    # is unfixable in a one-cmap font.  Split the residue into "explained by a
    # glyph collision" and "should have been fixed".
    for lang in ("TC", "HC", "J", "K"):
        groups = {}
        own = {}
        for cp in cps:
            got = shape(faces["SC"], cp, lang=TAGS[lang])
            want = shape(faces[lang], cp, lang=TAGS[lang])
            if got is None or not want:
                continue
            own[cp] = got
            groups.setdefault(got, {}).setdefault(want, []).append(cp)
        stuck = {g: w for g, w in groups.items() if len(w) > 1}
        explained = sum(1 for cp in bad.get((False, lang), [])
                        if len(groups.get(own.get(cp), {})) > 1)
        print("%s: %d horizontal residual, %d of them land on a glyph several "
              "codepoints share (%d such glyphs)" % (
                  lang, len(bad.get((False, lang), [])), explained, len(stuck)))
        print("    residual by block:", block_summary(bad.get((False, lang), [])))

    print("\nTOTAL language mismatches:", total)
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())