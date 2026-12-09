"""Convert DreamHan Serif (static instances of Source Han Serif VF) back into a
TrueType variable font (glyf/gvar), keeping DreamHan's weight ladder 250..900.

Pipeline per language:
  1. open SourceHanSerif<L>-VF.otf (CFF2, 1 region => linear 2-master design space)
  2. drop avar so user coordinate == normalized coordinate
  3. draw every glyph at wght=250 and wght=900, convert cubic -> quadratic
     *jointly* (curves_to_quadratic) so the two masters stay interpolatable
  4. scale 1000 -> 2048 UPM (DreamHan convention), rebuild glyf/hmtx/vmtx
  5. varLib.build with 2 masters, then apply DreamHan naming/metrics
"""
import argparse
import pickle
import copy
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from fontTools.cu2qu.cu2qu import curves_to_quadratic
from fontTools.cu2qu.ufo import GetSegmentsPen
from fontTools.misc.roundTools import otRound
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_head_bbox import patch as patch_head_bbox  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCALE = 2048.0 / 1000.0
ERR = 1.0  # font units at 1000 upem == 0.001 em


def segments(glyph):
    pen = GetSegmentsPen()
    glyph.draw(pen)
    return pen.segments


def to_quadratic_pair(s0, s1):
    if len(s0) != len(s1):
        raise ValueError("segment count %d vs %d" % (len(s0), len(s1)))
    out0, out1 = [], []
    for a, b in zip(s0, s1):
        if a[0] != b[0]:
            raise ValueError("segment type %r vs %r" % (a[0], b[0]))
        if a[0] == "curve":
            q0, q1 = curves_to_quadratic([a[1], b[1]], [ERR, ERR])
            out0.append(("qcurve", q0))
            out1.append(("qcurve", q1))
        else:
            out0.append(a)
            out1.append(b)
    return out0, out1


def scale_point(p):
    return (otRound(p[0] * SCALE), otRound(p[1] * SCALE))


def scale_segments(segs):
    out = []
    for tag, args in segs:
        if tag in ("move", "line"):
            out.append((tag, (scale_point(args[0]),)))
        elif tag == "qcurve":
            pts = tuple(scale_point(p) if p is not None else None for p in args)
            out.append((tag, pts))
        else:
            out.append((tag, args))
    return out


def make_ttglyph(segs):
    pen = TTGlyphPen(None)
    for tag, args in segs:
        if tag == "move":
            pen.moveTo(args[0])
        elif tag == "line":
            pen.lineTo(args[0])
        elif tag == "qcurve":
            pen.qCurveTo(*args[1:])
        elif tag == "curve":
            pen.curveTo(*args[1:])
        elif tag == "close":
            pen.closePath()
        elif tag == "end":
            pen.endPath()
        else:
            raise ValueError(tag)
    return pen.glyph()


def build_master_data(font, order, limit=None, log_every=5000):
    gs0 = font.getGlyphSet(location={"wght": 250})
    gs1 = font.getGlyphSet(location={"wght": 900})
    vorg = font["VORG"]
    vorg_default = vorg.defaultVertOriginY
    vorg_rec = vorg.VOriginRecords or {}
    glyf0, glyf1 = {}, {}
    hm0, hm1 = {}, {}
    vm0, vm1 = {}, {}
    names = order if limit is None else order[:limit]
    t0 = time.time()
    for i, name in enumerate(names):
        g0, g1 = gs0[name], gs1[name]
        s0, s1 = segments(g0), segments(g1)
        q0, q1 = to_quadratic_pair(s0, s1)
        tg0 = make_ttglyph(scale_segments(q0))
        tg1 = make_ttglyph(scale_segments(q1))
        glyf0[name], glyf1[name] = tg0, tg1
        vy = otRound(vorg_rec.get(name, vorg_default) * SCALE)
        hm0[name] = [otRound(g0.width * SCALE), 0]
        hm1[name] = [otRound(g1.width * SCALE), 0]
        for tg in (tg0, tg1):
            tg.recalcBounds(None)
        if tg0.numberOfContours:
            hm0[name][1] = tg0.xMin
        if tg1.numberOfContours:
            hm1[name][1] = tg1.xMin
        if g0.height is not None:
            vm0[name] = [otRound(g0.height * SCALE), vy - (tg0.yMax if tg0.numberOfContours else 0)]
            vm1[name] = [otRound(g1.height * SCALE), vy - (tg1.yMax if tg1.numberOfContours else 0)]
        if log_every and (i + 1) % log_every == 0:
            print("  %d/%d glyphs  %.1fs" % (i + 1, len(names), time.time() - t0), flush=True)
    print("  glyph conversion done: %d in %.1fs" % (len(names), time.time() - t0), flush=True)
    return (glyf0, hm0, vm0), (glyf1, hm1, vm1)


