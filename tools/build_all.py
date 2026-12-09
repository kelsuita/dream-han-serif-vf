"""Build the variable font for one or more languages sequentially."""
import os
import sys
import traceback

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ttf_vf import ROOT, build

if __name__ == "__main__":
    langs = sys.argv[1:] or ["SC", "TC", "HC", "K", "J"]
    for lang in langs:
        out = os.path.join(ROOT, "out", "DreamHanSerif%sVF.ttf" % lang)
        print("=== %s -> %s" % (lang, out), flush=True)
        try:
            build(lang, out)
        except Exception:
            traceback.print_exc()
            print("!!! %s FAILED" % lang, flush=True)