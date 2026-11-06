"""Makeup catalog — curated seed + live Makeup API fetch, region-aware.

Makeup API (makeup-api.herokuapp.com) is free, no key. We layer a curated
regional seed on top so non-US regions see local favourites.
"""

from __future__ import annotations
import logging
import urllib.parse
import requests

from regions import normalize_region, convert_price, region_meta, retailers_for

logger = logging.getLogger(__name__)
MAKEUP_API = "https://makeup-api.herokuapp.com/api/v1/products.json"

CATEGORIES = ["foundation", "concealer", "blush", "bronzer", "eyeliner", "eyeshadow", "eyebrow", "mascara", "lipstick", "lip_liner"]
COVERAGES = ["sheer", "light", "medium", "full"]
FINISHES = ["matte", "satin", "dewy", "shimmer", "natural"]


def _region_amazon(name: str, region: str):
    return retailers_for(name, region)


# Curated seed per region so each shelf has local hero products.
_SEED = [
    # India
    {"id": "sg-sugar-matte-fdn", "name": "Dream Cover Matte Foundation", "brand": "SUGAR Cosmetics", "category": "foundation",
     "coverage": "medium", "finish": "matte", "price": 10, "image": "https://images.unsplash.com/photo-1631214540553-ff044a3ff1d4?w=600",
     "suits": ["oily", "combination", "acne_prone"], "regions": ["IN"],
     "ingredients": ["Water", "Cyclopentasiloxane", "PEG-10 Dimethicone", "Phenyl Trimethicone", "Titanium Dioxide"]},
    {"id": "nk-nykaa-skinshield", "name": "SkinShield Matte Foundation", "brand": "Nykaa Cosmetics", "category": "foundation",
     "coverage": "full", "finish": "matte", "price": 8, "image": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=600",
     "suits": ["oily", "combination"], "regions": ["IN"],
     "ingredients": ["Water", "Dimethicone", "Niacinamide", "Vitamin E", "Hyaluronic Acid"]},
    {"id": "sg-sugar-liptint", "name": "Smudge Me Not Liquid Lipstick", "brand": "SUGAR Cosmetics", "category": "lipstick",
     "coverage": "full", "finish": "matte", "price": 6, "image": "https://images.unsplash.com/photo-1586495777744-4413f21062fa?w=600",
     "suits": ["normal", "sensitive"], "regions": ["IN"],
     "ingredients": ["Isododecane", "Dimethicone", "Vitamin E", "Jojoba Oil"]},
    {"id": "plm-plum-concealer", "name": "No-Flakes Concealer Stick", "brand": "Plum", "category": "concealer",
     "coverage": "medium", "finish": "satin", "price": 7, "image": "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=600",
     "suits": ["dry", "normal", "sensitive"], "regions": ["IN"],
     "ingredients": ["Water", "Shea Butter", "Niacinamide", "Vitamin E"]},

    # UK
    {"id": "ct-charlotte-wonder", "name": "Wonder Glow Primer", "brand": "Charlotte Tilbury", "category": "primer",
     "coverage": "sheer", "finish": "dewy", "price": 46, "image": "https://images.unsplash.com/photo-1631214540553-ff044a3ff1d4?w=600",
     "suits": ["dry", "normal", "mature"], "regions": ["UK", "US", "AU"],
     "ingredients": ["Water", "Glycerin", "Mica", "Sodium Hyaluronate", "Vitamin E"]},
    {"id": "ct-magic-foundation", "name": "Magic Foundation", "brand": "Charlotte Tilbury", "category": "foundation",
     "coverage": "full", "finish": "satin", "price": 48, "image": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=600",
     "suits": ["dry", "normal", "mature", "combination"], "regions": ["UK", "US", "AU"],
     "ingredients": ["Water", "Dimethicone", "Hyaluronic Acid", "Vitamin C", "Niacinamide"]},
    {"id": "rimmel-stay-matte", "name": "Stay Matte Powder", "brand": "Rimmel", "category": "setting",
     "coverage": "light", "finish": "matte", "price": 5, "image": "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=600",
     "suits": ["oily", "combination"], "regions": ["UK", "DE", "AU", "US"],
     "ingredients": ["Talc", "Kaolin", "Zinc Stearate", "Silica"]},

    # Australia
    {"id": "mc-meccamax-prime", "name": "In the Zone Primer", "brand": "MECCA Max", "category": "primer",
     "coverage": "sheer", "finish": "natural", "price": 18, "image": "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=600",
     "suits": ["oily", "combination", "normal"], "regions": ["AU"],
     "ingredients": ["Water", "Dimethicone", "Niacinamide", "Hyaluronic Acid"]},
    {"id": "mc-meccamax-cheek", "name": "Cheek Pop Blush", "brand": "MECCA Max", "category": "blush",
     "coverage": "medium", "finish": "satin", "price": 15, "image": "https://images.unsplash.com/photo-1586495777744-4413f21062fa?w=600",
     "suits": ["normal", "dry"], "regions": ["AU"],
     "ingredients": ["Talc", "Mica", "Vitamin E", "Jojoba Oil"]},

    # Germany
    {"id": "cat-cosnova-fdn", "name": "SOFT MATT Natural Finish Foundation", "brand": "Catrice", "category": "foundation",
     "coverage": "medium", "finish": "matte", "price": 9, "image": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=600",
     "suits": ["oily", "combination", "normal"], "regions": ["DE", "UK"],
     "ingredients": ["Water", "Dimethicone", "Glycerin", "Vitamin E"]},
    {"id": "ess-essence-mascara", "name": "Lash Princess False Lash Mascara", "brand": "essence", "category": "mascara",
     "coverage": "full", "finish": "matte", "price": 5, "image": "https://images.unsplash.com/photo-1512496015851-a90fb38ba796?w=600",
     "suits": ["normal", "sensitive"], "regions": ["DE", "UK", "AU", "US"],
     "ingredients": ["Water", "Beeswax", "Carnauba Wax", "Panthenol"]},

    # US + global
    {"id": "fenty-profilter", "name": "Pro Filt'r Soft Matte Foundation", "brand": "Fenty Beauty", "category": "foundation",
     "coverage": "medium", "finish": "matte", "price": 40, "image": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=600",
     "suits": ["oily", "combination", "normal"], "regions": ["US", "UK", "AU", "CA"],
     "ingredients": ["Water", "Dimethicone", "Trimethylsiloxysilicate", "Hyaluronic Acid"]},
    {"id": "nars-radiant", "name": "Radiant Creamy Concealer", "brand": "NARS", "category": "concealer",
     "coverage": "medium", "finish": "dewy", "price": 32, "image": "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=600",
     "suits": ["dry", "normal", "mature"], "regions": ["US", "UK", "AU", "CA", "DE"],
     "ingredients": ["Water", "Cyclopentasiloxane", "Grape Seed Extract", "Vitamin E"]},
    {"id": "maybelline-fitme-fdn", "name": "Fit Me Matte + Poreless Foundation", "brand": "Maybelline", "category": "foundation",
     "coverage": "medium", "finish": "matte", "price": 9, "image": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=600",
     "suits": ["oily", "combination", "normal"], "regions": ["US", "IN", "UK", "AU", "DE", "CA"],
     "ingredients": ["Water", "Dimethicone", "Isododecane", "Nylon-12", "Silica"]},
    {"id": "mac-lipstick-ruby", "name": "Matte Lipstick in Ruby Woo", "brand": "MAC", "category": "lipstick",
     "coverage": "full", "finish": "matte", "price": 22, "image": "https://images.unsplash.com/photo-1586495777744-4413f21062fa?w=600",
     "suits": ["normal", "dry"], "regions": ["US", "UK", "AU", "CA", "DE"],
     "ingredients": ["Ricinus Communis", "Beeswax", "Vitamin E", "Jojoba Oil"]},
    {"id": "glossier-cloud-paint", "name": "Cloud Paint Gel Blush", "brand": "Glossier", "category": "blush",
     "coverage": "sheer", "finish": "dewy", "price": 20, "image": "https://images.unsplash.com/photo-1586495777744-4413f21062fa?w=600",
     "suits": ["dry", "normal", "sensitive"], "regions": ["US", "UK", "CA"],
     "ingredients": ["Water", "Glycerin", "Mica", "Panthenol"]},
    {"id": "elf-poreless", "name": "Poreless Putty Primer", "brand": "e.l.f.", "category": "primer",
     "coverage": "sheer", "finish": "satin", "price": 10, "image": "https://images.unsplash.com/photo-1631214540553-ff044a3ff1d4?w=600",
     "suits": ["oily", "combination", "normal"], "regions": ["US", "UK", "AU", "CA"],
     "ingredients": ["Dimethicone", "Silica", "Kaolin", "Vitamin E"]},
    {"id": "urban-decay-naked", "name": "Naked Honey Eyeshadow Palette", "brand": "Urban Decay", "category": "eyeshadow",
     "coverage": "full", "finish": "shimmer", "price": 54, "image": "https://images.unsplash.com/photo-1512496015851-a90fb38ba796?w=600",
     "suits": ["normal", "dry"], "regions": ["US", "UK", "AU", "CA", "DE"],
     "ingredients": ["Talc", "Mica", "Vitamin E", "Jojoba Oil"]},
]


