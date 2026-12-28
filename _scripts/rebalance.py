"""Make the closet uneven like a real one: add pieces from _unused_pool/ and
drop whole item types back into it. Run after curate.py and swap.py.

ADD: pool files to bring in; each takes the next free number in its item folder.
DROP: item type -> pre-curation number of the one piece it had, so it returns
to the pool under its old name.

Usage: python3 _scripts/rebalance.py <dataset_dir>
"""
import os, csv, sys, shutil

ADD = [
    # more black tops
    "01_tops/black_tee/black_tee_02.jpg", "01_tops/ribbed_tank_top/ribbed_tank_top_02.jpg",
    "01_tops/crop_top/crop_top_06.jpg", "01_tops/silk_satin_blouse/silk_satin_blouse_07.jpg",
    "01_tops/cashmere_sweater/cashmere_sweater_05.jpg", "01_tops/cashmere_sweater/cashmere_sweater_06.jpg",
    # the same thing in other colours
    "01_tops/turtleneck/turtleneck_03.jpg", "01_tops/turtleneck/turtleneck_05.jpg",
    "01_tops/turtleneck/turtleneck_07.jpg", "01_tops/striped_button_down/striped_button_down_06.jpg",
    # plain work tops
    "01_tops/wrap_top/wrap_top_06.jpg", "01_tops/silk_satin_blouse/silk_satin_blouse_01.jpg",
    "01_tops/silk_satin_blouse/silk_satin_blouse_11.jpg", "01_tops/silk_satin_blouse/silk_satin_blouse_12.jpg",
    "01_tops/bow_tie_blouse/bow_tie_blouse_02.jpg", "01_tops/linen_shirt/linen_shirt_05.jpg",
    # more jeans
    "02_pants/straight_leg_jeans/straight_leg_jeans_09.jpg", "02_pants/straight_leg_jeans/straight_leg_jeans_10.jpg",
    "02_pants/skinny_jeans_blue/skinny_jeans_blue_09.jpg", "02_pants/boyfriend_mom_jeans/boyfriend_mom_jeans_08.jpg",
    "02_pants/black_skinny_jeans/black_skinny_jeans_06.jpg",
]
DROP = {"off_shoulder_top": 11, "peasant_boho_blouse": 7, "culottes_cropped_pants": 3,
        "plaid_check_trousers": 5, "floral_print_skirt": 2, "plaid_mini_skirt": 3, "romper": 1,
        "bucket_hat": 1, "headband": 4, "espadrilles_wedges": 4}

D = sys.argv[1]; P = os.path.join(D, "_unused_pool")
def load(p): return list(csv.DictReader(open(p)))
def save(p, rows):
    rows.sort(key=lambda r: r["file"])
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
closet, pool = load(os.path.join(D, "metadata.csv")), load(os.path.join(P, "metadata.csv"))

for item, n in DROP.items():
    rows = [r for r in closet if r["item"] == item]
    assert len(rows) == 1, (item, len(rows))
    r = rows[0]; back = f"{os.path.dirname(r['file'])}/{item}_{n:02d}.jpg"
    assert not os.path.exists(os.path.join(P, back)), back
    os.makedirs(os.path.dirname(os.path.join(P, back)), exist_ok=True)
    shutil.move(os.path.join(D, r["file"]), os.path.join(P, back))
    os.rmdir(os.path.join(D, os.path.dirname(r["file"])))
    closet.remove(r); r["file"] = back; pool.append(r)

for pfile in ADD:
    r = next(x for x in pool if x["file"] == pfile)
    d = os.path.dirname(pfile)
    n = 1 + sum(1 for x in closet if x["item"] == r["item"])
    new = f"{d}/{r['item']}_{n:02d}.jpg"
    assert not os.path.exists(os.path.join(D, new)), new
    shutil.move(os.path.join(P, pfile), os.path.join(D, new))
    pool.remove(r); r["file"] = new; closet.append(r)

save(os.path.join(D, "metadata.csv"), closet); save(os.path.join(P, "metadata.csv"), pool)
occ = os.path.join(D, "_by_occasion"); shutil.rmtree(occ)
for r in closet:
    for o in r["occasions"].split(";"):
        os.makedirs(os.path.join(occ, o), exist_ok=True)
        os.symlink(os.path.join("..", "..", r["file"]), os.path.join(occ, o, os.path.basename(r["file"])))
print(f"closet now {len(closet)} pieces, {len({r['item'] for r in closet})} item types; pool {len(pool)}")
