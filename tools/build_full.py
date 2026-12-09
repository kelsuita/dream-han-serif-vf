"""Build the merged "Full" variable font plus a 5-face TTC.

The five DreamHan faces share one outline pool (glyf/gvar/loca/hmtx/vmtx are
byte-identical); they differ in cmap, GSUB, GPOS and name.  So a single face can
reproduce all five if the language-dependent substitutions are expressed as
OpenType language systems:

  * cmap / outlines / metrics come from SC (the default face)
  * every codepoint whose drawing differs per language gets a `locl` rule,
    registered on that language's LangSys (ZHT / ZHH / JAN / KOR)
  * rules are derived with HarfBuzz, so horizontal and vertical forms, and the
    existing authored lookups, are accounted for exactly
  * J's optional Japanese features (jp78 / jp83 / jp90 / nlck) are copied in

Usage:
    python tools/build_full.py            # build Full VF
    python tools/build_full.py --ttc      # also build the 5-face TTC
    python tools/build_full.py --limit 2000   # quick smoke test
"""
import argparse
import copy
import os
import sys
import time

import uharfbuzz as hb
from fontTools.ttLib import TTFont, TTCollection
from fontTools.ttLib.tables import otTables

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ttf_vf as T  # noqa: E402
from fix_head_bbox import patch as patch_head_bbox  # noqa: E402

ROOT = T.ROOT
LANGS = ["SC", "TC", "HC", "J", "K"]
# BCP47 language that makes HarfBuzz pick DreamHan's language system
TAGS = {"TC": "zh-hant", "HC": "zh-hk", "J": "ja", "K": "ko"}
LANGSYS = {"TC": "ZHT ", "HC": "ZHH ", "J": "JAN ", "K": "KOR "}
EXTRA_FEATURES = ("jp78", "jp83", "jp90", "nlck")
WEIGHTS = [250 + 25 * i for i in range(27)]


def face_path(lang):
    return os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % lang)


def load_hb(path):
    with open(path, "rb") as fh:
        data = fh.read()
    return hb.Font(hb.Face(data))


def load_hb_bytes(data):
    return hb.Font(hb.Face(data))


CONTEXT = 0x4E00  # 一, used to give Common-script characters a Han run


def shape(font, cp, lang=None, vertical=False):
    """Glyph for one codepoint shaped *inside Han text*.

    U+3001, U+2264, U+2018 ... are Common script: shaped on their own,
    HarfBuzz picks the DFLT script and never reaches the per-language locl
    rules, so the probe is always wrapped in Han context and the middle glyph
    is returned.
    """
    buf = hb.Buffer()
    buf.add_codepoints([CONTEXT, cp, CONTEXT])
    buf.guess_segment_properties()
    if lang:
        buf.language = lang
    if vertical:
        buf.direction = "ttb"
    hb.shape(font, buf)
    glyphs = [i.codepoint for i in buf.glyph_infos]
    return glyphs[1] if len(glyphs) == 3 else None


def derive_rules(base_hb, faces, codepoints, key, log):
    """Map (glyph the current build yields) -> (glyph the language face yields).

    `base_hb` must already contain every earlier stage (authored locl, and for
    key="v" also the horizontal rules), so the mapping is keyed on the glyph the
    real chain produces and the new lookup can run last.

    A single substitution knows nothing about the codepoint: if several
    codepoints land on the same glyph but ask for different targets, one of them
    has to lose.  Those collisions are counted, and the majority target (with a
    preference for "leave it alone") is installed.
    """
    vertical = key == "v"
    rules = {}
    for lang in ("TC", "HC", "J", "K"):
        groups = {}  # glyph -> {target: [cps]}
        for cp in codepoints:
            want = shape(faces[lang], cp, lang=TAGS[lang], vertical=vertical)
            got = shape(base_hb, cp, lang=TAGS[lang], vertical=vertical)
            if not want or got is None:
                continue
            groups.setdefault(got, {}).setdefault(want, []).append(cp)
        mapping = {}
        collisions = 0
        for got, wants in groups.items():
            if len(wants) == 1:
                want = next(iter(wants))
            else:
                collisions += 1
                ranked = sorted(wants.items(), key=lambda kv: (-len(kv[1]), kv[0] != got))
                want = ranked[0][0]
                log("    collision glyph %d: %s -> keep %d" % (
                    got, {hex(t): len(c) for t, c in wants.items()}, want))
            if want != got:
                mapping[got] = want
        rules[lang] = mapping
        log("  %s %s: %d rules, %d collisions" % (key.upper(), lang, len(mapping), collisions))
    return rules


