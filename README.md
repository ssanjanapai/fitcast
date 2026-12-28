# Fitcast

**Your closet × the forecast.** Tell Fitcast what you're doing, where and when, and it dresses you from clothes you already own, for the real weather, in any city on earth.

![Fitcast: the brief, with occasion, city and time chips](docs/hero.jpg)

- **Weather-aware.** It checks the hourly forecast for the place and time (or guesses the hours from the occasion) and dresses for it: layers for a cold evening, no suede in the rain.
- **Reads the vibe.** "Bottomless brunch" means lowkey but put-together; a temple visit in Bangkok means covered shoulders. Local dress norms and °C or °F to match.
- **Your clothes, not a store.** Photograph your pieces and drop them in. Fitcast cuts out the background and tags each one. Until you do, it styles from a 200-piece demo closet.
- **Full looks.** Each outfit comes back as a moodboard: every piece from shoes to jewelry, why it works, a styling tip, and a picture you can save.

Built on Claude Opus 5.6 (styling and photo tagging) and [Open-Meteo](https://open-meteo.com/) (weather).

## See it in action

**The results.** Visiting temples, then lunch, in Bangkok. Fitcast reads the vibe ("respectful and breezy, polished enough for lunch"), checks the forecast (29 °C, strong sun) and covers shoulders and knees for the temples:

![Two looks for a Bangkok temple visit, with the weather card](docs/results.jpg)

**Every look is saved as a picture** you can keep or share:

| First date at a wine bar, NYC, 7 pm | Temples then lunch, Bangkok | Office, Miami |
|---|---|---|
| ![Candlelight pleats](docs/look-wine-bar-date.jpg) | ![Crisp linen, easy trousers](docs/look-bangkok-temples.jpg) | ![Red silk, ivory trousers](docs/look-miami-office.jpg) |

**Your own closet.** Drop in photos of your clothes; Fitcast cuts out the background, names and tags each piece, and shows what your closet still lacks. Tap a piece to edit it, or ✕ to delete it.

![The my-closet tab: upload area, photo tips, category filters and tagged pieces](docs/closet.jpg)

<sub>Screenshots use the demo closet's product photos.</sub>

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r stylist/requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
.venv/bin/python stylist/server.py   # then open http://localhost:8000
```

The demo closet is already tagged (`closet/catalog.json`), so that's all you need. Details are in [Stylist agent](#stylist-agent) below.

## The demo closet

A wardrobe for a 26-year-old woman living in New York City: work, weekends, date nights, the gym, rainy commutes, snow days, summer rooftops and the occasional black-tie gala.

**200 pieces · 132 item types · 12 categories · 30 occasion tags**

This is one person's closet, not a catalog: each image is one piece she owns. Like a real closet it is uneven. She has a lot of black tops (about 15), 11 pairs of jeans, 5 turtlenecks in different colours and a stack of silk work tops, but only one trench, one evening gown and one suitcase, and no culottes or rompers at all. The total is about what a style-conscious New Yorker in her twenties fits into a small apartment closet plus a dresser.

Every image is a clean product photo, mostly on a white background, about 400px on the long side, saved as JPG.

### Folder layout

```
fitcast/
├── stylist/                 the agent, the web server, weather and photo tagging
├── web/                     the front end (one HTML file)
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

### What's in the closet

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

### Occasions

Each item has one or more occasion tags. `_by_occasion/` has a folder for each:

`work` · `casual` · `date_night` · `going_out` · `brunch` · `essentials` · `everyday` · `weekend` · `lounge` · `sleep` · `gym` · `running` · `yoga` · `rain` · `snow` · `winter` · `fall` · `spring` · `summer` · `beach` · `vacation` · `travel` · `commute` · `wedding_guest` · `gala` · `black_tie` · `new_years` · `streetwear` · `layering` · `groceries`

### metadata.csv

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

### Source & license

The images come from the **Polyvore Outfits** dataset, as redistributed on Hugging Face at [`Marqo/polyvore`](https://huggingface.co/datasets/Marqo/polyvore), which is tagged Apache-2.0. Polyvore was a women's fashion styling site, and its images are retailer product photos from around 2014–2017. The brands and products still belong to their owners. This makes the dataset fine for personal projects, research and machine learning experiments. Check the licensing yourself before any commercial use.

### How it was built

1. Each wardrobe item is defined in `_scripts/closet.py` by source categories, keywords that must appear, and keywords that rule an image out.
2. `_scripts/build.py` keeps matching items, removes menswear, kidswear, profanity and non-clothing products, drops duplicate titles, and picks up to 12 per item with a fixed random seed.
3. Every row was reviewed visually on contact sheets. Wrong matches were blocklisted (`block.txt`) or removed by `prune.py`.
4. `_scripts/curate.py` cut the catalog down to one closet: it lists which pieces she owns and moves the rest to `_unused_pool/`. Edit its `KEEP` list to swap pieces in or out.
5. `_scripts/swap.py` replaced five pieces whose photos had a watermark, a model, printed text or packaging.
6. `_scripts/rebalance.py` made the counts uneven: more black tops, jeans and work tops, the same turtleneck in several colours, and ten one-off item types removed.
7. The category folders were then moved into `closet/`. `curate.py`, `swap.py` and `rebalance.py` expect the older layout with categories at the top level, so they are kept as a record. `_scripts/previews.py` works with the current layout and redraws the contact sheets.

### Known quirks

- The styles reflect the mid-2010s.

## Stylist agent

`stylist/` is a small agent that dresses you from this closet (or from photos of your own clothes), in any city in the world. You give it the occasion, place and time. It checks the forecast, picks pieces, can look at the photos to check that colours work together, and saves a picture of each outfit.

It uses Claude Opus 5.6 through the Anthropic API, and weather from [Open-Meteo](https://open-meteo.com/) (free, no key).

**Setup (once)**

```bash
python3 -m venv .venv && .venv/bin/pip install -r stylist/requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
.venv/bin/python stylist/tag_closet.py   # Claude tags every photo -> closet/catalog.json
```

`tag_closet.py` looks at each photo and records its colours, pattern, fabric, formality (1–5), warmth (1–5), seasons and style. Product titles often leave these out. Run it again after you add pieces to the closet; it only tags new ones.

**Web app**

```bash
.venv/bin/python stylist/server.py          # then open http://localhost:8000
```

`web/index.html` is the front end. You fill in a five-step brief: occasion, city, day and time, anything else (like "no heels"), and how many looks. Only the occasion is required. The city can be anywhere: the stylist dresses for local norms (covered shoulders for temples, a more polished brunch in Paris) and shows °C or °F to match the place, with a toggle. It reads the vibe from the occasion (brunch → "lowkey but put-together") and, if you skip the time, uses the usual hours for it. Each step has presets; tap a chip again to unselect it. While it works, a "fitting room" shows each step and the pieces Claude is looking at. Each look comes back as a moodboard with a weather card, why it works, a styling tip, a downloadable picture and a copy-the-list button.

The server (`stylist/server.py`) uses only Python's standard library and listens on localhost only, so your API sign-in never reaches the browser. It serves the page and the closet photos, and runs the agent on `POST /api/style`, streaming progress as server-sent events.

**Your own closet**

The **my closet** tab lets you photograph your own clothes. Drop in any number of photos at once (JPG, PNG, WEBP or iPhone HEIC); they upload three at a time. For each photo the server:

1. turns it upright, shrinks it and cuts out the background (rembg, `u2net`, on your machine);
2. asks Claude what it is (category, name, colours, fabric, formality, warmth, seasons, style), and rejects photos that aren't clothing;
3. saves it to `my_closet/images/my_<id>.jpg` and `my_closet/catalog.json`.

It takes about 4 seconds a photo. If Claude thinks a photo shows more than one piece, the card is flagged so you can retake it. Tap any card to fix its name, category, colours, dressiness or warmth. To delete a piece, use the ✕ on its card (or "delete piece" in the editor); you get 6 seconds to undo before the photo is removed for good. A checklist shows whether you have tops, bottoms, shoes, outerwear and bags yet.

Tips for photos: one piece per photo, laid flat or on a hanger, in daylight. Start with the 30–40 pieces you wear most.

**The demo closet is the fallback.** While `my_closet/` is empty, the stylist dresses you from the 200 demo pieces in `closet/`. Once you add a piece, it uses yours by default, and the brief has a switch to go back to the demo closet. With yours it speaks to you as yourself (no age or gender assumed) and, if a slot like shoes is missing, leaves it out and says so instead of making something up. From the terminal: `--closet auto|mine|demo` (default `auto`). To start over, delete the `my_closet/` folder.

Your photos stay on your machine except for the copy sent to Claude for tagging and styling.

**Get dressed from the terminal**

```bash
.venv/bin/python stylist/stylist.py --occasion "first date at a wine bar" --time 7pm
.venv/bin/python stylist/stylist.py --location "Brooklyn, NY" --date tomorrow --time "8am-6pm" \
    --occasion "client presentation" --notes "lots of walking"
```

| option | meaning | default |
|---|---|---|
| `--occasion` | what it's for (required) | |
| `--location` | any city, e.g. `Paris, France`, `Tokyo`, `London, UK`, `Brooklyn, NY` | `New York, NY` |
| `--date` | `today`, `tomorrow`, a weekday, or `YYYY-MM-DD` (forecasts reach 16 days ahead) | `today` |
| `--time` | `7pm`, `8am-6pm`, `morning`, … | the usual time for the occasion |
| `--notes` | anything else, e.g. `no heels` (the vibe is read from the occasion) | |
| `--outfits` | how many options | 3 |
| `--closet` | `mine`, `demo`, or `auto` (yours if it has pieces, else the demo) | `auto` |

Each run prints the outfits and saves a picture per outfit, plus a JSON record, in `outfits/`.

**Files**

- `stylist/server.py` and `web/index.html`: the web app.
- `stylist/stylist.py`: the agent (`recommend()`, shared by the CLI and the server). Claude has three tools: `get_weather`, `view_items` (looks at up to 6 photos) and `present_outfits` (returns the outfits; ids that aren't in the closet are sent back to be fixed).
- `stylist/weather.py`: the Open-Meteo lookup. It also runs on its own: `python stylist/weather.py "New York, NY" 2026-12-27 18 23`.
- `stylist/tag_closet.py`: the one-time photo tagger.
- `stylist/my_closet.py`: your own closet: upload, background removal, tagging, edits, and the fallback to the demo closet.
