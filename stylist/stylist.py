"""Closet stylist: tell it where you'll be, when, and what for; it checks the
weather, mixes pieces from closet/ and saves a picture of each outfit.

Examples:
  python stylist/stylist.py --occasion "first date at a wine bar" --time "7pm"
  python stylist/stylist.py --location "Brooklyn, NY" --occasion "work, client presentation" \\
      --date tomorrow --time "8am-6pm" --notes "lots of walking"

Needs closet/catalog.json (run stylist/tag_closet.py once first).
"""
import argparse
import base64
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from time import monotonic as clock
from typing import List

import anthropic
from anthropic import beta_tool
from PIL import Image, ImageDraw, ImageFont
from typing_extensions import TypedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checks  # noqa: E402
import weather  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(ROOT, "closet", "catalog.json")
OUT_DIR = os.path.join(ROOT, "outfits")
MODEL = "claude-opus-5-6"
MAX_FIXES = 2  # how many times present_outfits sends outfits back before accepting them as they are

# $ per million tokens for MODEL: input, output, cache write, cache read
PRICE = (4, 20, 5, 0.20)

PERSONA = {
    "demo": "a 26-year-old woman whose home base is New York City. She travels, so the place in the message can be any city in the world. You dress her only from her own closet, listed below. In your writing, speak to her directly as \"you\".",
    "mine": "the person who owns the closet listed below. You don't know their age or gender, so go by the clothes they own and what they ask for. They may be getting dressed in any city in the world. You dress them only from their own closet. In your writing, speak to them directly as \"you\".",
}

SYSTEM = """You are a personal stylist for {persona}

How to work:
1. Read the vibe from the occasion and the place before anything else. It will usually not be spelled out. Work out the unwritten dress code a stylish local would assume there: how dressed-up (formality 1-5 on the closet scale), the energy, and what would look off. For example, brunch is lowkey but put-together (formality 2-3), a gallery opening is arty and a little elevated (3-4), a first date at a wine bar is effortless with one sexy detail (3), a black-tie wedding is formal (5). The same occasion can read differently by city: brunch in Paris is a little more polished than brunch in Brooklyn; a night out in Seoul or Milan runs dressier than one in Berlin. If the notes ask for something different, the notes win.
2. Call get_weather for the place, date and hours. Convert times like "7pm" or "morning" to 24-hour hours yourself. If no time is given, use the hours this occasion usually happens (brunch about 11-15, dinner about 19-23, office about 8-18). Today's date is in the message.
3. Pick from the closet. Think about the vibe, the weather over the whole time they are out (getting there and back included), the time of day, and anything in the notes.
4. If colour or texture matters for a combination and the catalog text is not enough, call view_items to look at the photos before you commit. Look at no more than a handful of pieces per call.
5. Finish by calling present_outfits once with your outfits. Every outfit is complete: top and bottom or a dress or jumpsuit, shoes, and a bag. Add outerwear, accessories, tights, umbrella, hat or gloves when the weather or occasion calls for them. Outfits should differ from one another in a meaningful way.

Rules:
- Use only item ids from the closet list, exactly as written. Never invent pieces.
- If the closet has nothing for a slot (no shoes, no bag, no coat warm enough), leave that slot out and say in "why" what is missing. Give fewer outfits rather than repeat one, if the closet is too small for meaningfully different looks.
- One piece per slot (one pair of shoes, one bag, one coat) unless layering is the point, like a camisole under a blazer.
- In heavy rain or snow, staying warm and dry beats variety. Put the closet's most weatherproof coat and shoes in every outfit, even if that repeats them, and vary what is underneath.
- Dress for the place, not just the weather: how people there actually dress for this, any local norms (for example covered shoulders and knees for temples, churches and mosques, or more modest dress in conservative places), and how they will get around (metro stairs, cobblestones, hills, long walks, cars).
- Use the temperature units the place uses: °F in the United States, °C almost everywhere else.
- Write like a stylist friend: warm, specific, short.

THE CLOSET (id | name | slot | colours | pattern | material | formality 1-5 | warmth 1-5 | seasons | style | pairs with)
"""