def attach_rules(base, gsub, rules, feat_tag, log):
    """Install one lookup per language and attach it to that language's feature."""
    for lang in ("TC", "HC", "J", "K"):
        mapping = rules[lang]
        if not mapping:
            continue
        li = add_lookup(gsub, make_subst_lookup(base, mapping))
        n = attach_lookup(gsub, LANGSYS[lang], feat_tag, li)
        log("  %s %s: lookup %d, %d substitutions, %d LangSys" % (
            lang, feat_tag, li, len(mapping), n))
        if not n:
            log("  !! no %s feature to attach to for %s" % (feat_tag, lang))


def hb_bytes(font):
    import io
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


def make_subst_lookup(font, mapping_by_gid):
    from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable

    order = font.getGlyphOrder()
    mapping = {order[k]: order[v] for k, v in mapping_by_gid.items()}
    lookup = buildLookup([buildSingleSubstSubtable(mapping)])
    lookup.LookupFlag = 0
    return lookup


def add_lookup(table, lookup):
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    return table.LookupList.LookupCount - 1


def add_feature(table, tag, lookup_indices):
    rec = otTables.FeatureRecord()
    rec.FeatureTag = tag
    feat = otTables.Feature()
    feat.FeatureParams = None
    feat.LookupListIndex = list(lookup_indices)
    feat.LookupCount = len(lookup_indices)
    rec.Feature = feat
    table.FeatureList.FeatureRecord.append(rec)
    table.FeatureList.FeatureCount = len(table.FeatureList.FeatureRecord)
    return table.FeatureList.FeatureCount - 1


def register_feature(table, feature_index, langsys_tag):
    """Add a FeatureRecord index to every LangSys with this tag (all scripts)."""
    n = 0
    for sr in table.ScriptList.ScriptRecord:
        for lr in sr.Script.LangSysRecord:
            if lr.LangSysTag != langsys_tag:
                continue
            ls = lr.LangSys
            if feature_index not in ls.FeatureIndex:
                ls.FeatureIndex.append(feature_index)
                ls.FeatureCount = len(ls.FeatureIndex)
                n += 1
    return n


def attach_lookup(table, langsys_tag, feat_tag, lookup_index):
    """Append a lookup to the LangSys's *existing* feature record with this tag.

    HarfBuzz resolves one feature record per tag per LangSys (the first match in
    LangSys.FeatureIndex), so a brand-new 'locl' record silently never runs.
    Every language already owns its own locl/vert record (JAN 315, KOR 316,
    ZHH 317, ZHS 318, ZHT 319, vert 426-431), so append there instead.
    """
    n = 0
    for sr in table.ScriptList.ScriptRecord:
        for lr in sr.Script.LangSysRecord:
            if lr.LangSysTag != langsys_tag:
                continue
            for fi in lr.LangSys.FeatureIndex:
                rec = table.FeatureList.FeatureRecord[fi]
                if rec.FeatureTag != feat_tag:
                    continue
                if lookup_index not in rec.Feature.LookupListIndex:
                    rec.Feature.LookupListIndex.append(lookup_index)
                    rec.Feature.LookupCount = len(rec.Feature.LookupListIndex)
                    n += 1
                break
    return n


def copy_extra_features(base, jfont, log):
    """Bring J's jp78/jp83/jp90/nlck into the merged GSUB.

    All four are SingleSubst lookups.  The faces name the same drawing
    differently, so the mapping is translated through glyph *indices* (shared
    glyph pool) into SC's names before rebuilding the lookup.
    """
    from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable

    bg = base["GSUB"].table
    jg = jfont["GSUB"].table
    sc_order = base.getGlyphOrder()
    j_index = {n: i for i, n in enumerate(jfont.getGlyphOrder())}

    def sc_name(name):
        return sc_order[j_index[name]]

    for tag in EXTRA_FEATURES:
        lookups = []
        for rec in jg.FeatureList.FeatureRecord:
            if rec.FeatureTag != tag:
                continue
            for li in rec.Feature.LookupListIndex:
                if li not in lookups:
                    lookups.append(li)
        if not lookups:
            log("  %s: not present" % tag)
            continue
        mapping = {}
        for li in lookups:
            for st in jg.LookupList.Lookup[li].SubTable:
                for key, value in st.mapping.items():
                    mapping[sc_name(key)] = sc_name(value)
        li = add_lookup(bg, buildLookup([buildSingleSubstSubtable(mapping)]))
        fi = add_feature(bg, tag, [li])
        n = register_feature(bg, fi, "JAN ")
        log("  copied %s: %d substitution(s), %d LangSys" % (tag, len(mapping), n))


