import os, re, io, sys, csv, random, collections
import pyarrow.parquet as pq
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from closet import CLOSET

PV, OUT, N = sys.argv[1], sys.argv[2], int(sys.argv[3])
random.seed(26)
MENS = re.compile(r"\b(men'?s|mens|man|boys?)\b", re.I)
JUNK = re.compile(r"fuck|f\*ck|shit|bitch|phone case|iphone|ipad|keyboard|macbook|poster|book\b|\bart print|decal", re.I)
BLOCK = set(open(os.path.join(os.path.dirname(__file__), "block.txt")).read().split()) if os.path.exists(os.path.join(os.path.dirname(__file__), "block.txt")) else set()
KID = re.compile(r"\b(kids?|girls?|baby|toddler|junior)\b", re.I)

# load text/category index from all shards (no images yet)
rows = []
for f in sorted(os.listdir(PV)):
    t = pq.read_table(os.path.join(PV, f), columns=["category", "text", "item_ID"])
    for i, (c, x, iid) in enumerate(zip(*[t.column(k).to_pylist() for k in ("category", "text", "item_ID")])):
        rows.append((f, i, c, (x or "").lower(), iid))
print("indexed", len(rows))

used, picks = set(), collections.defaultdict(list)  # (shard,row) -> item
for folder, item, occ, cats, inc, exc in CLOSET:
    ci, ce = re.compile(inc, re.I) if inc else None, re.compile(exc, re.I) if exc else None
    pool = [r for r in rows if r[2] in cats and (not ci or ci.search(r[3])) and not (ce and ce.search(r[3]))
            and not MENS.search(r[3]) and not KID.search(r[3]) and not JUNK.search(r[3]) and r[4] not in BLOCK and (r[0], r[1]) not in used]
    random.shuffle(pool)
    seen_txt, chosen = set(), []
    for r in pool:
        if r[3] in seen_txt: continue
        seen_txt.add(r[3]); chosen.append(r)
        if len(chosen) >= N: break
    for r in chosen:
        used.add((r[0], r[1])); picks[r[0]].append((r[1], folder, item, occ, r))
    print(f"{folder}/{item}: {len(chosen)} (pool {len(pool)})")

meta = []
counters = collections.Counter()
for shard, lst in picks.items():
    t = pq.read_table(os.path.join(PV, shard), columns=["image"])
    col = t.column("image")
    for ri, folder, item, occ, r in sorted(lst):
        b = col[ri].as_py()["bytes"]
        im = Image.open(io.BytesIO(b))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA"); bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[-1]); im = bg
        im = im.convert("RGB")
        counters[item] += 1
        d = os.path.join(OUT, folder, item); os.makedirs(d, exist_ok=True)
        fn = f"{item}_{counters[item]:02d}.jpg"
        im.save(os.path.join(d, fn), quality=92)
        meta.append(dict(file=f"{folder}/{item}/{fn}", category=folder[3:], item=item, occasions=occ,
                         description=r[3], polyvore_category=r[2], polyvore_item_id=r[4], width=im.width, height=im.height))

meta.sort(key=lambda m: m["file"])
with open(os.path.join(OUT, "metadata.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(meta[0].keys())); w.writeheader(); w.writerows(meta)
print("wrote", len(meta))