def load_catalog(source: str = "auto") -> tuple:
    """Return (source, catalog): your uploaded closet if it has pieces, else the demo closet."""
    import my_closet
    if source == "demo" and not os.path.exists(CATALOG_PATH):
        raise StylistError("closet/catalog.json is missing. Run: .venv/bin/python stylist/tag_closet.py")
    try:
        src, catalog = my_closet.choose(source)
    except FileNotFoundError:
        raise StylistError("closet/catalog.json is missing. Run: .venv/bin/python stylist/tag_closet.py")
    if not catalog:
        if src == "mine":
            raise StylistError("Your closet is empty. Add some photos in “my closet”, or switch to the demo closet.")
        raise StylistError("closet/catalog.json is empty, so tagging didn't finish. Run: .venv/bin/python stylist/tag_closet.py")
    return src, catalog


def catalog_text(catalog: dict) -> str:
    lines = []
    for pid, c in sorted(catalog.items()):
        lines.append(" | ".join([pid, c["name"], f"{c['category']}/{c['item']}", ", ".join(c["colors"]),
                                 c["pattern"], c["material"], str(c["formality"]), str(c["warmth"]),
                                 ",".join(c["seasons"]), ", ".join(c["style"]), c["pairs_well_with"]]))
    return "\n".join(lines)


class Outfit(TypedDict):
    title: str
    item_ids: List[str]
    why: str
    styling_tip: str


def make_tools(catalog: dict, result: dict, n_wanted: int = None, forecast=None):
    """The agent's three tools. They write what happened into `result`:
    weather, weather_calls, attempts (every set of outfits offered, with its problems) and the final outfits."""
    forecast = forecast or weather.forecast_data
    result.update(weather_calls=[], attempts=[], photos_viewed=0)

    @beta_tool
    def get_weather(location: str, date: str, start_hour: int, end_hour: int) -> str:
        """Hourly forecast summary for a place and time window (up to 16 days ahead).

        Args:
            location: City, optionally with region or country, e.g. "Paris, France", "Tokyo", "Brooklyn, NY".
            date: Date as YYYY-MM-DD.
            start_hour: First hour she is out, 0-23 local time.
            end_hour: Last hour she is out, 0-23 local time.
        """
        result["weather_calls"].append({"location": location, "date": date, "start_hour": start_hour, "end_hour": end_hour})
        try:
            data = forecast(location, date, start_hour, end_hour)
            result["weather"] = data
            return weather.describe(data)
        except Exception as e:
            return f"Weather unavailable ({e}). Ask yourself what is typical for that place and season, and say you are assuming it."

    @beta_tool
    def view_items(item_ids: List[str]):
        """Look at the photos of up to 6 closet pieces.

        Args:
            item_ids: Closet ids to look at, e.g. ["black_tee_02", "camel_wool_coat_01"].
        """
        blocks = []
        for pid in item_ids[:6]:
            if pid not in catalog:
                blocks.append({"type": "text", "text": f"{pid}: not in the closet"})
                continue
            with open(os.path.join(ROOT, catalog[pid]["file"]), "rb") as f:
                data = base64.standard_b64encode(f.read()).decode()
            result["photos_viewed"] += 1
            blocks.append({"type": "text", "text": pid})
            blocks.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}})
        return blocks

    @beta_tool
    def present_outfits(vibe: str, weather_summary: str, outfits: List[Outfit]) -> str:
        """Give her the final outfits. Call this once, at the end.

        Args:
            vibe: The vibe you read from the occasion, as a short lowercase phrase, e.g. "lowkey but put-together" or "arty, a little elevated".
            weather_summary: One or two sentences on the weather and what it means for getting dressed.
            outfits: The outfits, best first. Each has a short title, the closet item_ids, why it works for this occasion and weather, and one styling tip.
        """
        bad = checks.unknown_ids(outfits, catalog)
        if bad:
            problems = [f"These ids are not in the closet: {', '.join(bad)}. Use exact ids from the list."]
        elif not outfits:
            problems = ["No outfits given. Give at least one."]
        else:
            problems = checks.check_outfits(outfits, catalog, result.get("weather"), n_wanted)
            if not result["weather_calls"]:
                problems.insert(0, "You haven't checked the weather. Call get_weather first.")
        # the same problems twice in a row means Claude is leaving them on purpose, say no shoes because the notes rule out every pair
        plain = lambda ps: [re.sub(r'\(".*"\)', "", p) for p in ps]
        on_purpose = bool(result["attempts"]) and plain(result["attempts"][-1]["problems"]) == plain(problems)
        result["attempts"].append({"outfits": outfits, "problems": problems})
        usable = bool(outfits) and not bad
        if usable:  # the latest set we could show, even if it still has problems
            result["best"] = {"vibe": vibe, "weather_summary": weather_summary, "outfits": outfits, "problems": problems}
        if problems and not (usable and (on_purpose or len(result["attempts"]) > MAX_FIXES)):
            return "Not saved yet. Fix these and call present_outfits again with all the outfits:\n- " + "\n- ".join(problems) \
                + "\nIf nothing in the closet can fix one of these without going against the notes, leave it and say why in \"why\"."
        return "Saved. Reply with one short closing line."

    return [get_weather, view_items, present_outfits]


