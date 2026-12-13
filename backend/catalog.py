"""Curated skincare product catalog across drugstore / mid / luxury tiers.
Ingredients listed so users know what they're applying. Each product
also carries retailer_links for affiliate revenue."""

import os
import re

from regions import region_available, stockists_for, review_sources_for, normalize_region, convert_price, region_meta
from live_catalog import apply_live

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
        "why_it_fits": "An invisible, weightless SPF that doubles as a silky makeup primer.",
        "key_ingredients": ["Avobenzone", "Frankincense", "Meadowfoam Seed Oil"],
        "ingredients": [
            "Avobenzone 3%", "Homosalate 6%", "Octisalate 5%", "Octocrylene 6%",
            "Water", "Butyloctyl Salicylate", "Frankincense Extract", "Meadowfoam Seed Oil"
        ],
    },

    # ============= INDIA-FOCUSED (Nykaa / Amazon.in exclusives) =============
    {
        "id": "cln-minimalist-salicylic",
        "name": "Salicylic Acid 2% Face Cleanser",
        "brand": "Minimalist",
        "step": "cleanser",
        "tier": "drugstore",
        "price": 6,
        "time_of_day": ["am", "pm"],
        "suits": ["oily", "combination", "acne_prone"],
        "targets": ["acne", "oiliness", "blackheads"],
        "why_it_fits": "Indian ingredient-first brand — 2% salicylic wash for oily, acne-prone skin.",
        "key_ingredients": ["Salicylic Acid 2%", "Zinc PCA", "Niacinamide"],
        "ingredients": ["Water", "Salicylic Acid", "Cocamidopropyl Betaine", "Zinc PCA", "Niacinamide", "Panthenol", "Allantoin", "Sodium Hydroxide"],
        "regions": ["IN"],
    },
    {
        "id": "srm-minimalist-vc",
        "name": "Vitamin C 10% Face Serum",
        "brand": "Minimalist",
        "step": "serum",
        "tier": "drugstore",
        "price": 8,
        "time_of_day": ["am"],
        "suits": ["normal", "combination", "dry"],
        "targets": ["dullness", "hyperpigmentation", "dark_spots"],
        "why_it_fits": "Stable ethyl-ascorbic acid vitamin C at an entry price — great for Indian humidity.",
        "key_ingredients": ["Ethyl Ascorbic Acid 10%", "Ferulic Acid", "Acetyl Glucosamine"],
        "ingredients": ["Water", "Propanediol", "3-O-Ethyl Ascorbic Acid", "Acetyl Glucosamine", "Ferulic Acid", "Sodium Hyaluronate", "Panthenol", "Phenoxyethanol"],
        "regions": ["IN"],
    },
    {
        "id": "moi-plum-greentea",
        "name": "Green Tea Mattifying Moisturizer",
        "brand": "Plum",
        "step": "moisturizer",
        "tier": "drugstore",
        "price": 7,
        "time_of_day": ["am", "pm"],
        "suits": ["oily", "combination", "acne_prone"],
        "targets": ["oiliness", "acne", "large_pores"],
        "why_it_fits": "Lightweight matte-finish gel — the go-to for oily Indian summers.",
        "key_ingredients": ["Green Tea", "Glycolic Acid", "Niacinamide"],
        "ingredients": ["Water", "Camellia Sinensis (Green Tea) Extract", "Glycerin", "Glycolic Acid", "Niacinamide", "Panthenol"],
        "regions": ["IN"],
    },
    {
        "id": "spf-dotkey-hyaluronic",
        "name": "Hyaluronic Sunscreen SPF 50+",
        "brand": "Dot & Key",
        "step": "sunscreen",
        "tier": "drugstore",
        "price": 9,
        "time_of_day": ["am"],
        "suits": ["dry", "normal", "combination"],
        "targets": ["sun_protection", "dehydration"],
        "why_it_fits": "Hydrating chemical SPF popular on Nykaa — no white cast on Indian skin tones.",
        "key_ingredients": ["Uvinul A Plus", "Hyaluronic Acid", "Vitamin E"],
        "ingredients": ["Water", "Ethylhexyl Methoxycinnamate", "Uvinul A Plus", "Sodium Hyaluronate", "Tocopheryl Acetate", "Panthenol"],
        "regions": ["IN"],
    },

    # ============= UK-FOCUSED (Boots / Cult Beauty) =============
    {
        "id": "srm-inkey-hyaluronic",
        "name": "Hyaluronic Acid Serum",
        "brand": "The INKEY List",
        "step": "serum",
        "tier": "drugstore",
        "price": 9,
        "time_of_day": ["am", "pm"],
        "suits": ["dry", "normal", "sensitive", "combination"],
        "targets": ["dehydration", "dryness"],
        "why_it_fits": "Cult Beauty bestseller — layered hyaluronic weights for all-day plumping.",
        "key_ingredients": ["Hyaluronic Acid", "Matrixyl 3000"],
        "ingredients": ["Water", "Sodium Hyaluronate", "Hyaluronic Acid", "Palmitoyl Tripeptide-1", "Phenoxyethanol", "Sodium Benzoate"],
        "regions": ["UK", "US", "AU"],
    },
    {
        "id": "cln-beauty-pie-japanese",
        "name": "Japanfusion Pure Transforming Cleanser",
        "brand": "Beauty Pie",
        "step": "cleanser",
        "tier": "mid",
        "price": 30,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "dry", "combination"],
        "targets": ["dullness", "texture"],
        "why_it_fits": "Members-only cult UK brand — an oil-to-milk cleanser inspired by Kyoto rituals.",
        "key_ingredients": ["Camellia Oil", "Rice Bran", "Squalane"],
        "ingredients": ["Camellia Oleifera Seed Oil", "Ethylhexyl Palmitate", "Oryza Sativa (Rice) Bran Oil", "Squalane", "Tocopherol"],
        "regions": ["UK", "US"],
    },
    {
        "id": "moi-inkey-peptide",
        "name": "Peptide Moisturizer",
        "brand": "The INKEY List",
        "step": "moisturizer",
        "tier": "drugstore",
        "price": 15,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "combination", "mature"],
        "targets": ["wrinkles", "dryness", "dullness"],
        "why_it_fits": "Barrier-repair moisturizer with peptides — big in UK derm circles.",
        "key_ingredients": ["Matrixyl 3000", "Squalane", "Sodium Hyaluronate"],
        "ingredients": ["Water", "Glycerin", "Squalane", "Palmitoyl Tripeptide-1", "Palmitoyl Tetrapeptide-7", "Sodium Hyaluronate", "Ceramide NP"],
        "regions": ["UK", "US", "AU"],
    },

    # ============= AUSTRALIA-FOCUSED (Adore Beauty) =============
    {
        "id": "spf-ultra-violette-queen",
        "name": "Queen Screen SPF 50+ Luminising Serum",
        "brand": "Ultra Violette",
        "step": "sunscreen",
        "tier": "mid",
        "price": 46,
        "time_of_day": ["am"],
        "suits": ["dry", "normal", "combination"],
        "targets": ["sun_protection", "dullness"],
        "why_it_fits": "Aussie cult SPF-serum — luminous finish, TGA-approved SPF 50+.",
        "key_ingredients": ["Kakadu Plum", "Vitamin E", "Hyaluronic Acid"],
        "ingredients": ["Water", "Homosalate", "Octisalate", "Terminalia Ferdinandiana (Kakadu Plum) Extract", "Sodium Hyaluronate", "Tocopherol"],
        "regions": ["AU", "UK", "US"],
    },
    {
        "id": "cln-goto-properly-clean",
        "name": "Properly Clean Foaming Cleanser",
        "brand": "Go-To",
        "step": "cleanser",
        "tier": "mid",
        "price": 30,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "combination", "sensitive"],
        "targets": ["dullness"],
        "why_it_fits": "Zoë Foster Blake's Aussie brand — a plant-oil rich cleanser adored on Adore Beauty.",
        "key_ingredients": ["Ginseng Root", "Rosemary Leaf", "Lavender"],
        "ingredients": ["Water", "Coco-Glucoside", "Panax Ginseng Root Extract", "Rosmarinus Officinalis Leaf Extract", "Lavandula Angustifolia Oil"],
        "regions": ["AU"],
    },
    {
        "id": "ton-alpha-h-liquid-gold",
        "name": "Liquid Gold Exfoliating Treatment",
        "brand": "Alpha-H",
        "step": "toner",
        "tier": "mid",
        "price": 55,
        "time_of_day": ["pm"],
        "suits": ["normal", "combination", "mature"],
        "targets": ["dullness", "texture", "wrinkles", "hyperpigmentation"],
        "why_it_fits": "Australia's original 5% glycolic overnight treatment — resurfaces + brightens.",
        "key_ingredients": ["Glycolic Acid 5%", "Silk Amino Acids", "Licorice"],
        "ingredients": ["Water", "Glycolic Acid", "Ammonium Glycolate", "Silk Amino Acids", "Glycyrrhiza Glabra Root Extract", "Panthenol"],
        "regions": ["AU", "UK", "US"],
    },

    # ============= GERMANY / EU (Douglas / Flaconi) =============
    {
        "id": "cln-eucerin-derma",
        "name": "DermatoCLEAN Refreshing Cleansing Gel",
        "brand": "Eucerin",
        "step": "cleanser",
        "tier": "drugstore",
        "price": 12,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "combination", "sensitive"],
        "targets": ["sensitivity"],
        "why_it_fits": "German pharmacy staple — a mild pH-balanced gel for reactive skin.",
        "key_ingredients": ["Provitamin B5", "Glycerin"],
        "ingredients": ["Water", "Coco-Glucoside", "Glycerin", "Panthenol", "Citric Acid", "Sodium Citrate"],
        "regions": ["DE", "UK"],
    },
    {
        "id": "moi-nivea-hydra",
        "name": "Hydra Skin Effect Gel Cream",
        "brand": "Nivea",
        "step": "moisturizer",
        "tier": "drugstore",
        "price": 10,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "combination", "dry"],
        "targets": ["dehydration"],
        "why_it_fits": "Germany's beloved Nivea — a hydrating gel-cream in every Douglas store.",
        "key_ingredients": ["Hyaluronic Acid", "Vitamin E", "Glycerin"],
        "ingredients": ["Water", "Glycerin", "Cyclopentasiloxane", "Sodium Hyaluronate", "Tocopheryl Acetate", "Phenoxyethanol"],
        "regions": ["DE", "UK", "AU"],
    },
    {
        "id": "srm-babor-doctor",
        "name": "Doctor Babor Refine RX A16 Booster",
        "brand": "Babor",
        "step": "serum",
        "tier": "luxury",
        "price": 78,
        "time_of_day": ["pm"],
        "suits": ["mature", "normal", "combination"],
        "targets": ["wrinkles", "texture", "dullness"],
        "why_it_fits": "German spa-favorite retinol booster — potent PM smoothing.",
        "key_ingredients": ["Retinol", "Squalane", "Bakuchiol"],
        "ingredients": ["Aqua", "Squalane", "Retinol", "Bakuchiol", "Tocopheryl Acetate", "Phenoxyethanol"],
        "regions": ["DE"],
    },

    # ============= CANADA-FOCUSED (Shoppers Drug Mart) =============
    {
        "id": "moi-vichy-mineral",
        "name": "Mineral 89 Hyaluronic Acid Booster",
        "brand": "Vichy",
        "step": "moisturizer",
        "tier": "mid",
        "price": 33,
        "time_of_day": ["am", "pm"],
        "suits": ["normal", "combination", "dry", "sensitive"],
        "targets": ["dehydration", "sensitivity"],
        "why_it_fits": "Canadian pharmacy favorite — volcanic mineralizing water + HA.",
        "key_ingredients": ["Mineralizing Water", "Hyaluronic Acid"],
        "ingredients": ["Vichy Mineralizing Water", "Sodium Hyaluronate", "Glycerin", "Panthenol", "Tocopherol"],
        "regions": ["CA", "DE", "UK"],
    },
    {
        "id": "srm-drunk-elephant-cbeauty",
        "name": "C-Firma Fresh Day Serum",
        "brand": "Drunk Elephant",
        "step": "serum",
        "tier": "luxury",
        "price": 78,
        "time_of_day": ["am"],
        "suits": ["normal", "combination", "dry"],
        "targets": ["dullness", "hyperpigmentation", "sun_damage"],
        "why_it_fits": "Fresh-mix vitamin C serum for radiance — huge at Sephora Canada.",
        "key_ingredients": ["L-Ascorbic Acid", "Ferulic Acid", "Vitamin E"],
        "ingredients": ["Water", "L-Ascorbic Acid", "Ethoxydiglycol", "Ferulic Acid", "Tocopherol", "Sodium Hyaluronate"],
        "regions": ["CA", "US"],
    },
    # ============= OBF-VERIFIED ADDITIONS (live packshot + ingredients) =============
    {"id": "cln-cerave-foaming", "name": "Foaming Facial Cleanser", "brand": "CeraVe", "step": "cleanser", "tier": "drugstore",
     "price": 15, "time_of_day": ["am", "pm"], "suits": ["oily", "combination", "normal"], "targets": ["oiliness", "acne"],
     "why_it_fits": "A gel-to-foam cleanser that lifts excess oil while ceramides and niacinamide keep the barrier calm.",
     "key_ingredients": ["Ceramides", "Niacinamide", "Hyaluronic Acid"],
     "ingredients": ["Aqua", "Cocamidopropyl Hydroxysultaine", "Glycerin", "Sodium Lauroyl Sarcosinate", "Niacinamide", "Ceramide NP", "Sodium Hyaluronate"]},
    {"id": "cln-cerave-renewing-sa", "name": "Renewing SA Cleanser", "brand": "CeraVe", "step": "cleanser", "tier": "drugstore",
     "price": 15, "time_of_day": ["pm"], "suits": ["oily", "combination", "acne_prone"], "targets": ["acne", "texture", "large_pores"],
     "why_it_fits": "Salicylic acid gently clears pores and smooths bumpy texture without stripping.",
     "key_ingredients": ["Salicylic Acid", "Ceramides", "Niacinamide"],
     "ingredients": ["Aqua", "Cocamidopropyl Hydroxysultaine", "Glycerin", "Salicylic Acid", "Niacinamide", "Ceramide NP"]},
    {"id": "cln-lrp-toleriane", "name": "Toleriane Hydrating Gentle Cleanser", "brand": "La Roche-Posay", "step": "cleanser", "tier": "drugstore",
     "price": 17, "time_of_day": ["am", "pm"], "suits": ["dry", "sensitive", "normal"], "targets": ["dryness", "redness"],
     "why_it_fits": "Milky, fragrance-free cleanser with thermal spring water — ideal for reactive or dry skin.",
     "key_ingredients": ["Ceramide NP", "Niacinamide", "Glycerin"],
     "ingredients": ["Aqua", "Glycerin", "Pentaerythrityl Tetraethylhexanoate", "Ceramide NP", "Niacinamide"]},
    {"id": "cln-avene-cleanance", "name": "Cleanance Cleansing Gel", "brand": "Avène", "step": "cleanser", "tier": "drugstore",
     "price": 20, "time_of_day": ["am", "pm"], "suits": ["oily", "combination", "acne_prone"], "targets": ["oiliness", "acne"],
     "why_it_fits": "Soap-free purifying gel that cuts shine while Avène thermal water soothes.",
     "key_ingredients": ["Avène Thermal Spring Water", "Zinc Gluconate"],
     "ingredients": ["Avene Thermal Spring Water", "Sodium Laureth Sulfate", "Glycerin", "Zinc Gluconate", "Coco-Glucoside"]},
    {"id": "cln-bioderma-sensibio", "name": "Sensibio H2O Micellar Water", "brand": "Bioderma", "step": "cleanser", "tier": "drugstore",
     "price": 16, "time_of_day": ["am", "pm"], "suits": ["sensitive", "dry", "normal", "combination"], "targets": ["redness"],
     "why_it_fits": "The original micellar water — lifts makeup and SPF with no rinsing or rubbing.",
     "key_ingredients": ["Micelles", "Cucumber Extract"],
     "ingredients": ["Aqua", "PEG-6 Caprylic/Capric Glycerides", "Fructooligosaccharides", "Mannitol", "Xylitol", "Cucumis Sativus Fruit Extract"]},
    {"id": "cln-ordinary-squalane", "name": "Squalane Cleanser", "brand": "The Ordinary", "step": "cleanser", "tier": "drugstore",
     "price": 10, "time_of_day": ["pm"], "suits": ["dry", "normal", "sensitive"], "targets": ["dryness"],
     "why_it_fits": "Balm-to-oil cleanser that melts makeup and leaves skin soft, never tight.",
     "key_ingredients": ["Squalane", "Sucrose Esters"],
     "ingredients": ["Squalane", "Aqua", "Coco-Caprylate/Caprate", "Glycerin", "Sucrose Stearate"]},
    {"id": "ser-ordinary-lactic", "name": "Lactic Acid 10% + HA", "brand": "The Ordinary", "step": "serum", "tier": "drugstore",
     "price": 9, "time_of_day": ["pm"], "suits": ["normal", "dry", "combination"], "targets": ["dullness", "texture", "hyperpigmentation"],
     "why_it_fits": "A gentle AHA that resurfaces dull skin overnight, with hyaluronic acid to cushion it.",
     "key_ingredients": ["Lactic Acid", "Hyaluronic Acid"],
     "ingredients": ["Aqua", "Lactic Acid", "Glycerin", "Sodium Hydroxide", "Sodium Hyaluronate Crosspolymer"]},
    {"id": "moi-ordinary-nmf", "name": "Natural Moisturizing Factors + HA", "brand": "The Ordinary", "step": "moisturizer", "tier": "drugstore",
     "price": 9, "time_of_day": ["am", "pm"], "suits": ["normal", "combination", "oily", "dry"], "targets": ["dehydration"],
     "why_it_fits": "Lightweight, non-greasy cream built from the skin's own moisturizing factors.",
     "key_ingredients": ["Amino Acids", "Hyaluronic Acid", "Ceramides"],
     "ingredients": ["Aqua", "Caprylic/Capric Triglyceride", "Cetyl Alcohol", "Propanediol", "Stearyl Alcohol", "Glycerin", "Sodium Hyaluronate"]},
    {"id": "moi-neutrogena-aqua-gel", "name": "Hydro Boost Aqua-Gel", "brand": "Neutrogena", "step": "moisturizer", "tier": "drugstore",
     "price": 20, "time_of_day": ["am", "pm"], "suits": ["oily", "combination", "normal"], "targets": ["dehydration", "oiliness"],
     "why_it_fits": "A bouncy, oil-free gel that floods skin with hyaluronic acid and never feels heavy.",
     "key_ingredients": ["Hyaluronic Acid", "Glycerin"],
     "ingredients": ["Aqua", "Dimethicone", "Glycerin", "Sodium Hyaluronate", "Phenoxyethanol"]},
    {"id": "moi-lrp-cicaplast", "name": "Cicaplast Baume B5", "brand": "La Roche-Posay", "step": "moisturizer", "tier": "drugstore",
     "price": 16, "time_of_day": ["pm"], "suits": ["dry", "sensitive"], "targets": ["dryness", "redness"],
     "why_it_fits": "A cult repair balm with panthenol and madecassoside for irritated, over-exfoliated skin.",
     "key_ingredients": ["Panthenol", "Madecassoside", "Shea Butter"],
     "ingredients": ["Aqua", "Hydrogenated Polydecene", "Panthenol", "Butyrospermum Parkii Butter", "Glycerin", "Madecassoside"]},
    {"id": "spf-cerave-am-lotion", "name": "AM Facial Moisturizing Lotion SPF 30", "brand": "CeraVe", "step": "sunscreen", "tier": "drugstore",
     "price": 18, "time_of_day": ["am"], "suits": ["normal", "dry", "combination", "sensitive"], "targets": ["sun_damage", "dryness"],
     "why_it_fits": "Moisturizer and SPF 30 in one step, with ceramides and niacinamide.",
     "key_ingredients": ["Ceramides", "Niacinamide", "Zinc Oxide"],
     "ingredients": ["Aqua", "Homosalate", "Glycerin", "Octocrylene", "Niacinamide", "Ceramide NP", "Zinc Oxide"]},
]


