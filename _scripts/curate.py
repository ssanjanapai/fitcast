"""Turn the store-sized catalog into one person's closet.

KEEP maps each wardrobe item to the image numbers (as they were before curation)
that she actually owns. Items not listed are dropped entirely. Everything not kept
is moved, not deleted, to _unused_pool/ with the same relative path, and its
metadata goes to _unused_pool/metadata.csv.

This was the first pass. swap.py and rebalance.py were applied after it, and
their changes are not in KEEP below. To rebuild the current closet, run all three in order.

Usage: python3 _scripts/curate.py <dataset_dir>
"""
import os, csv, sys, shutil

KEEP = {
    # tops (46)
    "white_tee": [3, 10, 11, 12], "black_tee": [1, 3, 6], "graphic_tee": [7, 11],
    "breton_striped_top": [7, 8], "ribbed_tank_top": [3, 8, 11], "silk_camisole": [1, 10],
    "lace_trim_cami": [11], "crop_top": [1], "bodysuit": [1, 8], "off_shoulder_top": [11],
    "corset_bustier_top": [1], "sequin_party_top": [5], "wrap_top": [10],
    "white_button_down_shirt": [7, 12], "striped_button_down": [5], "denim_chambray_shirt": [7],
    "silk_satin_blouse": [4, 9], "bow_tie_blouse": [6], "flannel_plaid_shirt": [8],
    "peasant_boho_blouse": [7], "linen_shirt": [2], "turtleneck": [1, 6],
    "cashmere_sweater": [7, 11], "cable_knit_sweater": [8], "oversized_chunky_sweater": [12],
    "cardigan": [7, 12], "hoodie": [5, 12], "crewneck_sweatshirt": [8],
    # pants (17)
    "skinny_jeans_blue": [6], "black_skinny_jeans": [7], "white_jeans": [8],
    "straight_leg_jeans": [4, 7], "boyfriend_mom_jeans": [5], "flared_bootcut_jeans": [9],
    "tailored_trousers": [1, 3], "wide_leg_trousers": [11, 12], "culottes_cropped_pants": [3],
    "leather_pants": [5], "cargo_utility_pants": [6], "joggers_sweatpants": [6, 11],
    "plaid_check_trousers": [5],
    # skirts (8)
    "pleated_midi_skirt": [6], "pencil_skirt": [7], "satin_slip_skirt": [10],
    "denim_mini_skirt": [9], "leather_mini_skirt": [3], "plaid_mini_skirt": [3],
    "maxi_skirt": [10], "floral_print_skirt": [2],
    # dresses & jumpsuits (18)
    "little_black_dress": [5, 11], "satin_slip_dress": [10], "wrap_dress": [6],
    "sheath_work_dress": [1], "bodycon_dress": [2], "floral_sundress": [3, 12],
    "maxi_dress": [1], "sweater_dress": [12], "shirt_dress": [11], "t_shirt_dress": [6],
    "cocktail_dress": [12], "sequin_party_dress": [11], "evening_gown": [9],
    "jumpsuit": [1], "romper": [1],
    # shorts (5)
    "denim_cutoff_shorts": [2, 6], "high_waisted_tailored_shorts": [12],
    "linen_cotton_shorts": [2], "athletic_running_shorts": [11, 12],
    # coats & jackets (11)
    "trench_coat": [2], "camel_wool_coat": [4], "long_wool_coat": [5], "puffer_jacket": [7],
    "leather_moto_jacket": [3], "denim_jacket": [5], "blazer": [3, 4], "raincoat": [2],
    "faux_fur_teddy_coat": [6], "utility_military_jacket": [1],
    # activewear & swim (12)
    "leggings": [1, 3, 4], "sports_bra": [1, 4, 7], "workout_tank": [1, 4],
    "one_piece_swimsuit": [3], "bikini": [2, 8], "beach_cover_up": [8],
    # loungewear (6)
    "pajama_set": [11, 12], "robe_kimono": [10], "slippers": [3], "cozy_socks": [1, 5],
    # shoes (21 pairs)
    "white_sneakers": [8], "running_trainers": [1], "black_pumps": [8], "nude_pumps": [2],
    "statement_heels": [6], "strappy_heeled_sandals": [11], "block_heel_sandals": [9],
    "mules": [9], "ballet_flats": [7], "loafers": [3], "flat_sandals": [3], "slides": [6],
    "espadrilles_wedges": [4], "ankle_booties": [1], "chelsea_boots": [6],
    "combat_boots": [5], "knee_high_boots": [1], "rain_boots": [5], "snow_boots": [2],
    # hats & hair (8)
    "baseball_cap": [8], "beanie": [9, 10], "bucket_hat": [1], "beret": [5],
    "straw_sun_hat": [1], "headband": [4], "hair_clips_scrunchies": [4, 6],
    # bags (14)
    "leather_tote": [2], "canvas_tote": [8], "crossbody_bag": [1, 6], "shoulder_bag": [4],
    "chain_strap_bag": [5], "mini_bag": [1], "evening_clutch": [3], "backpack": [1],
    "weekender_duffel": [5], "laptop_work_bag": [4], "straw_beach_bag": [5],
    "wallet": [6], "luggage_suitcase": [8],
    # accessories (25)
    "silk_scarf": [6], "wool_blanket_scarf": [6, 11], "gloves": [4, 12],
    "sunglasses": [7, 9], "eyeglasses": [2], "belt": [1, 5], "hoop_earrings": [6, 8],
    "stud_earrings": [4, 11], "pearl_jewelry": [2], "layering_necklace": [2, 9],
    "bracelets": [2, 6], "rings": [5, 9], "watch": [8], "umbrella": [2], "tights": [7, 9],
}

