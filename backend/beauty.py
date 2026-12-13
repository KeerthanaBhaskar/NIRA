"""Beauty shelf — skincare-enhanced complexion, tinted SPF and treatment
colour. Curated for skin benefit, then overlaid with live Open Beauty
Facts packshots + ingredients (see live_catalog.py). Stockists are only
retailers that genuinely carry each brand in the user's region.
"""

from __future__ import annotations

from regions import region_available, normalize_region, convert_price, region_meta, stockists_for, review_sources_for
from live_catalog import apply_live

CATEGORIES = ["skin_tint", "tinted_spf", "cheek", "powder", "lip_treatment"]

ALL = ["US", "CA", "IN", "UK", "AU", "DE"]
WEST = ["US", "CA", "UK", "AU"]

_SEED = [
    # --- Skin tints ---
    {"id": "bt-ilia-super-serum", "name": "Super Serum Skin Tint SPF 40", "brand": "ILIA", "category": "skin_tint",
     "coverage": "sheer", "finish": "dewy", "price": 48, "regions": WEST,
     "suits": ["dry", "normal", "combination", "sensitive"], "targets": ["dullness", "dehydration", "sun_damage"],
     "key_ingredients": ["Niacinamide", "Squalane", "Hyaluronic Acid", "Zinc Oxide"],
     "ingredients": ["Zinc Oxide", "Water", "Squalane", "Niacinamide", "Sodium Hyaluronate", "Glycerin"],
     "skin_benefit": "Mineral SPF 40 with niacinamide — a serum, sunscreen and sheer tint in one step."},
    {"id": "bt-nars-pure-radiant", "name": "Pure Radiant Tinted Moisturizer", "brand": "NARS", "category": "skin_tint",
     "coverage": "light", "finish": "satin", "price": 46, "regions": ALL,
     "suits": ["normal", "combination", "dry"], "targets": ["dullness", "texture"],
     "key_ingredients": ["Zinc Oxide", "Raspberry Extract", "Vitamin C"],
     "ingredients": ["Zinc Oxide", "Water", "Glycerin", "Rubus Idaeus Extract", "Ascorbyl Glucoside"],
     "skin_benefit": "Broad-spectrum mineral cover with antioxidants that evens tone without a mask."},
    {"id": "bt-laura-mercier-tinted", "name": "Tinted Moisturizer Natural Skin Perfector SPF 30", "brand": "Laura Mercier", "category": "skin_tint",
     "coverage": "light", "finish": "natural", "price": 49, "regions": ALL,
     "suits": ["dry", "normal", "mature"], "targets": ["dryness", "wrinkles"],
     "key_ingredients": ["Hyaluronic Acid", "Vitamin E", "Zinc Oxide"],
     "ingredients": ["Water", "Zinc Oxide", "Glycerin", "Sodium Hyaluronate", "Tocopherol"],
     "skin_benefit": "Hydrating, 12-hour tint that blurs without settling into lines."},
    {"id": "bt-elf-halo-glow", "name": "Halo Glow Liquid Filter", "brand": "e.l.f.", "category": "skin_tint",
     "coverage": "sheer", "finish": "dewy", "price": 14, "regions": ["US", "CA", "UK", "AU", "IN"],
     "suits": ["dry", "normal", "combination"], "targets": ["dullness"],
     "key_ingredients": ["Hyaluronic Acid", "Squalane"],
     "ingredients": ["Water", "Glycerin", "Squalane", "Sodium Hyaluronate", "Mica"],
     "skin_benefit": "Budget glow booster with hyaluronic acid — wear alone or under SPF."},
    {"id": "bt-lakme-cc", "name": "9 to 5 Complexion Care CC Cream SPF 30", "brand": "Lakmé", "category": "skin_tint",
     "coverage": "light", "finish": "natural", "price": 4, "regions": ["IN"],
     "suits": ["normal", "combination", "oily"], "targets": ["dullness", "sun_damage"],
     "key_ingredients": ["Niacinamide", "SPF 30"],
     "ingredients": ["Water", "Ethylhexyl Methoxycinnamate", "Niacinamide", "Glycerin"],
     "skin_benefit": "Light, humidity-friendly cover with SPF built for Indian summers."},
    {"id": "bt-maybelline-fitme-tint", "name": "Fit Me Fresh Tint SPF 50", "brand": "Maybelline", "category": "skin_tint",
     "coverage": "sheer", "finish": "natural", "price": 10, "regions": ALL,
     "suits": ["oily", "combination", "normal"], "targets": ["oiliness", "sun_damage"],
     "key_ingredients": ["Vitamin C", "SPF 50"],
     "ingredients": ["Water", "Homosalate", "Ascorbyl Glucoside", "Glycerin"],
     "skin_benefit": "Drugstore tint with high SPF and vitamin C for a fresh, breathable finish."},

    # --- Tinted SPF ---
    {"id": "bt-eucerin-oil-control-tinted", "name": "Sun Oil Control Tinted SPF 50+", "brand": "Eucerin", "category": "tinted_spf",
     "coverage": "light", "finish": "natural", "price": 22, "regions": ["UK", "DE", "AU", "CA"],
     "suits": ["oily", "combination", "acne_prone"], "targets": ["oiliness", "acne", "sun_damage"],
     "key_ingredients": ["Licochalcone A", "Carnitine"],
     "ingredients": ["Aqua", "Alcohol Denat.", "Silica", "Glycyrrhiza Inflata Root Extract", "Carnitine", "Iron Oxides"],
     "skin_benefit": "Dry-touch tinted SPF 50+ that keeps oily, blemish-prone skin matte for hours."},
    {"id": "bt-elta-tinted", "name": "UV Clear Tinted Broad-Spectrum SPF 46", "brand": "EltaMD", "category": "tinted_spf",
     "coverage": "sheer", "finish": "natural", "price": 41, "regions": ["US", "CA"],
     "suits": ["oily", "combination", "sensitive", "acne_prone"], "targets": ["acne", "redness", "sun_damage"],
     "key_ingredients": ["Zinc Oxide", "Niacinamide", "Hyaluronic Acid"],
     "ingredients": ["Zinc Oxide", "Octinoxate", "Niacinamide", "Sodium Hyaluronate", "Tocopheryl Acetate"],
     "skin_benefit": "Dermatologist favourite for breakout- and redness-prone skin, with a tint that evens tone."},
    {"id": "bt-lrp-anthelios-tinted", "name": "Anthelios Mineral Tinted Sunscreen SPF 50", "brand": "La Roche-Posay", "category": "tinted_spf",
     "coverage": "light", "finish": "natural", "price": 37, "regions": ALL,
     "suits": ["sensitive", "normal", "combination", "dry"], "targets": ["redness", "sun_damage"],
     "key_ingredients": ["Titanium Dioxide", "Thermal Spring Water"],
     "ingredients": ["Titanium Dioxide", "Water", "Glycerin", "Iron Oxides", "Thermal Spring Water"],
     "skin_benefit": "100% mineral filters plus iron oxides that also guard against visible light."},
    {"id": "bt-supergoop-glowscreen", "name": "Glowscreen SPF 40", "brand": "Supergoop!", "category": "tinted_spf",
     "coverage": "sheer", "finish": "dewy", "price": 38, "regions": WEST,
     "suits": ["dry", "normal", "combination"], "targets": ["dullness", "dehydration", "sun_damage"],
     "key_ingredients": ["Hyaluronic Acid", "Niacinamide", "Vitamin B5"],
     "ingredients": ["Water", "Avobenzone", "Homosalate", "Sodium Hyaluronate", "Niacinamide", "Panthenol"],
     "skin_benefit": "Pearl-tinted primer-sunscreen that hydrates and gives a soft glow."},
    {"id": "bt-ultra-violette-supreme", "name": "Supreme Screen SPF 50+ Hydrating Facial Skinscreen", "brand": "Ultra Violette", "category": "tinted_spf",
     "coverage": "sheer", "finish": "dewy", "price": 34, "regions": ["AU", "UK", "US"],
     "suits": ["dry", "normal"], "targets": ["dryness", "sun_damage"],
     "key_ingredients": ["Hyaluronic Acid", "Sugarcane Extract"],
     "ingredients": ["Water", "Homosalate", "Glycerin", "Sodium Hyaluronate"],
     "skin_benefit": "Australian-made SPF 50+ that layers like a moisturizer under or instead of base."},


    # --- Cheek ---
    {"id": "bt-glossier-cloud-paint", "name": "Cloud Paint", "brand": "Glossier", "category": "cheek",
     "coverage": "sheer", "finish": "dewy", "price": 22, "regions": ["US", "CA", "UK"],
     "suits": ["dry", "normal", "sensitive"], "targets": ["dullness"],
     "key_ingredients": ["Glycerin", "Panthenol"],
     "ingredients": ["Water", "Glycerin", "Panthenol", "Mica"],
     "skin_benefit": "Gel-cream blush that melts in — no powder to cling to dry patches."},

    {"id": "bt-rhode-pocket-blush", "name": "Pocket Blush", "brand": "rhode", "category": "cheek",
     "coverage": "sheer", "finish": "dewy", "price": 24, "regions": ["US", "CA", "UK", "AU"],
     "suits": ["dry", "normal", "combination", "sensitive"], "targets": ["dullness", "dehydration"],
     "key_ingredients": ["Peptides", "Shea Butter", "Hyaluronic Acid"],
     "ingredients": ["Diisostearyl Malate", "Shea Butter", "Palmitoyl Tripeptide-1", "Sodium Hyaluronate"],
     "skin_benefit": "Peptide-infused cream blush that hydrates while it adds a sheer flush."},
    {"id": "bt-ilia-multi-stick", "name": "Multi-Stick", "brand": "ILIA", "category": "cheek",
     "coverage": "sheer", "finish": "satin", "price": 36, "regions": WEST,
     "suits": ["dry", "normal", "sensitive"], "targets": ["dryness"],
     "key_ingredients": ["Mango Butter", "Cocoa Seed Butter", "Vitamin E"],
     "ingredients": ["Mangifera Indica Seed Butter", "Theobroma Cacao Seed Butter", "Tocopherol"],
     "skin_benefit": "Nourishing butter balm tint for cheeks and lips — no powder, no drying."},
    {"id": "bt-tower28-beachplease", "name": "BeachPlease Lip + Cheek Cream Blush", "brand": "Tower 28", "category": "cheek",
     "coverage": "sheer", "finish": "dewy", "price": 20, "regions": ["US", "CA", "UK", "AU"],
     "suits": ["sensitive", "dry", "normal", "combination"], "targets": ["redness"],
     "key_ingredients": ["Shea Butter", "Jojoba Oil"],
     "ingredients": ["Shea Butter", "Simmondsia Chinensis Seed Oil", "Tocopherol"],
     "skin_benefit": "Made for sensitive and eczema-prone skin — a soothing, sheer balm tint."},
    {"id": "bt-elf-putty-blush", "name": "Putty Blush", "brand": "e.l.f.", "category": "cheek",
     "coverage": "sheer", "finish": "satin", "price": 7, "regions": ["IN", "US", "CA", "UK", "AU"],
     "suits": ["dry", "normal", "combination"], "targets": ["dullness"],
     "key_ingredients": ["Argan Oil", "Vitamin E"],
     "ingredients": ["Dimethicone", "Argania Spinosa Kernel Oil", "Tocopheryl Acetate", "Mica"],
     "skin_benefit": "Whipped putty blush with argan oil and vitamin E that melts into a sheer, skin-like flush."},
    {"id": "bt-kay-beauty-cheek-tint", "name": "Hydrating Blush Cheek Tint", "brand": "Kay Beauty", "category": "cheek",
     "coverage": "sheer", "finish": "dewy", "price": 10, "regions": ["IN"],
     "suits": ["dry", "normal", "combination"], "targets": ["dullness", "dehydration"],
     "key_ingredients": ["Hyaluronic Acid", "Vitamin E"],
     "ingredients": ["Water", "Glycerin", "Sodium Hyaluronate", "Tocopherol"],
     "skin_benefit": "Lightweight hydrating tint made for Indian skin tones and humid days."},

    # --- Skincare powder ---
    {"id": "bt-elf-halo-powder", "name": "Halo Glow Setting Powder", "brand": "e.l.f.", "category": "powder",
     "coverage": "sheer", "finish": "natural", "price": 9, "regions": ["IN", "US", "CA", "UK", "AU"],
     "suits": ["oily", "combination", "normal"], "targets": ["oiliness", "large_pores"],
     "key_ingredients": ["Hyaluronic Acid", "Squalane"],
     "ingredients": ["Silica", "Mica", "Sodium Hyaluronate", "Squalane"],
     "skin_benefit": "Talc-free blurring powder with hyaluronic acid so it softens shine without drying."},
    {"id": "bt-supergoop-resetting", "name": "(Re)setting 100% Mineral Powder SPF 35", "brand": "Supergoop!", "category": "powder",
     "coverage": "sheer", "finish": "natural", "price": 34, "regions": WEST,
     "suits": ["oily", "combination", "normal", "sensitive"], "targets": ["oiliness", "sun_damage"],
     "key_ingredients": ["Zinc Oxide", "Sunflower Extract"],
     "ingredients": ["Zinc Oxide", "Mica", "Silica", "Helianthus Annuus Seed Extract"],
     "skin_benefit": "Translucent mineral SPF you can dust over makeup to reapply sun protection midday."},
    {"id": "bt-colorescience-brush-on", "name": "Sunforgettable Total Protection Brush-On Shield SPF 50", "brand": "Colorescience", "category": "powder",
     "coverage": "sheer", "finish": "natural", "price": 69, "regions": ["US", "CA"],
     "suits": ["sensitive", "oily", "combination", "normal"], "targets": ["sun_damage", "redness"],
     "key_ingredients": ["Zinc Oxide", "Titanium Dioxide", "Iron Oxides"],
     "ingredients": ["Zinc Oxide", "Titanium Dioxide", "Iron Oxides", "Mica"],
     "skin_benefit": "Dermatologist-loved mineral SPF 50 powder with a hint of tint."},
    {"id": "bt-ilia-soft-focus", "name": "Soft Focus Finishing Powder", "brand": "ILIA", "category": "powder",
     "coverage": "sheer", "finish": "natural", "price": 34, "regions": WEST,
     "suits": ["oily", "combination", "normal"], "targets": ["oiliness", "large_pores"],
     "key_ingredients": ["Bamboo Silica", "Lotus Flower Extract"],
     "ingredients": ["Silica", "Nelumbo Nucifera Flower Extract", "Squalane"],
     "skin_benefit": "Blurs pores and shine with a skin-caring, talc-free formula."},

    # --- Lip treatment ---
    {"id": "bt-laneige-lip-mask", "name": "Lip Sleeping Mask", "brand": "Laneige", "category": "lip_treatment",
     "coverage": "sheer", "finish": "dewy", "price": 24, "regions": ALL,
     "suits": ["dry", "normal", "sensitive", "oily", "combination"], "targets": ["dryness"],
     "key_ingredients": ["Murumuru Butter", "Shea Butter", "Vitamin C"],
     "ingredients": ["Diisostearyl Malate", "Hydrogenated Polyisobutene", "Shea Butter", "Murumuru Seed Butter", "Ascorbic Acid"],
     "skin_benefit": "Overnight balm that repairs cracked lips — tinted shades double as day colour."},
    {"id": "bt-rhode-peptide-lip", "name": "Peptide Lip Treatment", "brand": "rhode", "category": "lip_treatment",
     "coverage": "sheer", "finish": "dewy", "price": 20, "regions": ["US", "CA", "UK", "AU"],
     "suits": ["dry", "normal", "sensitive", "oily", "combination"], "targets": ["dryness"],
     "key_ingredients": ["Peptides", "Shea Butter", "Cupuaçu Butter"],
     "ingredients": ["Diisostearyl Malate", "Shea Butter", "Theobroma Grandiflorum Seed Butter", "Palmitoyl Tripeptide-1"],
     "skin_benefit": "Peptide-rich gloss-balm that plumps and smooths lip lines."},
    {"id": "bt-summer-fridays-lip", "name": "Lip Butter Balm", "brand": "Summer Fridays", "category": "lip_treatment",
     "coverage": "sheer", "finish": "satin", "price": 24, "regions": WEST,
     "suits": ["dry", "normal", "sensitive"], "targets": ["dryness"],
     "key_ingredients": ["Shea Butter", "Murumuru Butter"],
     "ingredients": ["Hydrogenated Polyisobutene", "Shea Butter", "Murumuru Seed Butter", "Vanilla Extract"],
     "skin_benefit": "Cushiony vegan balm with a sheer wash of tint."},


]


