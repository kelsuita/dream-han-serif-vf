import zipfile, os, sys
src = r"C:\Users\28644\Downloads\DreamHanSerif.zip"
dst = r"C:\Users\28644\Documents\项目\dream_han_serif_font\src"
os.makedirs(dst, exist_ok=True)
with zipfile.ZipFile(src) as z:
    for info in z.infolist():
        out = os.path.join(dst, os.path.basename(info.filename))
        if os.path.exists(out) and os.path.getsize(out) == info.file_size:
            continue
        z.extract(info, dst)
        print("extracted", os.path.basename(info.filename), flush=True)
print("done", len(os.listdir(dst)))