# Fitcast

[![tests](https://github.com/ssanjanapai/fitcast/actions/workflows/tests.yml/badge.svg)](https://github.com/ssanjanapai/fitcast/actions/workflows/tests.yml)

**Your closet × the forecast.** Tell Fitcast what you're doing, where and when, and it dresses you from clothes you already own, for the real weather, in any city on earth.

![Demo: a gallery opening in Paris, two looks, then swapping the bag in look 1](docs/demo.gif)

<sub>A real run with the demo closet; the waiting parts are sped up. [Sharper video](docs/demo.mp4)</sub>

- **Weather-aware.** It checks the hourly forecast for the place and time (or guesses the hours from the occasion) and dresses for it: layers for a cold evening, no suede in the rain.
- **Reads the vibe.** "Bottomless brunch" means lowkey but put-together; a temple visit in Bangkok means covered shoulders. Local dress norms and °C or °F to match.
- **Your clothes, not a store.** Photograph your pieces and drop them in. Fitcast cuts out the background and tags each one. Until you do, it styles from a 200-piece demo closet.
- **Full looks.** Each outfit comes back as a moodboard: every piece from shoes to jewelry, why it works, a styling tip, and a picture you can save.
- **Follow-ups.** Say "swap the shoes in look 1" and only that changes.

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

## How it works

```mermaid
flowchart LR
    You([Occasion, city, time, notes]) --> Agent[Claude Opus 5.6<br/>with your closet in the prompt]
    Agent -->|get_weather| Weather[Open-Meteo forecast]
    Weather --> Agent
    Agent -->|view_items| Photos[Closet photos]
    Photos --> Agent
    Agent -->|present_outfits| Checks{Outfit rules<br/>in code}
    Checks -->|problems to fix| Agent
    Checks -->|passes| Looks([Looks and pictures])
```

- **Claude decides what to do.** It chooses when to check the weather, which photos to look at, and what to wear.
- **Code checks the result.** Broken rules, like no shoes or suede in the rain, go back to Claude to fix. [How that works](#self-correction).
- **Built to run cheaply.** The closet list is cached between calls. In the evals, 93% of input tokens came from the cache and a request cost about $0.07, with a median time of 13 seconds. "Behind the scenes" under your looks shows the steps, tokens and cost of each run.

## Eval results

I run the real agent on 31 fixed situations and score it: code checks the facts, and a second Claude model judges style from the photos. In the latest full run, on December 29, 2026, **25 of 31 cases passed every check** (81%, 95% interval 64-91%).

| Check | Scored by | Passed |
|---|---|---|
| Outfit rules, on the first try | code | 31/31 |
| No ruled-out pieces, required pieces present | code | 31/31 |
| Right city and date looked up | code | 31/31 |
| Right temperature units | code | 30/30 |
| Suits the occasion | judge | 30/31 |
| Practical for the weather | judge | 29/30 |
| Respects the notes, like "no heels" | judge | 5/5 |
| Colours work together | judge | 31/31 |
| Looks are different from each other | judge | 20/22 |
| Text is truthful | judge | 29/31 |
| Follow-up done, and nothing else changed | judge | 3/3 |
| Case-specific needs, like covered shoulders at temples | judge | 10/11 |

### What the evals taught me

**Snow day in Boston: the first fix didn't work.**

1. The first run put leather combat boots in heavy snow, with better boots in the closet.
2. I added a rule for snow shoes. In three repeat runs the agent broke it, got the problem back and corrected itself every time, but it switched to *suede* snow boots, and the judge still failed all three.
3. Now suede only counts if there is nothing better, and the prompt says that staying warm and dry beats variety. The next run passed on weather. It then failed for two looks that were too alike, which is the price of wearing the same coat and boots in both.

**Five-piece closet: a repeat sold as a second look.** The agent offered the same outfit without the cardigan. The rules now treat that as one look. Replayed over all 122 saved looks, the new rule flags only that pair, and two live reruns each gave one good look instead.

**Still open:** claims about a coat collar that the photo doesn't support (2 cases), rain boots at a gallery opening when the notes rule out leather, and a floral dress with an ivory base for a wedding guest.

**Limits:** each case ran once in the full run, so a few points either way is noise. An earlier version scored 25/28 on the first 28 cases. The judge caught 5 of 5 planted mistakes, but it hasn't been compared with human labels yet. The five-piece closet fix came after the full run, so it isn't in the table. [Full report](evals/RESULTS.md) · [How the evals work](#evals)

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
- `stylist/stylist.py`: the agent (`recommend()`, shared by the CLI and the server). Claude has three tools: `get_weather`, `view_items` (looks at up to 6 photos) and `present_outfits` (returns the outfits, or sends back problems to fix).
- `stylist/checks.py`: the rules `present_outfits` applies (see [Self-correction](#self-correction)).
- `stylist/weather.py`: the Open-Meteo lookup. It also runs on its own: `python stylist/weather.py "New York, NY" 2026-12-27 18 23`.
- `stylist/tag_closet.py`: the one-time photo tagger.
- `stylist/my_closet.py`: your own closet: upload, background removal, tagging, edits, and the fallback to the demo closet.

### Follow-ups

Under the finished looks you can ask for a change. The server loads the saved run and sends Claude the earlier outfits, the forecast it already has, any earlier changes and the new request, with the instruction to leave everything else alone. Because the closet comes first in the prompt, it is read from the cache. In the demo above, the bag swap took 6 seconds and $0.04.

### Self-correction

The prompt tells Claude what a finished outfit looks like, and `stylist/checks.py` makes sure of it. When Claude calls `present_outfits`, code checks that:

- every piece is really in the closet, and Claude looked up the weather;
- each look is complete, with one pair of shoes, one day bag and one coat;
- you got as many looks as you asked for, and no two share the same main clothes, even with a layer added;
- the look suits the forecast: a warm coat in the cold, rain gear and no suede shoes in the rain, boots that can handle deep snow, no heavy knits in the heat.

Anything wrong goes back to Claude as the tool result, so it can fix it and try again. Rules give way when the closet can't meet them, so a closet with no shoes still gets outfits. If Claude leaves the same problem in twice, or runs out of tries (two rounds of fixes), the outfits are shown anyway and the problem is saved in the run's JSON record. Pieces that aren't in the closet are never accepted.

## Evals

`evals/cases.json` has 31 situations: rain, snow, a heatwave, temples, a funeral, a black-tie gala, "no heels", a closet without shoes, a weather service that's down, and follow-ups like "swap the shoes". Each one runs the real agent with a fixed closet, date and forecast, so runs can be compared.

- **Code checks the facts:** the outfit rules on the first try and after self-correction, ruled-out pieces, the right city and date, the right temperature units.
- **A second model judges taste:** Claude Sonnet 5.6 looks at the photos and gives a pass or fail, with a reason, for the occasion, weather, notes, colours, variety and whether the text is truthful. It is a different model from the stylist, but still a Claude model, so check it against your own labels before trusting it.

```bash
.venv/bin/python -m unittest discover tests      # free
.venv/bin/python evals/run.py validate           # free: are the cases sound and solvable?
.venv/bin/python evals/run.py judge-check --yes  # paid: does the judge catch planted mistakes?
.venv/bin/python evals/run.py run --yes          # paid: all cases; stops starting new runs at $5 (--max-cost)
.venv/bin/python evals/run.py run --resume --yes # paid: finish a run that hit technical errors
.venv/bin/python evals/run.py agree              # free: the judge against your own labels
```

Each run saves a report, a picture of every look and a full trace per case in `evals/results/`. The published copy is [evals/RESULTS.md](evals/RESULTS.md). To check the judge, open `labels.csv` there, look at the pictures, fill in y or n, then run `agree`.
