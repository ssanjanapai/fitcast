# The demo closet

[Back to the README](../README.md). Paths on this page start at the repo root.

A wardrobe for a 26-year-old woman living in New York City: work, weekends, date nights, the gym, rainy commutes, snow days, summer rooftops and the occasional black-tie gala.

**200 pieces · 132 item types · 12 categories · 30 occasion tags**

This is one person's closet, not a catalog: each image is one piece she owns. Like a real closet it is uneven. She has a lot of black tops (about 15), 11 pairs of jeans, 5 turtlenecks in different colours and a stack of silk work tops, but only one trench, one evening gown and one suitcase, and no culottes or rompers at all. The total is about what a style-conscious New Yorker in her twenties fits into a small apartment closet plus a dresser.

Every image is a clean product photo, mostly on a white background, about 400px on the long side, saved as JPG.

## Folder layout

```
fitcast/
├── stylist/                 the agent, the web server, weather and photo tagging
├── web/                     the front end (one HTML file)
├── evals/                   test cases for the agent, and the script that scores it
├── tests/                   free tests, no API calls
├── docs/                    screenshots and example looks for this README
├── my_closet/               your own uploaded clothes (not in git; created on first upload)
├── outfits/                 saved looks: a picture and a JSON record per run (not in git)
├── closet/                  everything she owns, one folder per category
│   ├── 01_tops/             white_tee/, turtleneck/, silk_satin_blouse/, …
│   ├── 02_pants/            straight_leg_jeans/, wide_leg_trousers/, leather_pants/, …
│   ├── 03_skirts/
│   ├── 04_dresses_jumpsuits/
│   ├── 05_shorts/
│   ├── 06_coats_jackets/    trench_coat/, puffer_jacket/, raincoat/, blazer/, …
│   ├── 07_activewear/       leggings/, sports_bra/, workout_tank/, swimwear
│   ├── 08_loungewear/
│   ├── 09_shoes/            ballet_flats/, black_pumps/, rain_boots/, snow_boots/, …
│   ├── 10_hats/             baseball_cap/, beanie/, beret/, straw_sun_hat/, hair accessories
│   ├── 11_bags/             leather_tote/, crossbody_bag/, evening_clutch/, backpack/, …
│   └── 12_accessories/      scarves, gloves, sunglasses, jewelry, watch, umbrella, tights
├── _by_occasion/            the same images grouped by occasion (symlinks, no extra disk use)
├── _previews/               one contact sheet per category showing every piece
├── _unused_pool/            the 1,690 candidate images that were not chosen (safe to delete)
├── _scripts/                code that built the dataset
└── metadata.csv             one row per image
```

Files are named `<item>_<NN>.jpg`, for example `closet/01_tops/white_tee/white_tee_03.jpg`. The number counts how many of that item she owns.

## What's in the closet

