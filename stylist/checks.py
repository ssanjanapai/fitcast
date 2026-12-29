"""Rules an outfit has to pass before the stylist may present it.

check_outfits() returns a list of plain-language problems (empty = fine). The
agent gets them back as the tool result, so it can fix them and try again.

Every rule gives way when the closet can't meet it: no shoes in the closet means
shoes aren't required, only suede shoes means suede in the rain is allowed.
Rules cover structure and weather only. Taste is judged in evals/.
"""
import re

BOTTOMS = {"pants", "skirts", "shorts"}
SNOW_CODES = {71, 73, 75, 77, 85, 86}
DEEP_SNOW_CODES = {73, 75, 86}  # more than a dusting

# Closet types are free text for uploaded clothes, so match on words, not exact names.
LAYER_JACKET = re.compile(r"blazer|denim|moto|biker|bomber|utility|vest|gilet|shacket|shrug|cape")
NOT_A_DAY_BAG = re.compile(r"wallet|suitcase|luggage|weekender|duffel")
RAIN_GEAR = re.compile(r"umbrella|\brain|trench|waterproof|gore-?tex")
OPEN_SHOE = re.compile(r"sandal|slide|flip.?flop|mule|espadrille|peep.?toe|open.?toe")
SNOW_SHOE = re.compile(r"snow|\brain|waterproof|wellington|duck boot|hiking")
SUEDE = re.compile(r"suede|nubuck")
LEGWEAR = re.compile(r"legging|jogger|short|pants|tights|skirt|skort")
SWIM = re.compile(r"bikini|swim")


def _text(p: dict) -> str:
    return f"{p['item']} {p['name']} {p['material']}".lower().replace("_", " ")


def _kind(p: dict) -> str:
    """top, bottom, full (dress, swimsuit), shoes, bag, coat, or other."""
    cat, item = p["category"], p["item"].lower().replace("_", " ")
    if cat == "tops":
        return "top"
    if cat in BOTTOMS:
        return "bottom"
    if cat == "dresses_jumpsuits":
        return "full"
    if cat == "shoes" or (cat == "loungewear" and "slipper" in item):
        return "shoes"
    if cat == "bags":
        return "other" if "wallet" in item else "bag"
    if cat == "coats_jackets":
        return "coat"
    if cat == "activewear":
        if SWIM.search(item):
            return "full"
        return "bottom" if LEGWEAR.search(item) else "other" if "cover" in item else "top"
    if cat == "loungewear" and re.search(r"pajama|robe|lounge", item):
        return "full"  # sets are photographed as one piece
    return "other"


def _core(ids: list, catalog: dict) -> frozenset:
    """The clothes that make a look a different look: not shoes, coats or accessories."""
    return frozenset(i for i in ids if _kind(catalog[i]) in ("top", "bottom", "full"))


def unknown_ids(outfits: list, catalog: dict) -> list:
    return sorted({i for o in outfits for i in o["item_ids"] if i not in catalog})


def check_outfits(outfits: list, catalog: dict, weather: dict = None, n_wanted: int = None) -> list:
    """Problems with these outfits. Every id must already be in the catalog (see unknown_ids)."""
    problems = []
    owned = {}
    for p in catalog.values():
        owned.setdefault(_kind(p), []).append(p)
    count = lambda k: len(owned.get(k, []))

    if n_wanted:
        possible = count("full") + min(count("top"), count("bottom"))
        if len(outfits) > n_wanted:
            problems.append(f"You gave {len(outfits)} outfits but {n_wanted} were asked for.")
        elif len(outfits) < min(n_wanted, possible):
            problems.append(f"You gave {len(outfits)} outfits but {n_wanted} were asked for, and the closet has enough for {min(n_wanted, possible)}.")

    seen = {}
    for n, o in enumerate(outfits, 1):
        core = _core(o["item_ids"], catalog)
        same = next((m for other, m in seen.items() if core and other and (core <= other or other <= core)), None)
        if same:  # equal, or one is the other with a layer added
            problems.append(f"Outfits {same} and {n} use the same main clothes. Make them different looks, "
                            "or give fewer if the closet is too small.")
        seen.setdefault(core, n)
        problems += [f"Outfit {n} (\"{o['title']}\"): {p}" for p in _check_one(o["item_ids"], catalog, owned, weather)]
    return problems