def resolve_date(s: str, today: date = None) -> date:
    s = s.strip().lower()
    today = today or date.today()
    if s in ("today", ""):
        return today
    if s == "tomorrow":
        return today + timedelta(days=1)
    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    if s in days:
        return today + timedelta(days=(days.index(s) - today.weekday()) % 7 or 7)
    return date.fromisoformat(s)


def collage(catalog: dict, outfit: Outfit, path: str, header: str):
    T, PAD, LBL = 260, 16, 22
    ids = outfit["item_ids"]
    cols = min(4, len(ids))
    rows = -(-len(ids) // cols)
    W = cols * T + PAD * 2
    H = 70 + rows * (T + LBL) + PAD
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    try:
        font_big = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
    except OSError:
        font_big = font = ImageFont.load_default()
    d.text((PAD, 14), outfit["title"], fill="black", font=font_big)
    d.text((PAD, 44), header, fill="#777", font=font)
    for k, pid in enumerate(ids):
        x, y = PAD + (k % cols) * T, 70 + (k // cols) * (T + LBL)
        piece = Image.open(os.path.join(ROOT, catalog[pid]["file"]))
        piece.thumbnail((T - 16, T - 16))
        img.paste(piece, (x + (T - piece.width) // 2, y + (T - piece.height) // 2))
        d.text((x + 6, y + T), catalog[pid]["name"][:34], fill="#444", font=font)
    img.save(path, quality=90)


class StylistError(Exception):
    """A problem worth showing to the person, with a plain-language message."""


RECORD_ID = re.compile(r"\d{8}_\d{6}_[a-z0-9_]{1,40}")


def load_record(record_id: str) -> dict:
    """A saved run, by the "id" recommend() gave it."""
    path = os.path.join(OUT_DIR, f"{record_id}.json")
    if not RECORD_ID.fullmatch(record_id) or not os.path.exists(path):
        raise StylistError("Those looks aren't saved here any more. Style them again first.")
    with open(path) as f:
        return json.load(f)


def follow_up_text(previous: dict, change: str) -> str:
    """Tell Claude what it suggested before and what should change now."""
    looks = "\n".join(f"{n}. {o['title']}: {', '.join(o['item_ids'])}\n   why: {o['why']}\n   tip: {o['styling_tip']}"
                      for n, o in enumerate(previous["outfits"], 1))
    earlier = "".join(f"\nThey already asked for this change, and it still counts: {c}" for c in previous.get("changes", []))
    sky = (f"\nThe forecast you looked up:\n{weather.describe(previous['weather'])}\n"
           "It still holds, so call get_weather again only if the place, day or hours change." if previous.get("weather") else "")
    return (f"\n\nYou already suggested these outfits:\n{looks}\n{earlier}{sky}\n\nNow they ask: {change}\n"
            "Change what that needs and leave every other piece and outfit as it was, in the same order. "
            "Then call present_outfits with the full set, including the outfits you didn't touch. "
            "Update the text of an outfit only where its pieces changed.")


def run_stats(messages: list, seconds: float) -> dict:
    """What one run took, for the "behind the scenes" panel."""
    total = lambda k: sum(getattr(m.usage, k) or 0 for m in messages)
    fresh, out, write, read = map(total, ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    dollars = sum(n * p for n, p in zip((fresh, out, write, read), PRICE)) / 1e6
    return {"seconds": round(seconds, 1), "model_calls": len(messages), "input_tokens": fresh + write + read,
            "cached_tokens": read, "output_tokens": out, "cost": round(dollars, 4)}


def recommend(occasion: str, location: str = "New York, NY", when: str = "today", time: str = "",
              notes: str = "", n_outfits: int = 3, on_step=None, closet: str = "auto", *,
              previous: dict = None, change: str = "",
              catalog: dict = None, today: date = None, forecast=None, on_message=None, save: bool = True) -> dict:
    """Run the stylist agent and return the outfits.

    on_step(name, input) is called for each tool Claude uses, for progress display.
    Returns {"request", "date", "weather", "weather_summary", "outfits": [...]};
    each outfit has title, why, styling_tip, item_ids, items (id, name, image path) and picture.
    "checks" says how many tries present_outfits took and which problems, if any, were left.

    To follow up on earlier looks, pass that run's record as `previous` and the request as `change`.

    The other keyword-only arguments are for the evals: a fixed closet, date and forecast, a callback for
    every raw API message, and save=False to skip the pictures and the JSON record.
    """
    if catalog is None:
        source, catalog = load_catalog(closet)
    else:
        source = "mine" if closet == "mine" else "demo"
    today = today or date.today()
    try:
        day = resolve_date(when, today)
    except ValueError:
        raise StylistError(f"Couldn't read the date '{when}'. Use today, tomorrow, a weekday or YYYY-MM-DD.")
    result: dict = {}
    request = (
        f"Today is {today:%A %Y-%m-%d}.\n"
        f"Occasion: {occasion}\nWhere: {location}\n"
        f"When: {day:%A %Y-%m-%d}, {time or 'time not given (use the usual hours for this occasion)'}\n"
        + (f"Notes: {notes}\n" if notes else "")
        + f"Give me {n_outfits} outfit option{'s' if n_outfits != 1 else ''}."
    )
    # a follow-up may ask for more or fewer looks, so the number is only checked the first time
    tools = make_tools(catalog, result, None if previous else n_outfits, forecast)
    if previous:
        request += follow_up_text(previous, change)
        if previous.get("weather"):
            result["weather"] = previous["weather"]
            result["weather_calls"].append({"location": location, "date": day.isoformat(), "from": "the earlier looks"})

    client = anthropic.Anthropic()
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=16000,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        # the closet list is the same on every request, so cache it
        system=[{"type": "text", "text": SYSTEM.format(persona=PERSONA[source]) + catalog_text(catalog), "cache_control": {"type": "ephemeral"}}],
        tools=tools,
        messages=[{"role": "user", "content": request}],
        max_iterations=12,
    )
    try:
        final, messages, t0 = None, [], clock()
        for message in runner:
            final = message
            messages.append(message)
            if on_message:
                on_message(message)
            for block in message.content:
                if block.type == "tool_use" and on_step:
                    on_step(block.name, block.input)
    except anthropic.AuthenticationError:
        raise StylistError("Not signed in to the Claude API. Run `ant auth login` or set ANTHROPIC_API_KEY.")
    except anthropic.RateLimitError:
        raise StylistError("The Claude API is rate limiting us, even after retries. Try again in a minute.")
    except anthropic.APIConnectionError:
        raise StylistError("Could not reach the Claude API. Check your internet connection.")
    except anthropic.BadRequestError as e:
        if "credit balance" in str(e):
            raise StylistError("The Claude API account is out of credit. Add some under Plans & Billing in the Claude Console.")
        raise

    if final is not None and final.stop_reason == "refusal":
        raise StylistError("Claude declined this request.")
    best = result.get("best")
    if not best:
        text = "".join(b.text for b in (final.content if final else []) if b.type == "text")
        raise StylistError("No outfits came back." + (f"\n{text}" if text else ""))

    outfits = best["outfits"]
    for o in outfits:
        o["items"] = [{"id": pid, "name": catalog[pid]["name"], "image": catalog[pid]["file"],
                       "category": catalog[pid]["category"]} for pid in o["item_ids"]]
    record = {"closet": source, "request": {"occasion": occasion, "location": location, "date": when, "time": time,
                          "notes": notes, "outfits": n_outfits},
              "date": day.isoformat(), "vibe": best["vibe"], "weather": result.get("weather"),
              "weather_summary": best["weather_summary"], "outfits": outfits,
              "checks": {"attempts": len(result["attempts"]), "unresolved": best["problems"],
                         "sent_back": [a["problems"] for a in result["attempts"] if a["problems"]]},
              "photos_viewed": result["photos_viewed"], "stats": run_stats(messages, clock() - t0)}
    if record["checks"]["unresolved"]:  # the last set was shown as it is, not sent back
        record["checks"]["sent_back"] = record["checks"]["sent_back"][:-1]
    if previous:
        record["changes"] = previous.get("changes", []) + [change]
    if not save:
        record["attempts"], record["weather_calls"] = result["attempts"], result["weather_calls"]
        return record

    os.makedirs(OUT_DIR, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", occasion.lower()).strip("_")[:40] or "look"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    record["id"] = f"{stamp}_{slug}"
    header = f"{occasion} · {location} · {day:%a %b %d}" + (f", {time}" if time else "")
    for n, o in enumerate(outfits, 1):
        path = os.path.join(OUT_DIR, f"{stamp}_{slug}_{n}.jpg")
        collage(catalog, o, path, header)
        o["picture"] = os.path.relpath(path, ROOT)
    with open(os.path.join(OUT_DIR, f"{stamp}_{slug}.json"), "w") as f:
        json.dump(record, f, indent=1)
    return record


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--occasion", required=True, help='What it is for, e.g. "brunch with friends"')
    ap.add_argument("--location", default="New York, NY", help='Any city, e.g. "Paris, France", "Tokyo" or "Brooklyn, NY" (default: New York, NY)')
    ap.add_argument("--date", default="today", help="today, tomorrow, a weekday name, or YYYY-MM-DD")
    ap.add_argument("--time", default="", help='e.g. "7pm", "8am-6pm", "evening" (default: the usual time for the occasion)')
    ap.add_argument("--notes", default="", help='Anything else, e.g. "no heels" (the vibe is read from the occasion)')
    ap.add_argument("--outfits", type=int, default=3, help="How many options (default 3)")
    ap.add_argument("--closet", choices=["auto", "mine", "demo"], default="auto",
                    help="auto (default): your uploaded closet if it has pieces, else the demo closet")
    args = ap.parse_args()

    def show(name, inp):
        if name != "present_outfits":
            print(f"  · {name}({', '.join(f'{k}={v}' for k, v in inp.items())})", flush=True)

    print("Checking the weather and your closet...", flush=True)
    try:
        rec = recommend(args.occasion, args.location, args.date, args.time, args.notes, args.outfits, show, args.closet)
    except StylistError as e:
        sys.exit(str(e))
    print(f"\nThe vibe: {rec['vibe']}\n{rec['weather_summary']}\n")
    for n, o in enumerate(rec["outfits"], 1):
        print(f"{n}. {o['title']}")
        for it in o["items"]:
            print(f"   - {it['name']}  ({it['id']})")
        print(f"   Why: {o['why']}")
        print(f"   Tip: {o['styling_tip']}")
        print(f"   Picture: {o['picture']}\n")


if __name__ == "__main__":
    main()