def make_master(src, order, glyf, hmtx, vmtx):
    m = TTFont()
    m.sfntVersion = "\x00\x01\x00\x00"
    m.setGlyphOrder(order)
    for tag in ("head", "hhea", "maxp", "OS/2", "post", "cmap", "name", "vhea",
                "GSUB", "GPOS", "GDEF", "BASE"):
        if tag in src:
            m[tag] = copy.deepcopy(src[tag])
    m["head"].unitsPerEm = 2048
    m["head"].indexToLocFormat = 0
    m["post"].formatType = 3.0
    m["post"].extraNames = []
    m["post"].mapping = {}
    glyfTable = newTable("glyf")
    glyfTable.glyphOrder = order
    glyfTable.glyphs = glyf
    m["glyf"] = glyfTable
    m["loca"] = newTable("loca")
    hmtxTable = newTable("hmtx")
    hmtxTable.metrics = {k: tuple(v) for k, v in hmtx.items()}
    m["hmtx"] = hmtxTable
    if vmtx:
        vmtxTable = newTable("vmtx")
        vmtxTable.metrics = {k: tuple(v) for k, v in vmtx.items()}
        m["vmtx"] = vmtxTable
    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.numGlyphs = len(order)
    for k, v in dict(maxZones=1, maxTwilightPoints=0, maxStorage=0, maxFunctionDefs=0,
                     maxInstructionDefs=0, maxStackElements=0, maxSizeOfInstructions=0,
                     maxComponentElements=0, maxComponentDepth=0).items():
        setattr(maxp, k, v)
    m["maxp"] = maxp
    return m


LANG_INFO = {
    "SC": dict(idx=0, family="Dream Han Serif SC VF", zh="梦源宋体 SC VF",
               zh_lang=0x804, en_src="Dream Han Serif SC", zh_src="梦源宋体 SC"),
    "TC": dict(idx=1, family="Dream Han Serif TC VF", zh="夢源明體 TC VF",
               zh_lang=0x404, en_src="Dream Han Serif TC", zh_src="夢源明體 TC"),
    "HC": dict(idx=2, family="Dream Han Serif HC VF", zh="夢源明體 HC VF",
               zh_lang=0x404, en_src="Dream Han Serif HC", zh_src="夢源明體 HC"),
    "J": dict(idx=3, family="Dream Han Serif J VF", zh=None,
              zh_lang=None, en_src="Dream Han Serif J", zh_src=None),
    "K": dict(idx=4, family="Dream Han Serif K VF", zh=None,
              zh_lang=None, en_src="Dream Han Serif K", zh_src=None),
}


