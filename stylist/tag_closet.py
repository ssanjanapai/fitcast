"""One-time pass: Claude looks at every closet photo and writes closet/catalog.json.

The product titles in metadata.csv often leave out colour and fabric, so the
stylist needs these tags to mix and match. Re-running only tags new pieces.

Usage: python stylist/tag_closet.py [--workers 4]
"""
import argparse
import base64
import csv
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Literal

import anthropic
from pydantic import BaseModel, Field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = os.path.join(ROOT, "closet", "catalog.json")
MODEL = "claude-opus-5-6"

Season = Literal["spring", "summer", "fall", "winter"]


class Tags(BaseModel):
    name: str = Field(description="Short everyday name, e.g. 'black ribbed tank' or 'camel wool coat'")
    colors: List[str] = Field(description="Main colours, most dominant first, plain words like 'black', 'cream', 'light wash denim'")
    pattern: str = Field(description="'solid' or the pattern, e.g. 'breton stripe', 'floral', 'plaid'")
    material: str = Field(description="Best guess at fabric, e.g. 'cotton jersey', 'silk', 'wool', 'leather'")
    formality: int = Field(description="1 = lounge/gym, 2 = casual, 3 = smart casual, 4 = office/dressy, 5 = black tie")
    warmth: int = Field(description="1 = very light (summer), 3 = mid-weight, 5 = heavy winter")
    seasons: List[Season]
    style: List[str] = Field(description="2-4 style words, e.g. 'minimal', 'edgy', 'romantic', 'preppy', 'sporty'")
    pairs_well_with: str = Field(description="One short sentence on what this piece goes with")


PROMPT = """This is one piece from the closet of a 26-year-old woman in New York City.
Catalog title: "{desc}". Wardrobe slot: {item} ({category}).
Describe what you see in the photo, not what the title claims, if they disagree."""


def tag(client: anthropic.Anthropic, row: dict) -> dict:
    with open(os.path.join(ROOT, row["file"]), "rb") as f:
        img = base64.standard_b64encode(f.read()).decode()
    content = [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": img}},
        {"type": "text", "text": PROMPT.format(desc=row["description"], item=row["item"].replace("_", " "),
                                               category=row["category"].replace("_", " "))},
    ]
    for _ in range(2):  # a schema_enforcement_failed reply can succeed on resend
        try:
            resp = client.beta.messages.parse(
                model=MODEL,
                max_tokens=4000,
                output_config={"effort": "low"},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                messages=[{"role": "user", "content": content}],
                output_format=Tags,
            )
        except ValueError:  # cut-off or invalid JSON
            continue
        if resp.stop_reason == "end_turn" and resp.parsed_output:
            return resp.parsed_output.model_dump()
    raise RuntimeError(f"could not tag {row['file']} (last stop_reason: {resp.stop_reason})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(os.path.join(ROOT, "metadata.csv"))))
    catalog = json.load(open(CATALOG)) if os.path.exists(CATALOG) else {}
    live = {os.path.basename(r["file"])[:-4] for r in rows}
    catalog = {k: v for k, v in catalog.items() if k in live}  # forget pieces no longer in the closet
    todo = [r for r in rows if os.path.basename(r["file"])[:-4] not in catalog]
    print(f"{len(rows)} pieces, {len(todo)} to tag")

    client = anthropic.Anthropic()
    lock = threading.Lock()

    def save():
        with open(CATALOG, "w") as f:
            json.dump(dict(sorted(catalog.items())), f, indent=1)

    # fail fast on sign-in problems instead of failing all 200 pieces one by one
    try:
        client.models.retrieve(MODEL)
    except anthropic.AuthenticationError:
        sys.exit("Not signed in to the Claude API. Run `ant auth login` or set ANTHROPIC_API_KEY, then re-run.")
    except anthropic.PermissionDeniedError:
        sys.exit(f"This account can't use {MODEL}. Check your Claude Console organization.")

    failed = 0
    with ThreadPoolExecutor(args.workers) as pool:
        futures = {pool.submit(tag, client, r): r for r in todo}
        for i, fut in enumerate(as_completed(futures), 1):
            r = futures[fut]
            pid = os.path.basename(r["file"])[:-4]
            try:
                t = fut.result()
            except Exception as e:  # keep going; a re-run picks up what failed
                failed += 1
                print(f"  ! {pid}: {type(e).__name__}: {e}")
                continue
            with lock:
                catalog[pid] = {"file": r["file"], "category": r["category"], "item": r["item"],
                                "occasions": r["occasions"].split(";"), **t}
                if i % 10 == 0:
                    save()
            print(f"  [{i}/{len(todo)}] {pid}: {t['name']}")
    save()
    print(f"catalog: {len(catalog)} of {len(rows)} pieces tagged -> {os.path.relpath(CATALOG, ROOT)}")
    if failed:
        sys.exit(f"{failed} pieces failed. Run this script again to retry just those.")


if __name__ == "__main__":
    main()