def _check_one(ids: list, catalog: dict, owned: dict, weather: dict) -> list:
    out = []
    pieces = [catalog[i] for i in dict.fromkeys(ids)]
    by = {}
    for p in pieces:
        by.setdefault(_kind(p), []).append(p)

    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        out.append(f"lists {', '.join(dupes)} more than once.")

    # a complete look
    if "full" not in by:
        for kind in ("top", "bottom"):
            if kind not in by and owned.get(kind):
                out.append(f"has no {kind} (and no dress or jumpsuit).")
    for kind in ("shoes", "bag"):
        if kind not in by and owned.get(kind):
            out.append(f"has no {kind}.")

    # one piece per slot
    if len(by.get("shoes", [])) > 1:
        out.append(f"has more than one pair of shoes: {names_of(by['shoes'])}.")
    day_bags = [p for p in by.get("bag", []) if not NOT_A_DAY_BAG.search(_text(p))]
    if len(day_bags) > 1:
        out.append(f"has more than one bag: {names_of(day_bags)}.")
    coats = [p for p in by.get("coat", []) if not LAYER_JACKET.search(p["item"].lower().replace("_", " "))]
    if len(coats) > 1:
        out.append(f"has more than one coat: {names_of(coats)}.")
    regular = [p for p in by.get("bottom", []) if p["category"] in BOTTOMS]
    if len(regular) > 1:
        out.append(f"has more than one bottom: {names_of(regular)}.")

    if weather:
        out += _check_weather(pieces, by, owned, weather)
    return out


def _check_weather(pieces: list, by: dict, owned: dict, w: dict) -> list:
    out = []
    snowing = w.get("weather_code") in SNOW_CODES
    wet = snowing or (w.get("precip_chance", 0) >= 60 and w.get("precip_in", 0) >= 0.05)

    if w["feels_min"] <= 40:
        warm = lambda ps: [p for p in ps if p["warmth"] >= 3]
        if warm(owned.get("coat", [])) and not warm(by.get("coat", [])):
            out.append(f"has no warm coat, and it feels like {w['feels_min']}°F / {w['feels_min_c']}°C.")
    if w["feels_min"] >= 75:
        heavy = [p for p in pieces if p["warmth"] >= 4]
        if heavy:
            out.append(f"is too warm for {w['feels_min']}°F / {w['feels_min_c']}°C or hotter: {names_of(heavy)}.")

    if wet:
        gear = lambda ps: [p for p in ps if RAIN_GEAR.search(_text(p))]
        everything = [p for ps in owned.values() for p in ps]
        if not snowing and gear(everything) and not gear(pieces):
            out.append("has nothing for the rain. Add an umbrella, raincoat, trench or rain boots.")
        shoes = by.get("shoes", [])
        ok = lambda p: not SUEDE.search(_text(p)) or "snow" in _text(p)
        if any(not ok(p) for p in shoes) and any(ok(p) for p in owned["shoes"]):
            out.append(f"has suede shoes in the wet: {names_of(shoes)}.")
        formal = any(p["formality"] >= 5 for p in pieces)  # evening shoes with a gown are fine
        closed = [p for p in owned.get("shoes", []) if not OPEN_SHOE.search(_text(p))]
        sturdy = [p for p in owned.get("shoes", []) if SNOW_SHOE.search(_text(p))]
        sturdy = [p for p in sturdy if not SUEDE.search(_text(p))] or sturdy  # suede soaks through, so only if it's all there is
        if w.get("weather_code") in DEEP_SNOW_CODES and not formal and sturdy and shoes and not any(p in sturdy for p in shoes):
            out.append(f"has shoes that won't keep the snow out: {names_of(shoes)}. "
                       f"Better in this closet, even if more than one outfit uses them: {names_of(sturdy)}.")
        elif snowing and not formal and closed and any(OPEN_SHOE.search(_text(p)) for p in shoes):
            out.append(f"has open shoes in the snow: {names_of(shoes)}.")
    return out


def names_of(ps: list) -> str:
    return ", ".join(p["name"] for p in ps)
