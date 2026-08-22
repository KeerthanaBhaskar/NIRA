"""Curated skincare product catalog across drugstore / mid / luxury tiers.
Ingredients listed so users know what they're applying. Each product
also carries retailer_links for affiliate revenue."""

import os
import re

from regions import retailers_for, normalize_region, convert_price, region_meta

# --- Ingredient safety helpers ---
PREGNANCY_UNSAFE = {
    "retinol", "retinal", "retinaldehyde", "tretinoin", "adapalene",
    "salicylic acid", "hydroquinone", "arbutin", "kojic acid",
    "benzoyl peroxide", "tazarotene",
}
FRAGRANCE_TERMS = {"fragrance", "parfum", "perfume", "aroma", "essential oil"}
# Drying alcohol tokens matched at word boundaries. "ethanol" alone
# also appears inside "phenoxyethanol" so we require exact standalone hits.
ALCOHOL_DRYING = {"alcohol denat", "sd alcohol", "isopropyl alcohol", "ethanol", "denatured alcohol"}


def _contains_term(text_list, term):
    pattern = r"\b" + re.escape(term) + r"\b"
    return any(re.search(pattern, t) for t in text_list)


def _safety_flags(ings: list[str]) -> dict:
    lowered = [i.lower() for i in ings]
    pregnancy_safe = not any(_contains_term(lowered, bad) for bad in PREGNANCY_UNSAFE)
    fragrance_free = not any(_contains_term(lowered, term) for term in FRAGRANCE_TERMS)
    alcohol_free = not any(_contains_term(lowered, a) for a in ALCOHOL_DRYING)
    return {
        "pregnancy_safe": pregnancy_safe,
        "fragrance_free": fragrance_free,
        "alcohol_free": alcohol_free,
    }


def _retailers(sku: str, region: str = "US") -> list[dict]:
    """Region-aware retailer links. See regions.py."""
    return retailers_for(sku, region)


