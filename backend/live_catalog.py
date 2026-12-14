"""Live catalog layer.

Every product NIRA recommends is matched against Open Beauty Facts (OBF)
so the packshot and ingredient list shown come from that exact product's
live record — never a shared stock photo. Matches are cached in Mongo
(`catalog_live`) and held in memory; unmatched products show a brand
tile instead of a wrong image.
"""

from __future__ import annotations

import asyncio
import logging
import re
import unicodedata
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

OBF_SEARCH = "https://world.openbeautyfacts.org/cgi/search.pl"
OBF_PRODUCT = "https://world.openbeautyfacts.org/api/v2/product/{code}.json"
HEADERS = {"User-Agent": "NIRA-Skincare/1.0 (contact: hello@nira.app)", "Accept": "application/json"}
FIELDS = "code,product_name,brands,image_front_url,ingredients_text_en,ingredients_text"
TTL_MATCH = timedelta(days=14)
TTL_MISS = timedelta(days=2)

_LIVE: dict[str, dict] = {}  # product_id -> live record
_STOP = {"the", "and", "for", "with", "spf", "face", "facial", "de", "la", "le", "skin"}


def _fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _fold(s))


def _tokens(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", _fold(s)) if len(t) > 2 and t not in _STOP}


def _split_ingredients(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text or "").strip().rstrip(".")
    parts = [p.strip(" .*_") for p in re.split(r",(?![^()]*\))", text)]
    return [p for p in parts if 1 < len(p) < 80][:60]


# Product-type words: if the live record names a different type of product
# (e.g. "cleanser" when we want a gel moisturizer) it is not a match.
_TYPE_WORDS = {"cleanser", "wash", "toner", "tonic", "serum", "mask", "balm", "mist", "oil", "scrub",
               "shampoo", "body", "lotion", "cream", "sunscreen", "foundation", "concealer", "primer", "mascara"}


def _score(row: dict, brand: str, name: str) -> float:
    if _norm(brand) not in _norm(row.get("brands", "")):
        return 0.0
    want = _tokens(name)
    if not want:
        return 0.0
    got = _tokens(row.get("product_name", ""))
    if (got & _TYPE_WORDS) - want:
        return 0.0
    # Short/numbered tokens (BHA, 10%, B5) are what distinguish variants — all must match.
    if any((len(t) <= 4 or any(c.isdigit() for c in t)) and t not in got for t in want):
        return 0.0
    return len(want & got) / len(want)


def _record(row: dict) -> dict:
    ings = _split_ingredients(row.get("ingredients_text_en") or row.get("ingredients_text") or "")
    code = row.get("code")
    return {
        "matched": True,
        "obf_code": code,
        "obf_name": row.get("product_name"),
        "image": row.get("image_front_url"),
        "ingredients": ings,
        "source_url": f"https://world.openbeautyfacts.org/product/{code}",
    }


async def _query(client: httpx.AsyncClient, terms: str, size: int = 20) -> Optional[list]:
    params = {"search_terms": terms, "search_simple": 1, "json": 1, "page_size": size, "fields": FIELDS}
    try:
        r = await client.get(OBF_SEARCH, params=params)
        if r.status_code != 200:
            return None
        return r.json().get("products", [])
    except Exception:
        logger.warning("OBF search failed for %s", terms)
        return None


async def _search(client: httpx.AsyncClient, brand: str, name: str) -> Optional[dict]:
    short = " ".join(sorted(_tokens(name), key=len, reverse=True)[:2])
    rows: list = []
    failed = True
    for terms, size in ((f"{brand} {name}", 20), (f"{brand} {short}", 20), (brand, 100)):
        got = await _query(client, terms, size)
        if got is None:
            continue
        failed = False
        rows += got
        if any(_score(r, brand, name) >= 0.6 and r.get("image_front_url") for r in got):
            break
    if failed:
        return None
    best, best_score = None, 0.0
    for row in rows:
        if not row.get("image_front_url"):
            continue
        s = _score(row, brand, name)
        if s > best_score:
            best, best_score = row, s
    return _record(best) if best and best_score >= 0.6 else {"matched": False}


async def warm(db, products: list[dict]) -> None:
    """Load cache, then refresh anything stale against OBF."""
    now = datetime.now(timezone.utc)
    async for doc in db.catalog_live.find({}, {"_id": 0}):
        _LIVE[doc["id"]] = doc
    stale = []
    for p in products:
        doc = _LIVE.get(p["id"])
        if doc:
            ttl = TTL_MATCH if doc.get("matched") else TTL_MISS
            checked = datetime.fromisoformat(doc["checked_at"])
            if now - checked < ttl:
                continue
        stale.append(p)
    if not stale:
        return
    sem = asyncio.Semaphore(3)
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
        async def one(p):
            async with sem:
                rec = await _search(client, p["brand"], p["name"])
            if rec is None:
                return
            rec.update({"id": p["id"], "checked_at": datetime.now(timezone.utc).isoformat()})
            _LIVE[p["id"]] = rec
            await db.catalog_live.update_one({"id": p["id"]}, {"$set": rec}, upsert=True)
        await asyncio.gather(*(one(p) for p in stale))
    logger.info("Live catalog: %d/%d products matched", sum(1 for v in _LIVE.values() if v.get("matched")), len(products))


def apply_live(p: dict) -> dict:
    """Overlay the live OBF record onto a curated product."""
    live = _LIVE.get(p["id"]) or {}
    out = {**p, "image": None, "live": False, "image_source": None, "source_url": None}
    if live.get("matched"):
        out["image"] = live["image"]
        out["live"] = True
        out["image_source"] = "Open Beauty Facts"
        out["source_url"] = live["source_url"]
        if len(live.get("ingredients") or []) >= 5:
            out["ingredients"] = live["ingredients"]
            out["ingredients_source"] = "Open Beauty Facts"
    return out


async def fetch_obf_product(code: str) -> Optional[dict]:
    try:
        async with httpx.AsyncClient(headers=HEADERS, timeout=10) as client:
            r = await client.get(OBF_PRODUCT.format(code=code), params={"fields": FIELDS})
        if r.status_code != 200:
            return None
        row = r.json().get("product")
    except Exception:
        logger.warning("OBF product fetch failed for %s", code)
        return None
    if not row or not row.get("product_name"):
        return None
    rec = _record(row)
    rec["brand"] = (row.get("brands") or "").split(",")[0].strip()
    return rec


async def search_obf(q: str, limit: int = 8) -> list[dict]:
    """Free-text product lookup for type-ahead. Returns [{brand, name}]."""
    async with httpx.AsyncClient(headers=HEADERS, timeout=6) as client:
        rows = await _query(client, q, 20)
    out = []
    for r in rows or []:
        name = (r.get("product_name") or "").strip()
        brand = (r.get("brands") or "").split(",")[0].strip()
        if name and brand:
            # Drop the brand if OBF repeats it inside the name.
            if name.lower().startswith(brand.lower()):
                name = name[len(brand):].strip(" -–") or name
            out.append({"brand": brand, "name": name})
        if len(out) >= limit:
            break
    return out