def set_names(font, dream, cfg, ps_name):
    family, zh = cfg["family"], cfg["zh"]
    name = font["name"]
    name.names = []
    for r in dream["name"].names:
        if r.nameID in (0, 5, 7, 8, 9, 10, 11, 12, 13, 14):
            txt = str(r)
            txt = txt.replace(cfg["en_src"] + " W1", family).replace(cfg["en_src"], family)
            if cfg["zh_src"] and zh:
                txt = txt.replace(cfg["zh_src"] + " W1", zh).replace(cfg["zh_src"], zh)
            name.setName(txt, r.nameID, r.platformID, r.platEncID, r.langID)
    version = "Version 3.03; Sans 2.005; Serif 2.003"
    rows = [(1, family, zh), (2, "Regular", "Regular"),
            (3, family + "; " + version, (zh + "; " + version) if zh else None),
            (4, family, zh), (6, ps_name, ps_name), (16, family, zh),
            (17, "Regular", "Regular")]
    for nid, en, zh_txt in rows:
        name.setName(en, nid, 3, 1, 0x409)
        name.setName(en, nid, 1, 0, 0)
        if zh_txt and cfg["zh_lang"]:
            name.setName(zh_txt, nid, 3, 1, cfg["zh_lang"])
            name.setName(zh_txt, nid, 1, 1, 25 if cfg["zh_lang"] == 0x804 else 19)


def add_fvar_instances(font, weights):
    from fontTools.ttLib.tables._f_v_a_r import NamedInstance
    fvar = font["fvar"]
    name = font["name"]
    nid = 300
    instances = []
    for i, w in enumerate(weights):
        label = "W%d" % (i + 1)
        name.setName(label, nid, 3, 1, 0x409)
        name.setName(label, nid, 1, 0, 0)
        inst = NamedInstance()
        inst.coordinates = {"wght": float(w)}
        inst.subfamilyNameID = nid
        inst.postscriptNameID = 0xFFFF
        instances.append(inst)
        nid += 1
    fvar.instances = instances
    return nid


def add_stat(font, weights, first_nid):
    from fontTools.otlLib.builder import buildStatTable
    if "STAT" in font:
        del font["STAT"]
    values = []
    for i, w in enumerate(weights):
        values.append(dict(value=w, name="W%d" % (i + 1), flags=0x2 if i == 0 else 0))
    buildStatTable(font, [dict(tag="wght", name="Weight", ordering=0, values=values)])


def add_mac_roman_cmap(font, dream):
    from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
    have = {(t.platformID, t.platEncID) for t in font["cmap"].tables}
    if (1, 0) in have:
        return
    for t in dream["cmap"].tables:
        if (t.platformID, t.platEncID) == (1, 0):
            sub = CmapSubtable.newSubtable(6)
            sub.platformID, sub.platEncID, sub.language = 1, 0, 0
            sub.cmap = dict(t.cmap)
            font["cmap"].tables.append(sub)
            return


def patch_tables(font, dream, cfg, ps_name, weights):
    set_names(font, dream, cfg, ps_name)
    add_mac_roman_cmap(font, dream)
    add_fvar_instances(font, weights)
    add_stat(font, weights, 0)
    for tag in ("head", "hhea", "vhea", "OS/2", "post", "gasp"):
        if tag in dream:
            font[tag] = copy.deepcopy(dream[tag])
    font["head"].unitsPerEm = 2048
    font["head"].indexToLocFormat = 0
    font["head"].glyphDataFormat = 0
    os2 = font["OS/2"]
    os2.version = 4
    os2.usWeightClass = 250
    os2.fsSelection = 1 << 8  # USE_TYPO_METRICS, same as DreamHan
    os2.usLowerOpticalPointSize = 0
    os2.usUpperOpticalPointSize = 0xFFFF
    if "BASE" in font:
        del font["BASE"]
    if "DSIG" in font:
        del font["DSIG"]


def apply_vertical_metrics(master, dream_metrics):
    """DreamHan's vmtx came from the 1000-upem statics; it disagrees with
    VORG - yMax by a few units on some glyphs, so copy it verbatim."""
    vm = master["vmtx"].metrics
    for g in list(vm):
        if g in dream_metrics:
            vm[g] = dream_metrics[g]


