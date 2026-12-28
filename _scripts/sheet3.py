import os, sys, glob
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); T=85
for cat in sorted(d for d in os.listdir(src) if os.path.isdir(os.path.join(src,d))):
    items = sorted(os.listdir(os.path.join(src,cat)))
    for p in range(0, len(items), 17):
        ch = items[p:p+17]; S = Image.new("RGB",(12*T+150, len(ch)*(T+2)),"white"); dr=ImageDraw.Draw(S)
        for r,it in enumerate(ch):
            y=r*(T+2); dr.text((3,y+T//2),it[:24],fill="black")
            for k,f in enumerate(sorted(glob.glob(os.path.join(src,cat,it,"*.jpg")))):
                im=Image.open(f); im.thumbnail((T-4,T-4)); S.paste(im,(150+k*T,y))
                dr.text((150+k*T+2,y+1),str(k+1),fill="red")
        S.save(os.path.join(out,f"{cat}_{p//17}.jpg"),quality=80)