def rename(font, dream, weights):
    cfg = dict(family="Dream Han Serif Full VF", zh="梦源宋体 Full VF", zh_lang=0x804,
               en_src="Dream Han Serif SC", zh_src="梦源宋体 SC")
    T.patch_tables(font, dream, cfg, "DreamHanSerifFullVF-Regular", weights)
    name = font["name"]
    # Traditional Chinese localisation of the same family
    for nid, txt in ((1, "夢源明體 Full VF"), (3, "夢源明體 Full VF; Version 3.03"),
                     (4, "夢源明體 Full VF"), (16, "夢源明體 Full VF")):
        name.setName(txt, nid, 3, 1, 0x404)
        name.setName(txt, nid, 1, 1, 19)


def build(limit=None, dry_run=False):
    t0 = time.time()
    base = TTFont(face_path("SC"))
    others = {l: TTFont(face_path(l)) for l in LANGS}

    order = base.getGlyphOrder()
    for l in LANGS[1:]:
        # names differ per face (post table), but glyf/loca are byte-identical,
        # so glyph index i is the same drawing in every face.
        if base.reader["loca"] != others[l].reader["loca"] or \
                base.reader["glyf"] != others[l].reader["glyf"]:
            raise SystemExit("face %s does not share SC's glyph data" % l)
    print("glyph data shared across all five faces", flush=True)

    cmap = base.getBestCmap()
    codepoints = sorted(cmap)
    if limit:
        codepoints = codepoints[:limit]
    print("codepoints:", len(codepoints), flush=True)

    hb_faces = {l: load_hb(face_path(l)) for l in LANGS}
    print("deriving horizontal rules with HarfBuzz ...", flush=True)
    h_rules = derive_rules(hb_faces["SC"], hb_faces, codepoints, "h", print)
    if dry_run:
        return None

    gsub = base["GSUB"].table
    before = len(gsub.LookupList.Lookup)

    # our lookups must run last: base lookups may already have substituted the
    # glyph (authored locl/vert), and the rules are keyed on their output.
    attach_rules(base, gsub, h_rules, "locl", print)

    # Vertical shaping runs the horizontal locl stage first, so the vertical
    # rules must be derived from the half-built font rather than the SC face.
    print("deriving vertical rules on the half-built font ...", flush=True)
    half = load_hb_bytes(hb_bytes(base))
    v_rules = derive_rules(half, hb_faces, codepoints, "v", print)
    attach_rules(base, gsub, v_rules, "vert", print)

    copy_extra_features(base, others["J"], print)
    print("GSUB lookups %d -> %d, features %d" % (
        before, len(gsub.LookupList.Lookup), len(gsub.FeatureList.FeatureRecord)), flush=True)

    rename(base, dream_w1(), WEIGHTS)
    # NOTE: no maxp.recalc -- the glyph data is untouched, and patch_tables
    # replaces head with DreamHan's (short loca format), so decompiling glyf
    # afterwards would read loca with the wrong format.  fontTools recomputes
    # indexToLocFormat when the glyf table is compiled.
    out = os.path.join(ROOT, "out", "DreamHanSerifFullVF.ttf")
    print("saving", out, flush=True)
    base.save(out)
    dh = dream_w1()["head"]
    patch_head_bbox(out, (dh.xMin, dh.yMin, dh.xMax, dh.yMax))
    print("size %.1f MB, %.0fs" % (os.path.getsize(out) / 1048576, time.time() - t0), flush=True)
    return out


_DREAM = {}


def dream_w1():
    """SC face of the static W1 collection (source of names/metrics)."""
    if "SC" not in _DREAM:
        col = TTCollection(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), lazy=True)
        _DREAM["SC"] = col.fonts[0]
    return _DREAM["SC"]


def build_ttc():
    """One file, five faces; glyf/gvar/metrics are shared automatically."""
    out = os.path.join(ROOT, "out", "DreamHanSerifFullVF.ttc")
    col = TTCollection()
    col.fonts = [TTFont(face_path(l)) for l in LANGS]
    print("saving", out, flush=True)
    col.save(out)
    print("ttc size %.1f MB" % (os.path.getsize(out) / 1048576), flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--ttc", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    build(limit=args.limit, dry_run=args.dry_run)
    if args.ttc and not args.dry_run:
        build_ttc()