def _skin_safety(ings: list[str]) -> dict:
    joined = " ".join(ings).lower()
    return {
        "pregnancy_safe": "retinol" not in joined and "salicylic acid" not in joined,
        "fragrance_free": "fragrance" not in joined and "parfum" not in joined,
        "non_comedogenic": "coconut oil" not in joined and "isopropyl myristate" not in joined,
    }


def _enrich(p: dict, region: str) -> dict:
    meta = region_meta(region)
    sku = f"{p['brand']} {p['name']}"
    return {
        **p,
        "price_local": convert_price(p["price"], region),
        "currency": meta["currency"],
        "currency_symbol": meta["currency_symbol"],
        "retailers": _region_amazon(sku, region),
        "safety_flags": _skin_safety(p.get("ingredients", [])),
    }


def _fetch_live(category: str, limit: int = 10) -> list[dict]:
    try:
        r = requests.get(MAKEUP_API, params={"product_type": category}, timeout=6)
        if r.status_code != 200:
            return []
        rows = r.json()
    except Exception:
        logger.exception("Makeup API fetch failed")
        return []
    out = []
    for row in rows[:limit]:
        if not row.get("name") or not row.get("brand") or not row.get("image_link"):
            continue
        out.append({
            "id": f"mk-{row.get('id')}",
            "source": "makeup_api",
            "name": row["name"].strip()[:60],
            "brand": (row["brand"] or "").strip().title(),
            "category": category,
            "coverage": "medium",
            "finish": "satin",
            "price": int(float(row.get("price") or 15)),
            "image": row["image_link"],
            "ingredients": [],
            "suits": [],
            "regions": ["US", "UK", "CA"],
        })
    return out


def filter_beauty(region: str = "US", category: str | None = None, coverage: str | None = None,
                   finish: str | None = None, skin_type: str | None = None) -> list[dict]:
    region = normalize_region(region)
    pool = list(_SEED)
    if category:
        pool += _fetch_live(category, limit=10)
    pool = [p for p in pool if region in p.get("regions", [])]
    if category:
        pool = [p for p in pool if p["category"] == category]
    if coverage:
        pool = [p for p in pool if p.get("coverage") == coverage]
    if finish:
        pool = [p for p in pool if p.get("finish") == finish]
    if skin_type:
        # Smart-match: rank products with user's skin type in suits first.
        pool.sort(key=lambda p: (0 if skin_type in p.get("suits", []) else 1, p["price"]))
    return [_enrich(p, region) for p in pool]


def find_beauty_by_id(product_id: str, region: str = "US") -> dict | None:
    region = normalize_region(region)
    base = next((p for p in _SEED if p["id"] == product_id), None)
    return _enrich(base, region) if base else None
