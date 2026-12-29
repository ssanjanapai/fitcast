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

200 product photos make up one person's wardrobe: a 26-year-old woman living in New York City, dressed for work, weekends, date nights, the gym and the occasional gala. What's in it, how it was built and where the images come from: [docs/demo-closet.md](docs/demo-closet.md).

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