def build(lang, out_path, limit=None):
    from fontTools.designspaceLib import (AxisDescriptor, DesignSpaceDocument,
                                          SourceDescriptor)
    from fontTools import varLib

    from fontTools.ttLib import TTCollection

    info = LANG_INFO[lang]
    dcol1 = TTCollection(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), lazy=True)
    dream_w1 = dcol1.fonts[info["idx"]]
    dcol27 = TTCollection(os.path.join(ROOT, "src", "DreamHanSerif-W27.ttc"), lazy=True)
    dream_w27 = dcol27.fonts[info["idx"]]

    src_path = os.path.join(ROOT, "vf_src", "SourceHanSerif%s-VF.otf" % lang)
    print("opening", src_path, flush=True)
    font = TTFont(src_path)
    src_otl = {t: copy.deepcopy(font[t]) for t in ("GDEF", "GPOS", "GSUB") if t in font}
    if "avar" in font:
        # varLib asserts no avar; we want a linear user-space mapping anyway
        del font["avar"]
    order = font.getGlyphOrder()
    print("glyphs:", len(order), flush=True)

    cache = os.path.join(ROOT, "out", "cache", "%s-masters.pkl" % lang)
    if os.path.exists(cache):
        print("loading cached masters", cache, flush=True)
        with open(cache, "rb") as fh:
            (g0, h0, v0), (g1, h1, v1) = pickle.load(fh)
    else:
        (g0, h0, v0), (g1, h1, v1) = build_master_data(font, order, limit=limit)
        if limit:
            print("limit mode: skipping varLib build")
            return
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        with open(cache, "wb") as fh:
            pickle.dump(((g0, h0, v0), (g1, h1, v1)), fh, protocol=4)
        print("masters cached", flush=True)

    m0 = make_master(font, order, g0, h0, v0)
    m1 = make_master(font, order, g1, h1, v1)
    apply_vertical_metrics(m0, dream_w1["vmtx"].metrics)
    apply_vertical_metrics(m1, dream_w27["vmtx"].metrics)
    m0["maxp"].recalc(m0)
    m1["maxp"].recalc(m1)

    ds = DesignSpaceDocument()
    a = AxisDescriptor()
    a.name, a.tag = "Weight", "wght"
    a.minimum, a.default, a.maximum = 250, 250, 900
    ds.addAxis(a)
    for w, m, nm in ((250, m0, "ExtraLight"), (900, m1, "Heavy")):
        s = SourceDescriptor()
        s.name, s.font, s.location = nm, m, {"Weight": w}
        ds.addSource(s)
    weights = [250 + 25 * i for i in range(27)]
    for i, w in enumerate(weights):
        from fontTools.designspaceLib import InstanceDescriptor
        inst = InstanceDescriptor()
        inst.name = inst.styleName = "W%d" % (i + 1)
        inst.location = {"Weight": w}
        ds.addInstance(inst)

    print("varLib.build ...", flush=True)
    t0 = time.time()
    built = os.path.join(ROOT, "out", "cache", "%s-built.ttf" % lang)
    if os.path.exists(built):
        print("loading built VF", built, flush=True)
        vf = TTFont(built)
    else:
        vf, _, _ = varLib.build(ds, exclude=["BASE", "GDEF", "GPOS", "GSUB"])
        print("built in %.1fs" % (time.time() - t0), flush=True)
        if "BASE" in vf:
            del vf["BASE"]
        # NOTE: no avar. DreamHan's W1..W27 ladder is linear in normalized
        # design space (t=(k-1)/26), which matches Source Han Serif VF with
        # avar removed (verified against the static TTCs to <0.1 units).
        for tag, table in src_otl.items():
            vf[tag] = table
        os.makedirs(os.path.dirname(built), exist_ok=True)
        vf.save(built)
        print("built VF cached", flush=True)

    patch_tables(vf, dream_w1, info, "DreamHanSerif%sVF-Regular" % lang, weights)
    vf["maxp"].recalc(vf)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    print("saving", out_path, flush=True)
    vf.save(out_path)
    # fontTools recomputes head bbox from glyf; DreamHan instead stores
    # yMin/yMax = descent/ascent. Patch the bytes and repair checksums.
    dh = dream_w1["head"]
    patch_head_bbox(out_path, (dh.xMin, dh.yMin, dh.xMax, dh.yMax))
    print("size", os.path.getsize(out_path), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="SC")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = args.out or os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % args.lang)
    build(args.lang, out, limit=args.limit)
