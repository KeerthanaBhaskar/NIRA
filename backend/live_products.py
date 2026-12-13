"""Live product feed backed by Open Beauty Facts (OBF).

OBF is a free, community-maintained cosmetics database with a JSON API and
Open Database License. We use it to power a weekly-refreshed "Trending in
your region" rail. Results are cached in MongoDB for 7 days per
(region, category) so we don't hammer their servers or block the UI.
"""

from __future__ import annotations

import asyncio
import logging
import urllib.parse
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx

from regions import normalize_region, convert_price, region_meta, stockists_for


logger = logging.getLogger(__name__)

OBF_BASE = "https://world.openbeautyfacts.org/api/v2/search"

# OBF uses country tag slugs like "en:united-states".
_COUNTRY_TAG = {
    "US": "en:united-states",
    "IN": "en:india",
    "UK": "en:united-kingdom",
    "AU": "en:australia",
    "DE": "en:germany",
    "CA": "en:canada",
}

# OBF category slugs for our routine steps. Multiple tags per step
# because OBF tagging is inconsistent — try each in order and merge.
_CATEGORY_TAGS = {
    "cleanser": ["en:facial-cleansers", "en:face-washes", "en:cleansing-milks"],
    "toner": ["en:tonics", "en:face-toners", "en:facial-toners"],
    "serum": ["en:serums", "en:facial-serums", "en:face-serums"],
    "moisturizer": ["en:moisturizers", "en:face-creams", "en:face-moisturizers"],
    "sunscreen": ["en:sunscreens", "en:face-sunscreens", "en:facial-sunscreens"],
}

_STEP_ORDER = ["cleanser", "toner", "serum", "moisturizer", "sunscreen"]

# Rough retail price defaults per step (USD) if OBF doesn't carry one.
_DEFAULT_STEP_PRICE = {"cleanser": 14, "toner": 18, "serum": 22, "moisturizer": 20, "sunscreen": 24}

_HEADERS = {
    "User-Agent": "NIRA-Skincare/1.0 (contact: hello@nira.app)",
    "Accept": "application/json",
}


async def _fetch(client: httpx.AsyncClient, region: str, step: str, page_size: int = 12) -> list[dict]:
    """Fetch products from OBF for a region + step. Returns raw OBF rows,
    merged across every category slug we know about for that step."""
    seen: dict[str, dict] = {}
    for cat in _CATEGORY_TAGS[step]:
        params = {
            "countries_tags_en": _COUNTRY_TAG.get(region, "en:united-states"),
            "categories_tags_en": cat,
            "fields": "code,product_name,brands,image_front_small_url,image_url,ingredients_text_en,ingredients_text,unique_scans_n,popularity_key",
            "page_size": page_size,
            "sort_by": "popularity_key",
        }
        url = f"{OBF_BASE}?{urllib.parse.urlencode(params)}"
        try:
            r = await client.get(url)
            if r.status_code != 200:
                logger.warning("OBF returned %s for %s", r.status_code, url)
                continue
            for row in r.json().get("products", []):
                code = row.get("code")
                if code and code not in seen:
                    seen[code] = row
        except Exception:
            logger.exception("OBF fetch failed for %s", cat)
    # Sort merged rows by popularity_key desc (OBF returns mixed types)
    def _pop(r):
        v = r.get("popularity_key") or r.get("unique_scans_n") or 0
        try:
            return int(v)
        except (TypeError, ValueError):
            return 0
    rows = list(seen.values())
    rows.sort(key=_pop, reverse=True)
    return rows[:page_size]


def _transform(row: dict, step: str, region: str) -> Optional[dict]:
    """Coerce an OBF row into NIRA's product shape (trending subset).
    Returns None when the row is too incomplete to display."""
    name = (row.get("product_name") or "").strip()
    brand = (row.get("brands") or "").split(",")[0].strip()
    image = (row.get("image_front_small_url") or row.get("image_url") or "").strip()
    if not name or not brand or not image:
        return None
    ingredients_text = (row.get("ingredients_text_en") or row.get("ingredients_text") or "").strip()
    ingredients = [i.strip() for i in ingredients_text.split(",") if i.strip()] if ingredients_text else []
    usd_price = _DEFAULT_STEP_PRICE.get(step, 18)
    meta = region_meta(region)
    return {
        "id": f"obf-{row.get('code')}",
        "source": "open_beauty_facts",
        "name": name,
        "brand": brand,
        "step": step,
        "image": image,
        "ingredients": ingredients[:40],
        "price": usd_price,
        "price_local": convert_price(usd_price, region),
        "currency": meta["currency"],
        "currency_symbol": meta["currency_symbol"],
        "retailers": stockists_for(brand, name, region),
        "popularity": row.get("popularity_key") or row.get("unique_scans_n") or 0,
    }


def _iso_week_key() -> str:
    now = datetime.now(timezone.utc)
    y, w, _ = now.isocalendar()
    return f"{y}-W{w:02d}"


async def get_trending(db, region: str) -> dict:
    """Return the weekly-refreshed trending list for a region.
    Cached in mongo `trending_cache` keyed by region + ISO week."""
    region = normalize_region(region)
    week = _iso_week_key()
    cache_key = f"{region}:{week}"

    cached = await db.trending_cache.find_one({"key": cache_key}, {"_id": 0})
    if cached and cached.get("products"):
        return cached

    grouped: dict[str, list[dict]] = {}
    async with httpx.AsyncClient(headers=_HEADERS, timeout=8) as client:
        raws = await asyncio.gather(*(_fetch(client, region, s, page_size=6) for s in _STEP_ORDER))
    for step, raw in zip(_STEP_ORDER, raws):
        picks = [t for t in (_transform(r, step, region) for r in raw) if t]
        grouped[step] = picks[:5]

    flat: list[dict] = []
    seen_ids: set[str] = set()
    # interleave one per step so the rail feels varied
    max_rows = max((len(v) for v in grouped.values()), default=0)
    for i in range(max_rows):
        for step in _STEP_ORDER:
            if i < len(grouped[step]) and grouped[step][i]["id"] not in seen_ids:
                seen_ids.add(grouped[step][i]["id"])
                flat.append(grouped[step][i])

    payload = {
        "key": cache_key,
        "region": region,
        "week": week,
        "products": flat[:20],
        "by_step": grouped,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "attribution": "Data © Open Beauty Facts contributors, ODbL license.",
    }
    await db.trending_cache.update_one({"key": cache_key}, {"$set": payload}, upsert=True)
    return payload
