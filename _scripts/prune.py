import os, csv, sys, shutil
D = sys.argv[1]
drop_items = {"belt_bag"}
drop = {"raincoat": [2,4,5,10,11], "faux_fur_teddy_coat": [12], "jumpsuit": [6], "lace_blouse": [1],
        "workout_tank": [3,10], "sports_bra": [4,5], "one_piece_swimsuit": [6,9,11], "beach_cover_up": [12],
        "robe_kimono": [6], "slippers": [3], "weekender_duffel": [1], "block_heel_sandals": [7,12],
        "espadrilles_wedges": [11,12], "loafers": [10]}
rows = list(csv.DictReader(open(os.path.join(D, "metadata.csv"))))
keep = []
for r in rows:
    item = r["item"]; n = int(r["file"].split("_")[-1][:-4])
    if item in drop_items or n in drop.get(item, []):
        os.remove(os.path.join(D, r["file"])); continue
    keep.append(r)
for it in drop_items:
    for cat in os.listdir(D):
        p = os.path.join(D, cat, it)
        if os.path.isdir(p): shutil.rmtree(p)
# renumber
by = {}
for r in keep: by.setdefault(r["item"], []).append(r)
for item, lst in by.items():
    lst.sort(key=lambda r: r["file"])
    for i, r in enumerate(lst, 1):
        folder = os.path.dirname(r["file"]); new = f"{folder}/{item}_{i:02d}.jpg"
        if new != r["file"]:
            os.rename(os.path.join(D, r["file"]), os.path.join(D, new)); r["file"] = new
keep.sort(key=lambda r: r["file"])
w = csv.DictWriter(open(os.path.join(D, "metadata.csv"), "w", newline=""), fieldnames=list(keep[0].keys())); w.writeheader(); w.writerows(keep)
print(len(keep), "images,", len(by), "items")
