import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from fontTools.ttLib import TTCollection

files = sys.argv[1:]
for f in files:
    c = TTCollection(f, lazy=True)
    print("==", f, "faces:", len(c.fonts))
    for i, font in enumerate(c.fonts):
        name = font["name"]
        g = name.getDebugName
        print(i, "|", g(1), "|", g(2), "|", g(4), "|", g(6), "|", g(16), g(17))
        print("   tables:", sorted(font.keys()))
        if "fvar" in font:
            print("   AXES:", [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes])
    print()