_RAW_PRODUCTS = [
    # ============= CLEANSERS =============
    {
        "id": "cln-cerave-hydrating",
        "name": "Hydrating Facial Cleanser",
        "brand": "CeraVe",
        "step": "cleanser",
        "tier": "drugstore",
        "price": 15,
        "time_of_day": ["am", "pm"],
        "suits": ["dry", "normal", "sensitive"],
        "targets": ["dryness", "sensitivity"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "A non-foaming, fragrance-free cleanser that respects the skin barrier while gently removing impurities.",
        "key_ingredients": ["Ceramides", "Hyaluronic Acid", "Glycerin"],
        "ingredients": [
            "Purified Water", "Glycerin", "Behentrimonium Methosulfate", "Cetearyl Alcohol",
            "Ceramide NP", "Ceramide AP", "Ceramide EOP", "Hyaluronic Acid", "Cholesterol",
            "Phenoxyethanol", "Disodium EDTA", "Sodium Hydroxide"
        ],
    },
    {
        "id": "cln-cetaphil-gentle",
        "name": "Gentle Skin Cleanser",
        "brand": "Cetaphil",
        "step": "cleanser",
        "tier": "drugstore",
        "price": 12,
        "time_of_day": ["am", "pm"],
        "suits": ["sensitive", "dry", "normal"],
        "targets": ["sensitivity", "redness"],
        "image": "https://images.unsplash.com/photo-1748543668676-ea8241cb3886?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "A soap-free formula that cleanses without stripping the skin — ideal for reactive complexions.",
        "key_ingredients": ["Niacinamide", "Panthenol", "Glycerin"],
        "ingredients": [
            "Water", "Cetyl Alcohol", "Propylene Glycol", "Sodium Lauryl Sulfate",
            "Stearyl Alcohol", "Methylparaben", "Propylparaben", "Butylparaben"
        ],
    },
    {
        "id": "cln-fresh-soy",
        "name": "Soy Face Cleanser",
        "brand": "Fresh",
        "step": "cleanser",
        "tier": "mid",
        "price": 42,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "combination", "dry"],
        "targets": ["dullness", "dryness"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "A cult-favorite pH-balanced gel that removes makeup and impurities without over-drying.",
        "key_ingredients": ["Soy Amino Acids", "Cucumber Extract", "Rosewater"],
        "ingredients": [
            "Water", "Sodium Cocoyl Isethionate", "Glycerin", "Cucumber Fruit Extract",
            "Soy Protein", "Rose Flower Water", "Borage Seed Oil", "Panthenol"
        ],
    },
    {
        "id": "cln-tatcha-rice",
        "name": "The Rice Wash",
        "brand": "Tatcha",
        "step": "cleanser",
        "tier": "luxury",
        "price": 38,
        "time_of_day": ["am", "pm"],
        "suits": ["dry", "normal", "sensitive"],
        "targets": ["dullness", "dryness"],
        "image": "https://images.unsplash.com/photo-1599847987657-881f11b92a75?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "A creamy rice-based cleanser that softens skin while it cleanses — inspired by Japanese ritual.",
        "key_ingredients": ["Japanese Rice", "Hyaluronic Acid", "Algae"],
        "ingredients": [
            "Water", "Glycerin", "Oryza Sativa (Rice) Extract", "Sodium Cocoyl Glycinate",
            "Algae Extract", "Green Tea Leaf Extract", "Hyaluronic Acid", "Squalane"
        ],
    },

    # ============= TONERS =============
    {
        "id": "ton-thayers-witch",
        "name": "Rose Petal Witch Hazel Toner",
        "brand": "Thayers",
        "step": "toner",
        "tier": "drugstore",
        "price": 11,
        "time_of_day": ["am", "pm"],
        "suits": ["oily", "combination", "normal"],
        "targets": ["oiliness", "large_pores"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "Alcohol-free astringent that balances oil while soothing with rose water.",
        "key_ingredients": ["Witch Hazel", "Rose Water", "Aloe Vera"],
        "ingredients": [
            "Purified Water", "Witch Hazel Extract", "Aloe Barbadensis Leaf Juice",
            "Rose Flower Water", "Glycerin", "Citric Acid"
        ],
    },
    {
        "id": "ton-paula-bha",
        "name": "Skin Perfecting 2% BHA Liquid Exfoliant",
        "brand": "Paula's Choice",
        "step": "toner",
        "tier": "mid",
        "price": 34,
        "time_of_day": ["pm"],
        "suits": ["oily", "combination", "acne_prone"],
        "targets": ["acne", "blackheads", "large_pores"],
        "image": "https://images.unsplash.com/photo-1748543668676-ea8241cb3886?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "Cult 2% salicylic acid exfoliant that unclogs pores and smooths texture — the gold standard.",
        "key_ingredients": ["Salicylic Acid 2%", "Green Tea Extract"],
        "ingredients": [
            "Water", "Methylpropanediol", "Butylene Glycol", "Salicylic Acid",
            "Polysorbate 20", "Camellia Sinensis Leaf Extract", "Sodium Hydroxide", "Tetrasodium EDTA"
        ],
    },
    {
        "id": "ton-sunday-riley-clean",
        "name": "Ceramic Slip Cleanser + Toner Combo",
        "brand": "Sunday Riley",
        "step": "toner",
        "tier": "luxury",
        "price": 45,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "combination"],
        "targets": ["dullness", "texture"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "A luxurious toner that resurfaces skin gently with fruit acids for radiant results.",
        "key_ingredients": ["Lactic Acid", "Licorice Extract", "White Tea"],
        "ingredients": [
            "Water", "Lactic Acid", "Glycerin", "Licorice Root Extract",
            "White Tea Extract", "Panthenol", "Sodium Hyaluronate"
        ],
    },

    # ============= SERUMS =============
    {
        "id": "srm-ordinary-niacinamide",
        "name": "Niacinamide 10% + Zinc 1%",
        "brand": "The Ordinary",
        "step": "serum",
        "tier": "drugstore",
        "price": 7,
        "time_of_day": ["am", "pm"],
        "suits": ["oily", "combination", "acne_prone"],
        "targets": ["oiliness", "acne", "large_pores", "hyperpigmentation"],
        "image": "https://images.unsplash.com/photo-1748543668676-ea8241cb3886?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "High-strength niacinamide + zinc — reduces sebum, evens tone, and refines pores.",
        "key_ingredients": ["Niacinamide 10%", "Zinc PCA 1%"],
        "ingredients": [
            "Water", "Niacinamide", "Pentylene Glycol", "Zinc PCA",
            "Dimethyl Isosorbide", "Tamarindus Indica Seed Gum", "Xanthan Gum",
            "Sodium Hyaluronate", "Phenoxyethanol"
        ],
    },
    {
        "id": "srm-good-molecules-vc",
        "name": "Discoloration Correcting Serum",
        "brand": "Good Molecules",
        "step": "serum",
        "tier": "drugstore",
        "price": 12,
        "time_of_day": ["am"],
        "suits": ["normal", "combination", "dry"],
        "targets": ["hyperpigmentation", "dullness", "dark_spots"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "Tranexamic + niacinamide combo that fades stubborn dark spots at an entry price.",
        "key_ingredients": ["Tranexamic Acid", "Niacinamide"],
        "ingredients": [
            "Water", "Butylene Glycol", "Tranexamic Acid", "Niacinamide",
            "Sodium Hyaluronate", "Panthenol", "Allantoin", "Phenoxyethanol"
        ],
    },
    {
        "id": "srm-skinceuticals-ce",
        "name": "C E Ferulic Antioxidant Serum",
        "brand": "SkinCeuticals",
        "step": "serum",
        "tier": "luxury",
        "price": 182,
        "time_of_day": ["am"],
        "suits": ["normal", "dry", "combination", "mature"],
        "targets": ["dullness", "wrinkles", "hyperpigmentation", "sun_damage"],
        "image": "https://images.unsplash.com/photo-1599847987657-881f11b92a75?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "The gold-standard antioxidant serum — neutralizes free radicals and brightens.",
        "key_ingredients": ["L-Ascorbic Acid 15%", "Vitamin E", "Ferulic Acid"],
        "ingredients": [
            "Water", "Ethoxydiglycol", "L-Ascorbic Acid", "Propylene Glycol",
            "Glycerin", "Laureth-23", "Alpha-Tocopherol", "Phenoxyethanol",
            "Ferulic Acid", "Panthenol", "Sodium Hyaluronate"
        ],
    },
    {
        "id": "srm-drunk-elephant-tlc",
        "name": "T.L.C. Framboos Glycolic Night Serum",
        "brand": "Drunk Elephant",
        "step": "serum",
        "tier": "luxury",
        "price": 90,
        "time_of_day": ["pm"],
        "suits": ["normal", "combination", "oily"],
        "targets": ["texture", "large_pores", "dullness"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "A punchy AHA/BHA night serum that resurfaces and refines while you sleep.",
        "key_ingredients": ["Glycolic Acid", "Salicylic Acid", "Raspberry Extract"],
        "ingredients": [
            "Water", "Glycolic Acid", "Sodium Hydroxide", "Butylene Glycol",
            "Raspberry Fruit Extract", "Salicylic Acid", "Lactic Acid",
            "Tartaric Acid", "Citric Acid", "Allantoin"
        ],
    },

    # ============= MOISTURIZERS =============
    {
        "id": "moi-cerave-pm",
        "name": "PM Facial Moisturizing Lotion",
        "brand": "CeraVe",
        "step": "moisturizer",
        "tier": "drugstore",
        "price": 17,
        "time_of_day": ["pm"],
        "suits": ["dry", "normal", "sensitive", "combination"],
        "targets": ["dryness", "sensitivity"],
        "image": "https://images.unsplash.com/photo-1748543668676-ea8241cb3886?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "Lightweight barrier-repairing lotion with niacinamide — a pharmacist favorite.",
        "key_ingredients": ["Ceramides", "Niacinamide", "Hyaluronic Acid"],
        "ingredients": [
            "Water", "Glycerin", "Caprylic/Capric Triglyceride", "Niacinamide",
            "Ceramide NP", "Ceramide AP", "Ceramide EOP", "Hyaluronic Acid",
            "Cholesterol", "Phytosphingosine", "Tocopherol"
        ],
    },
    {
        "id": "moi-neutrogena-hydro",
        "name": "Hydro Boost Water Gel",
        "brand": "Neutrogena",
        "step": "moisturizer",
        "tier": "drugstore",
        "price": 20,
        "time_of_day": ["am", "pm"],
        "suits": ["oily", "combination", "normal"],
        "targets": ["dehydration", "oiliness"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "A weightless gel-cream that quenches skin without any greasy residue.",
        "key_ingredients": ["Hyaluronic Acid", "Glycerin", "Trehalose"],
        "ingredients": [
            "Water", "Dimethicone", "Glycerin", "Dimethicone/Vinyl Dimethicone Crosspolymer",
            "Cetearyl Olivate", "Sorbitan Olivate", "Sodium Hyaluronate", "Trehalose"
        ],
    },
    {
        "id": "moi-kiehls-ultra",
        "name": "Ultra Facial Cream",
        "brand": "Kiehl's",
        "step": "moisturizer",
        "tier": "mid",
        "price": 34,
        "time_of_day": ["am", "pm"],
        "suits": ["dry", "normal", "combination"],
        "targets": ["dryness", "dehydration"],
        "image": "https://images.unsplash.com/photo-1599847987657-881f11b92a75?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "A 24-hour hydrator that keeps skin soft and comfortable in any climate.",
        "key_ingredients": ["Squalane", "Glacial Glycoprotein"],
        "ingredients": [
            "Water", "Cyclohexasiloxane", "Glycerin", "Squalane", "Bis-PEG-18 Methyl Ether Dimethyl Silane",
            "Cetyl Alcohol", "Sucrose Stearate", "Antarcticine (Glacial Glycoprotein)"
        ],
    },
    {
        "id": "moi-lamer-creme",
        "name": "Crème de la Mer",
        "brand": "La Mer",
        "step": "moisturizer",
        "tier": "luxury",
        "price": 210,
        "time_of_day": ["am", "pm"],
        "suits": ["dry", "mature", "normal"],
        "targets": ["dryness", "wrinkles", "dullness"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "The legendary Miracle Broth cream that soothes, softens and restores radiance.",
        "key_ingredients": ["Miracle Broth", "Sea Kelp", "Vitamin E"],
        "ingredients": [
            "Algae (Seaweed) Extract", "Mineral Oil", "Petrolatum", "Glycerin",
            "Isohexadecane", "Citrus Aurantifolia (Lime) Extract", "Tocopheryl Succinate",
            "Niacin", "Beta-Carotene", "Decyl Oleate"
        ],
    },

    # ============= SUNSCREENS (AM) =============
    {
        "id": "spf-elta-uv-clear",
        "name": "UV Clear Broad-Spectrum SPF 46",
        "brand": "EltaMD",
        "step": "sunscreen",
        "tier": "mid",
        "price": 41,
        "time_of_day": ["am"],
        "suits": ["oily", "combination", "acne_prone", "sensitive"],
        "targets": ["sun_protection", "acne", "redness"],
        "image": "https://images.unsplash.com/photo-1748543668676-ea8241cb3886?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "A dermatologist-loved SPF that includes niacinamide for calm, blemish-prone skin.",
        "key_ingredients": ["Zinc Oxide", "Niacinamide", "Octinoxate"],
        "ingredients": [
            "Zinc Oxide 9%", "Octinoxate 7.5%", "Water", "Cyclopentasiloxane",
            "Niacinamide", "Sodium Hyaluronate", "Tocopheryl Acetate", "Lactic Acid"
        ],
    },
    {
        "id": "spf-laroche-anthelios",
        "name": "Anthelios Mineral SPF 50",
        "brand": "La Roche-Posay",
        "step": "sunscreen",
        "tier": "drugstore",
        "price": 34,
        "time_of_day": ["am"],
        "suits": ["sensitive", "dry", "normal"],
        "targets": ["sun_protection", "sensitivity"],
        "image": "https://images.pexels.com/photos/16378451/pexels-photo-16378451.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
        "why_it_fits": "100% mineral SPF that's gentle on reactive skin and layers cleanly under makeup.",
        "key_ingredients": ["Titanium Dioxide", "Zinc Oxide", "Antioxidants"],
        "ingredients": [
            "Titanium Dioxide 5%", "Zinc Oxide 5%", "Water", "Silica",
            "Dimethicone", "Isohexadecane", "Cetyl PEG/PPG-10/1 Dimethicone", "Tocopherol"
        ],
    },
    {
        "id": "spf-supergoop-unseen",
        "name": "Unseen Sunscreen SPF 40",
        "brand": "Supergoop!",
        "step": "sunscreen",
        "tier": "luxury",
        "price": 38,
        "time_of_day": ["am"],
        "suits": ["oily", "combination", "normal"],
        "targets": ["sun_protection", "oiliness"],
        "image": "https://images.unsplash.com/photo-1599847987657-881f11b92a75?crop=entropy&cs=srgb&fm=jpg&q=85",
        "why_it_fits": "An invisible, weightless SPF that doubles as a silky makeup primer.",
        "key_ingredients": ["Avobenzone", "Frankincense", "Meadowfoam Seed Oil"],
        "ingredients": [
            "Avobenzone 3%", "Homosalate 6%", "Octisalate 5%", "Octocrylene 6%",
            "Water", "Butyloctyl Salicylate", "Frankincense Extract", "Meadowfoam Seed Oil"
        ],
    },
]


# Attach safety_flags once at import (cheap, region-independent).
# Retailers are computed per-request because they depend on region + env.
def _base_product(p):
    return {
        **p,
        "safety_flags": _safety_flags(p["ingredients"]),
    }


_BASE_PRODUCTS = [_base_product(p) for p in _RAW_PRODUCTS]


def _with_retailers(p, region):
    meta = region_meta(region)
    return {
        **p,
        "price_local": convert_price(p["price"], region),
        "currency": meta["currency"],
        "currency_symbol": meta["currency_symbol"],
        "retailers": _retailers(f"{p['brand']} {p['name']}", region),
    }


def get_all_products(region: str = "US"):
    region = normalize_region(region)
    return [_with_retailers(p, region) for p in _BASE_PRODUCTS]


def find_by_id(product_id: str, region: str = "US"):
    region = normalize_region(region)
    base = next((p for p in _BASE_PRODUCTS if p["id"] == product_id), None)
    return _with_retailers(base, region) if base else None


def filter_products(step=None, tier=None, time_of_day=None, suits=None, region: str = "US"):
    region = normalize_region(region)
    out = list(_BASE_PRODUCTS)
    if step:
        out = [p for p in out if p["step"] == step]
    if tier:
        out = [p for p in out if p["tier"] == tier]
    if time_of_day:
        out = [p for p in out if time_of_day in p["time_of_day"]]
    if suits:
        out = [p for p in out if any(s in p["suits"] for s in suits)]
    return [_with_retailers(p, region) for p in out]
