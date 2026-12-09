"""Post-save fix: set head.xMin/yMin/xMax/yMax to DreamHan's values and repair
checksums (fontTools recalculates the bbox from glyf, DreamHan sets y to
ascent/descent instead)."""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKSUM_MAGIC = 0xB1B0AFBA
HEAD_BBOX_OFFSET = 36  # xMin


def table_directory(data):
    num = struct.unpack(">H", data[4:6])[0]
    recs = {}
    for i in range(num):
        base = 12 + 16 * i
        tag = data[base:base + 4].decode("latin-1")
        csum, off, length = struct.unpack(">III", data[base + 4:base + 16])
        recs[tag] = (base + 4, csum, off, length)
    return recs


def calc_checksum(buf):
    if len(buf) % 4:
        buf = buf + b"\0" * (4 - len(buf) % 4)
    total = 0
    for (v,) in struct.iter_unpack(">I", buf):
        total += v
    return total & 0xFFFFFFFF


def patch(path, bbox):
    with open(path, "rb") as fh:
        data = bytearray(fh.read())
    recs = table_directory(data)
    _, _, head_off, head_len = recs["head"]
    # zero checkSumAdjustment first so table checksums are independent of it
    struct.pack_into(">I", data, head_off + 8, 0)
    struct.pack_into(">hhhh", data, head_off + HEAD_BBOX_OFFSET, *bbox)
    head_csum = calc_checksum(bytes(data[head_off:head_off + head_len]))
    struct.pack_into(">I", data, recs["head"][0], head_csum)
    total = calc_checksum(bytes(data))
    struct.pack_into(">I", data, head_off + 8, (CHECKSUM_MAGIC - total) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(data)
    return bbox


if __name__ == "__main__":
    from fontTools.ttLib import TTFont
    dream = TTFont(os.path.join(ROOT, "src", "DreamHanSerif-W1.ttc"), fontNumber=0)["head"]
    bbox = (dream.xMin, dream.yMin, dream.xMax, dream.yMax)
    names = sys.argv[1:] or ["SC", "TC", "HC", "K", "J"]
    for lang in names:
        path = os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % lang)
        if not os.path.exists(path):
            print("skip", path)
            continue
        patch(path, bbox)
        f = TTFont(path)
        print(lang, "head bbox", (f["head"].xMin, f["head"].yMin,
                                  f["head"].xMax, f["head"].yMax),
              "bad checksums", f.reader.checkChecksums)