| Category | Pieces |
|---|---|
| **Tops** (59) | white tee ×4, black tee ×4, ribbed tank ×4, silk shells & blouses ×6, turtleneck ×5 (cream, black, camel, grey, light blue), cashmere sweater ×4 (two black), crop top ×2, wrap blouse ×2, bow blouse ×2, white button-down ×2, blue striped shirt ×2, Breton ×2, graphic tee ×2, silk cami ×2, bodysuit ×2, cardigan ×2, hoodie ×2, linen shirt/boxy tee ×2, plus a lace cami, corset, sequin top, chambray, flannel, cable knit, chunky sweater, sweatshirt |
| **Pants** (20) | jeans ×11: straight-leg ×4 (light, mid, dark, black), black skinny ×2, blue skinny ×2, mom ×2, flared · tailored trousers ×2, wide-leg ×2, white jeans, leather, cargo, joggers ×2 |
| **Skirts** (6) | pleated midi, pencil, slip, denim mini, leather mini, maxi |
| **Dresses & jumpsuits** (16) | LBD ×2, sundress ×2, slip, wrap, sheath, bodycon, maxi, sweater, shirt, T-shirt, cocktail, sequin, evening gown, jumpsuit |
| **Shorts** (6) | denim cutoffs ×2, tailored, linen, running ×2 |
| **Coats & jackets** (11) | trench, camel coat, grey tweed coat, puffer, moto, denim jacket, blazer ×2, rain jacket, faux fur, utility jacket |
| **Activewear & swim** (12) | leggings ×3, sports bra ×3, workout tank ×2, one-piece, bikini ×2, cover-up |
| **Loungewear** (6) | pajamas ×2, robe, slippers, socks ×2 |
| **Shoes** (18 pairs) | white sneakers, running shoes, black pumps, nude pumps, gold statement sandals, strappy sandals, block-heel sandals, mules, ballet flats, loafers, flat sandals, slides, ankle booties, Chelsea boots, combat boots, knee-high boots, rain boots, snow boots |
| **Hats & hair** (7) | baseball cap, beanie ×2, beret, straw hat, clips & scrunchies ×2 |
| **Bags** (14) | leather tote, canvas tote, crossbody ×2, shoulder bag, chain bag, mini bag, clutch, backpack, work bag, weekender, beach bag, wallet, suitcase |
| **Accessories** (25) | silk scarf, wool scarf ×2, gloves ×2, sunglasses ×2, glasses, belt ×2, hoops ×2, studs ×2, pearls, necklace ×2, bracelets ×2, rings ×2, watch, umbrella, tights ×2 |

## Occasions

Each item has one or more occasion tags. `_by_occasion/` has a folder for each:

`work` · `casual` · `date_night` · `going_out` · `brunch` · `essentials` · `everyday` · `weekend` · `lounge` · `sleep` · `gym` · `running` · `yoga` · `rain` · `snow` · `winter` · `fall` · `spring` · `summer` · `beach` · `vacation` · `travel` · `commute` · `wedding_guest` · `gala` · `black_tie` · `new_years` · `streetwear` · `layering` · `groceries`

## metadata.csv

| column | meaning |
|---|---|
| `file` | path relative to this folder |
| `category` | top-level category, such as `shoes` |
| `item` | wardrobe item, such as `ankle_booties` |
| `occasions` | `;`-separated occasion tags |
| `description` | the retailer's product title, which often includes the brand |
| `polyvore_category` | category in the source dataset |
| `polyvore_item_id` | ID in the source dataset |
| `width`, `height` | image size in pixels |

## Source & license

The images come from the **Polyvore Outfits** dataset, as redistributed on Hugging Face at [`Marqo/polyvore`](https://huggingface.co/datasets/Marqo/polyvore), which is tagged Apache-2.0. Polyvore was a women's fashion styling site, and its images are retailer product photos from around 2014–2017. The brands and products still belong to their owners. This makes the dataset fine for personal projects, research and machine learning experiments. Check the licensing yourself before any commercial use.

## How it was built

1. Each wardrobe item is defined in `_scripts/closet.py` by source categories, keywords that must appear, and keywords that rule an image out.
2. `_scripts/build.py` keeps matching items, removes menswear, kidswear, profanity and non-clothing products, drops duplicate titles, and picks up to 12 per item with a fixed random seed.
3. Every row was reviewed visually on contact sheets. Wrong matches were blocklisted (`block.txt`) or removed by `prune.py`.
4. `_scripts/curate.py` cut the catalog down to one closet: it lists which pieces she owns and moves the rest to `_unused_pool/`. Edit its `KEEP` list to swap pieces in or out.
5. `_scripts/swap.py` replaced five pieces whose photos had a watermark, a model, printed text or packaging.
6. `_scripts/rebalance.py` made the counts uneven: more black tops, jeans and work tops, the same turtleneck in several colours, and ten one-off item types removed.
7. The category folders were then moved into `closet/`. `curate.py`, `swap.py` and `rebalance.py` expect the older layout with categories at the top level, so they are kept as a record. `_scripts/previews.py` works with the current layout and redraws the contact sheets.

## Known quirks

- The styles reflect the mid-2010s.
