"""Your own closet: photos you upload, cleaned up and tagged by Claude.

Pieces live in my_closet/images/ and my_closet/catalog.json, in the same shape
as the demo closet's closet/catalog.json, so the stylist can use either. When
my_closet is empty, the stylist falls back to the demo closet.
"""
import base64
import io
import json
import os
import threading
import uuid
from datetime import datetime
from typing import List, Literal

import anthropic
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from tag_closet import Tags

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "my_closet")
IMAGES = os.path.join(DIR, "images")
CATALOG = os.path.join(DIR, "catalog.json")
DEMO_CATALOG = os.path.join(ROOT, "closet", "catalog.json")
MODEL = "claude-opus-5-6"
MAX_SIDE = 900          # stored image size, long side in pixels
MAX_UPLOAD = 25 << 20   # 25 MB per photo

CATEGORIES = ["tops", "pants", "skirts", "dresses_jumpsuits", "shorts", "coats_jackets", "activewear",
              "loungewear", "shoes", "hats", "bags", "accessories"]
Category = Literal["tops", "pants", "skirts", "dresses_jumpsuits", "shorts", "coats_jackets", "activewear",
                   "loungewear", "shoes", "hats", "bags", "accessories"]

_lock = threading.Lock()  # one writer at a time for catalog.json

try:  # iPhone photos are often HEIC
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

_rembg_session = None
_rembg_lock = threading.Lock()


def _remove_background(img: Image.Image) -> Image.Image:
    """Cut the garment out onto white. Falls back to the original photo if rembg isn't installed."""
    global _rembg_session
    try:
        from rembg import new_session, remove
    except ImportError:
        return img
    with _rembg_lock:  # the model isn't safe to share across threads
        if _rembg_session is None:
            _rembg_session = new_session("u2net")
        cut = remove(img, session=_rembg_session)
    alpha = cut.split()[-1]
    box = alpha.point(lambda a: 255 if a > 40 else 0).getbbox()
    if not box or (box[2] - box[0]) * (box[3] - box[1]) < 0.04 * img.width * img.height:
        return img  # the cutout found almost nothing; keep the photo rather than lose the piece
    white = Image.new("RGB", cut.size, "white")
    white.paste(cut, mask=alpha)
    pad = int(0.04 * max(box[2] - box[0], box[3] - box[1]))
    return white.crop((max(0, box[0] - pad), max(0, box[1] - pad),
                       min(cut.width, box[2] + pad), min(cut.height, box[3] + pad)))


class UploadTags(Tags):
    is_clothing: bool = Field(description="False if the photo shows no wearable piece (a pet, a room, a screenshot, a person's face only)")
    piece_count: int = Field(description="How many separate wearable pieces are clearly visible")
    category: Category = Field(description="The closet category of the main piece")
    slot: str = Field(description="Specific type in snake_case, e.g. white_tee, straight_leg_jeans, ankle_boots, crossbody_bag")


PROMPT = """This photo is one piece from someone's own closet, taken on their phone, so the background, light and folding may be imperfect.
Describe the main piece as it really is. If several pieces are visible, describe the most prominent one and count them all."""


def _tag(path: str) -> UploadTags:
    with open(path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode()
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}},
               {"type": "text", "text": PROMPT}]
    client = anthropic.Anthropic()
    last = None
    for _ in range(2):  # a schema_enforcement_failed reply can succeed on resend
        try:
            resp = client.beta.messages.parse(
                model=MODEL, max_tokens=4000, output_config={"effort": "low"},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                messages=[{"role": "user", "content": content}], output_format=UploadTags,
            )
        except ValueError:
            continue
        last = resp.stop_reason
        if resp.stop_reason == "end_turn" and resp.parsed_output:
            return resp.parsed_output
    raise RuntimeError(f"Claude couldn't tag this photo (stop reason: {last}).")


# ---------- catalog ----------
def load() -> dict:
    if not os.path.exists(CATALOG):
        return {}
    with open(CATALOG) as f:
        return json.load(f)


def _save(cat: dict):
    os.makedirs(DIR, exist_ok=True)
    tmp = CATALOG + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cat, f, indent=1)
    os.replace(tmp, CATALOG)  # atomic, so a crash never leaves half a file


def public(pid: str, p: dict) -> dict:
    return {"id": pid, **p, "image": p["file"]}


def add_photo(raw: bytes) -> dict:
    """Clean up one photo, tag it with Claude and add it to the closet. Returns the new piece."""
    if len(raw) > MAX_UPLOAD:
        raise ValueError("That photo is over 25 MB.")
    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img)  # phone photos are often stored sideways
        img = img.convert("RGB")
    except Exception:
        raise ValueError("That file isn't a photo we can open (JPG, PNG, WEBP or HEIC).")
    img.thumbnail((1600, 1600))
    img = _remove_background(img)
    img.thumbnail((MAX_SIDE, MAX_SIDE))

    os.makedirs(IMAGES, exist_ok=True)
    pid = "my_" + uuid.uuid4().hex[:8]
    rel = f"my_closet/images/{pid}.jpg"
    path = os.path.join(ROOT, rel)
    img.save(path, quality=90)
    try:
        t = _tag(path)
    except Exception:
        os.remove(path)
        raise
    if not t.is_clothing:
        os.remove(path)
        raise ValueError("That doesn't look like a piece of clothing, so it wasn't added.")

    tags = t.model_dump()
    piece = {
        "file": rel, "category": tags.pop("category"), "item": tags.pop("slot"),
        "occasions": [], "source": "user", "added": datetime.now().isoformat(timespec="seconds"),
        "piece_count": tags.pop("piece_count"), **{k: v for k, v in tags.items() if k != "is_clothing"},
    }
    with _lock:
        cat = load()
        cat[pid] = piece
        _save(cat)
    return public(pid, piece)


def update(pid: str, changes: dict) -> dict:
    allowed = {"name", "category", "colors", "formality", "warmth"}
    with _lock:
        cat = load()
        if pid not in cat:
            raise KeyError(pid)
        p = cat[pid]
        for k, v in changes.items():
            if k not in allowed:
                continue
            if k == "category" and v not in CATEGORIES:
                raise ValueError(f"Unknown category '{v}'.")
            if k == "colors":
                v = [c.strip() for c in (v.split(",") if isinstance(v, str) else v) if str(c).strip()][:6]
            if k in ("formality", "warmth"):
                v = max(1, min(5, int(v)))
            if k == "name":
                v = str(v).strip()[:80] or p["name"]
            p[k] = v
        p["edited"] = True
        _save(cat)
    return public(pid, p)


def delete(pid: str):
    with _lock:
        cat = load()
        p = cat.pop(pid, None)
        if p is None:
            raise KeyError(pid)
        _save(cat)
    try:
        os.remove(os.path.join(ROOT, p["file"]))
    except FileNotFoundError:
        pass


# ---------- which closet the stylist uses ----------
def coverage(cat: dict) -> dict:
    cats = {p["category"] for p in cat.values()}
    return {
        "tops": bool(cats & {"tops"}) or "dresses_jumpsuits" in cats,
        "bottoms": bool(cats & {"pants", "skirts", "shorts"}) or "dresses_jumpsuits" in cats,
        "shoes": "shoes" in cats,
        "outerwear": "coats_jackets" in cats,
        "bags": "bags" in cats,
    }


def choose(source: str = "auto") -> tuple:
    """Return (source, catalog). 'auto' uses your closet if it has any pieces, else the demo closet."""
    mine = load()
    if source == "mine" or (source == "auto" and mine):
        return "mine", mine
    with open(DEMO_CATALOG) as f:
        return "demo", json.load(f)
