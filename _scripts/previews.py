"""One contact sheet per category: every piece in the closet as a labelled tile.
Usage: python3 _scripts/previews.py <dataset_dir>"""
import os, sys, glob, shutil
from PIL import Image, ImageDraw

D = sys.argv[1]; OUT = os.path.join(D, "_previews"); T, LBL, COLS = 160, 18, 8
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
C = os.path.join(D, "closet")
for cat in sorted(c for c in os.listdir(C) if c[:2].isdigit()):
    files = sorted(glob.glob(os.path.join(C, cat, "*", "*.jpg")))
    rows = -(-len(files) // COLS)
    S = Image.new("RGB", (COLS * T, 30 + rows * (T + LBL)), "white"); dr = ImageDraw.Draw(S)
    dr.text((6, 8), f"{cat}  ({len(files)} pieces)", fill="black")
    for k, f in enumerate(files):
        x, y = (k % COLS) * T, 30 + (k // COLS) * (T + LBL)
        im = Image.open(f); im.thumbnail((T - 10, T - 10))
        S.paste(im, (x + (T - im.width) // 2, y + (T - im.height) // 2))
        dr.text((x + 4, y + T), os.path.basename(f)[:-4][:26], fill="#555")
    S.save(os.path.join(OUT, f"{cat}.jpg"), quality=85)
print("wrote", len(os.listdir(OUT)), "sheets")
