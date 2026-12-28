"""Swap a closet piece for a candidate in _unused_pool/.

Each swap is (closet file, pool file). The closet piece goes back to the pool
under the name it had before curation; the pool piece takes over the closet
file name. Both metadata.csv files and the _by_occasion links are updated.

Usage: python3 _scripts/swap.py <dataset_dir>   (edit SWAPS first)
"""
import os, csv, sys, shutil

SWAPS = [  # (closet file, pool file, pre-curation number of the closet piece)
    ("06_coats_jackets/long_wool_coat/long_wool_coat_01.jpg", "06_coats_jackets/long_wool_coat/long_wool_coat_12.jpg", 5),  # watermark
    ("09_shoes/statement_heels/statement_heels_01.jpg", "09_shoes/statement_heels/statement_heels_02.jpg", 6),  # watermark
    ("04_dresses_jumpsuits/floral_sundress/floral_sundress_02.jpg", "04_dresses_jumpsuits/floral_sundress/floral_sundress_01.jpg", 12),  # on model
    ("12_accessories/stud_earrings/stud_earrings_01.jpg", "12_accessories/stud_earrings/stud_earrings_05.jpg", 4),  # text on image
    ("12_accessories/tights/tights_01.jpg", "12_accessories/tights/tights_05.jpg", 7),  # in packaging
]

D = sys.argv[1]; P = os.path.join(D, "_unused_pool")
def load(p): return list(csv.DictReader(open(p)))
def save(p, rows):
    rows.sort(key=lambda r: r["file"])
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

closet, pool = load(os.path.join(D, "metadata.csv")), load(os.path.join(P, "metadata.csv"))
for cfile, pfile, n in SWAPS:
    c = next(r for r in closet if r["file"] == cfile)
    p = next(r for r in pool if r["file"] == pfile)
    d, item = os.path.dirname(cfile), c["item"]
    back = f"{d}/{item}_{n:02d}.jpg"
    assert not os.path.exists(os.path.join(P, back)), back
    tmp = os.path.join(D, cfile + ".tmp")
    shutil.move(os.path.join(D, cfile), tmp)
    shutil.move(os.path.join(P, pfile), os.path.join(D, cfile))
    shutil.move(tmp, os.path.join(P, back))
    pool.remove(p); closet.remove(c)
    c["file"], p["file"] = back, cfile
    pool.append(c); closet.append(p)
    print(f"{cfile}: now pool {pfile}; old piece -> _unused_pool/{back}")

save(os.path.join(D, "metadata.csv"), closet); save(os.path.join(P, "metadata.csv"), pool)

# occasions are per item type, so links stay valid; rebuild anyway to be safe
occ = os.path.join(D, "_by_occasion"); shutil.rmtree(occ)
for r in closet:
    for o in r["occasions"].split(";"):
        os.makedirs(os.path.join(occ, o), exist_ok=True)
        os.symlink(os.path.join("..", "..", r["file"]), os.path.join(occ, o, os.path.basename(r["file"])))