D = sys.argv[1]
POOL = os.path.join(D, "_unused_pool")
rows = list(csv.DictReader(open(os.path.join(D, "metadata.csv"))))
fields = list(rows[0].keys())
assert not os.path.exists(POOL), "already curated"

keep, pool = [], []
for r in rows:
    n = int(r["file"].rsplit("_", 1)[1][:-4])
    (keep if n in KEEP.get(r["item"], []) else pool).append(r)

missing = {(i, n) for i, ns in KEEP.items() for n in ns} - {(r["item"], int(r["file"].rsplit("_", 1)[1][:-4])) for r in keep}
assert not missing, missing

for r in pool:
    dst = os.path.join(POOL, r["file"]); os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(os.path.join(D, r["file"]), dst)

# renumber kept images 01..N per item
by = {}
for r in keep: by.setdefault(r["item"], []).append(r)
for item, lst in by.items():
    lst.sort(key=lambda r: r["file"])
    for i, r in enumerate(lst, 1):
        new = f"{os.path.dirname(r['file'])}/{item}_{i:02d}.jpg"
        if new != r["file"]:
            os.rename(os.path.join(D, r["file"]), os.path.join(D, new)); r["file"] = new

# remove now-empty item folders
for cat in os.listdir(D):
    p = os.path.join(D, cat)
    if cat[:2].isdigit() and os.path.isdir(p):
        for it in os.listdir(p):
            q = os.path.join(p, it)
            if os.path.isdir(q) and not os.listdir(q): os.rmdir(q)

# rebuild _by_occasion symlinks
occ_dir = os.path.join(D, "_by_occasion"); shutil.rmtree(occ_dir)
for r in keep:
    for o in r["occasions"].split(";"):
        od = os.path.join(occ_dir, o); os.makedirs(od, exist_ok=True)
        os.symlink(os.path.join("..", "..", r["file"]), os.path.join(od, os.path.basename(r["file"])))

for path, lst in ((os.path.join(D, "metadata.csv"), keep), (os.path.join(POOL, "metadata.csv"), pool)):
    lst.sort(key=lambda r: r["file"])
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(lst)
print(f"closet: {len(keep)} pieces in {len(by)} item types; moved {len(pool)} to _unused_pool/")