def _skin_safety(ings: list[str]) -> dict:
    joined = " ".join(ings).lower()
    return {
        "pregnancy_safe": "retinol" not in joined and "salicylic acid" not in joined,
        "fragrance_free": "fragrance" not in joined and "parfum" not in joined,
        "alcohol_free": "alcohol denat" not in joined,
    }


def all_seed() -> list[dict]:
    return _SEED


def _enrich(p: dict, region: str) -> dict:
    meta = region_meta(region)
    live = apply_live(p)
    stockists = stockists_for(p["brand"], p["name"], region)
    return {
        **live,
        "step": p["category"],
        "why_it_fits": p["skin_benefit"],
        "price_local": convert_price(p["price"], region),
        "currency": meta["currency"],
        "currency_symbol": meta["currency_symbol"],
        "retailers": stockists,
        "review_sources": review_sources_for(p["brand"], p["name"], region, stockists),
        "safety_flags": _skin_safety(live.get("ingredients", [])),
    }


def filter_beauty(region: str = "US", category: str | None = None, coverage: str | None = None,
                   finish: str | None = None, skin_type: str | None = None,
                   concerns: list[str] | None = None) -> list[dict]:
    region = normalize_region(region)
    pool = [p for p in _SEED if region_available(p["regions"], region)]
    if category:
        pool = [p for p in pool if p["category"] == category]
    if coverage:
        pool = [p for p in pool if p.get("coverage") == coverage]
    if finish:
        pool = [p for p in pool if p.get("finish") == finish]
    if skin_type:
        wants = set(concerns or [])
        pool = [p for p in pool if skin_type in p["suits"]] or pool
        pool.sort(key=lambda p: (-len(wants & set(p["targets"])), p["price"]))
    return [e for e in (_enrich(p, region) for p in pool) if e["retailers"]]


def categories_in(region: str) -> list[str]:
    region = normalize_region(region)
    present = {p["category"] for p in _SEED if region_available(p["regions"], region)}
    return [c for c in CATEGORIES if c in present]


def find_beauty_by_id(product_id: str, region: str = "US") -> dict | None:
    region = normalize_region(region)
    base = next((p for p in _SEED if p["id"] == product_id), None)
    return _enrich(base, region) if base else None