ALL_REGIONS = ["US", "CA", "IN", "UK", "AU", "DE"]


def _base_product(p):
    return {
        **p,
        "safety_flags": _safety_flags(p["ingredients"]),
        # If a product doesn't specify regions we treat it as globally available.
        "regions": p.get("regions", ALL_REGIONS),
    }


_BASE_PRODUCTS = [_base_product(p) for p in _RAW_PRODUCTS]


def _available(p, region):
    return region_available(p.get("regions", ALL_REGIONS), region)


def _with_retailers(p, region):
    meta = region_meta(region)
    live = apply_live(p)
    stockists = stockists_for(p["brand"], p["name"], region)
    return {
        **live,
        "safety_flags": _safety_flags(live["ingredients"]),
        "price_local": convert_price(p["price"], region),
        "currency": meta["currency"],
        "currency_symbol": meta["currency_symbol"],
        "retailers": stockists,
        "review_sources": review_sources_for(p["brand"], p["name"], region, stockists),
    }


def get_all_products(region: str = "US"):
    region = normalize_region(region)
    return [_with_retailers(p, region) for p in _BASE_PRODUCTS if _available(p, region)]


def find_by_id(product_id: str, region: str = "US"):
    region = normalize_region(region)
    base = next((p for p in _BASE_PRODUCTS if p["id"] == product_id), None)
    if not base:
        return None
    # If the product isn't sold in this region we still return it so a
    # deep-linked share/URL doesn't 404 — the caller can inspect regions.
    return _with_retailers(base, region)


def filter_products(step=None, tier=None, time_of_day=None, suits=None, region: str = "US"):
    region = normalize_region(region)
    out = [p for p in _BASE_PRODUCTS if _available(p, region)]
    if step:
        out = [p for p in out if p["step"] == step]
    if tier:
        out = [p for p in out if p["tier"] == tier]
    if time_of_day:
        out = [p for p in out if time_of_day in p["time_of_day"]]
    if suits:
        out = [p for p in out if any(s in p["suits"] for s in suits)]
    return [_with_retailers(p, region) for p in out]
