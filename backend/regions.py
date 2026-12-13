"""Region-aware retailer link builder.

Each supported region maps to an Amazon marketplace + a curated list of
local retailers so the 'Where to buy' section deep-links into stores
users can actually order from in their country. Amazon uses country-
specific affiliate tags; if the per-region tag is empty we fall back to
the US tag (AMAZON_AFFILIATE_TAG)."""

import os
import urllib.parse


REGIONS = {
    "US": {
        "label": "United States",
        "flag": "🇺🇸",
        "currency": "USD",
        "currency_symbol": "$",
        "fx_from_usd": 1.0,
        "amazon_domain": "amazon.com",
        "tag_env": "AMAZON_TAG_US",
        "extras": [
            {"name": "Sephora", "url_template": "https://www.sephora.com/search?keyword={q}"},
            {"name": "Ulta", "url_template": "https://www.ulta.com/shop/search?query={q}"},
        ],
    },
    "IN": {
        "label": "India",
        "flag": "🇮🇳",
        "currency": "INR",
        "currency_symbol": "₹",
        "fx_from_usd": 83.0,
        "amazon_domain": "amazon.in",
        "tag_env": "AMAZON_TAG_IN",
        "extras": [
            {"name": "Nykaa", "url_template": "https://www.nykaa.com/search/result/?q={q}"},
            {"name": "Tira", "url_template": "https://www.tirabeauty.com/search?q={q}"},
        ],
    },
    "UK": {
        "label": "United Kingdom",
        "flag": "🇬🇧",
        "currency": "GBP",
        "currency_symbol": "£",
        "fx_from_usd": 0.79,
        "amazon_domain": "amazon.co.uk",
        "tag_env": "AMAZON_TAG_UK",
        "extras": [
            {"name": "Boots", "url_template": "https://www.boots.com/sitesearch?searchTerm={q}"},
            {"name": "Cult Beauty", "url_template": "https://www.cultbeauty.com/search?q={q}"},
        ],
    },
    "AU": {
        "label": "Australia",
        "flag": "🇦🇺",
        "currency": "AUD",
        "currency_symbol": "A$",
        "fx_from_usd": 1.52,
        "amazon_domain": "amazon.com.au",
        "tag_env": "AMAZON_TAG_AU",
        "extras": [
            {"name": "Adore Beauty", "url_template": "https://www.adorebeauty.com.au/search?q={q}"},
            {"name": "Chemist Warehouse", "url_template": "https://www.chemistwarehouse.com.au/search?searchtext={q}"},
        ],
    },
    "DE": {
        "label": "Germany",
        "flag": "🇩🇪",
        "currency": "EUR",
        "currency_symbol": "€",
        "fx_from_usd": 0.92,
        "amazon_domain": "amazon.de",
        "tag_env": "AMAZON_TAG_DE",
        "extras": [
            {"name": "Douglas", "url_template": "https://www.douglas.de/de/search?text={q}"},
            {"name": "Flaconi", "url_template": "https://www.flaconi.de/search/?q={q}"},
        ],
    },
    "CA": {
        "label": "Canada",
        "flag": "🇨🇦",
        "currency": "CAD",
        "currency_symbol": "C$",
        "fx_from_usd": 1.36,
        "amazon_domain": "amazon.ca",
        "tag_env": "AMAZON_TAG_CA",
        "extras": [
            {"name": "Sephora", "url_template": "https://www.sephora.com/ca/en/search?keyword={q}"},
            {"name": "Shoppers Drug Mart", "url_template": "https://beauty.shoppersdrugmart.ca/search?text={q}"},
        ],
    },
    "NL": {
        "label": "Netherlands",
        "flag": "🇳🇱",
        "currency": "EUR",
        "currency_symbol": "€",
        "fx_from_usd": 0.92,
        "amazon_domain": "amazon.nl",
        "tag_env": "AMAZON_TAG_NL",
        "extras": [
            {"name": "Douglas", "url_template": "https://www.douglas.nl/nl/search?q={q}"},
            {"name": "Kruidvat", "url_template": "https://www.kruidvat.nl/search?q={q}"},
        ],
    },
    "FR": {
        "label": "France",
        "flag": "🇫🇷",
        "currency": "EUR",
        "currency_symbol": "€",
        "fx_from_usd": 0.92,
        "amazon_domain": "amazon.fr",
        "tag_env": "AMAZON_TAG_FR",
        "extras": [
            {"name": "Sephora France", "url_template": "https://www.sephora.fr/recherche?q={q}"},
            {"name": "Nocibé", "url_template": "https://www.nocibe.fr/fr/search?q={q}"},
            {"name": "Notino", "url_template": "https://www.notino.fr/search.asp?exps={q}"},
        ],
    },
}

# New EU regions share product availability with these catalog regions.
REGION_ALIASES = {"NL": ["DE", "UK"], "FR": ["DE", "UK"]}


def region_available(product_regions: list, region: str) -> bool:
    return region in product_regions or any(r in product_regions for r in REGION_ALIASES.get(region, []))


# ISO country codes → app region. Used for auto-detection.
COUNTRY_TO_REGION = {
    "US": "US", "CA": "CA", "IN": "IN",
    "GB": "UK", "UK": "UK", "IE": "UK",
    "AU": "AU", "NZ": "AU",
    "DE": "DE", "AT": "DE", "CH": "DE",
    "FR": "FR", "IT": "DE", "ES": "DE", "NL": "NL", "BE": "NL", "LU": "FR",
}


def list_regions():
    return [
        {
            "code": code,
            "label": r["label"],
            "flag": r["flag"],
            "currency": r["currency"],
            "currency_symbol": r["currency_symbol"],
        }
        for code, r in REGIONS.items()
    ]


def region_meta(code: str):
    code = normalize_region(code)
    r = REGIONS[code]
    return {
        "code": code,
        "label": r["label"],
        "flag": r["flag"],
        "currency": r["currency"],
        "currency_symbol": r["currency_symbol"],
        "fx_from_usd": r["fx_from_usd"],
    }


def convert_price(usd: float, region: str) -> int:
    r = REGIONS[normalize_region(region)]
    local = usd * r["fx_from_usd"]
    if r["currency"] == "INR":
        # round to nearest 10 for tidier prices
        return int(round(local / 10.0) * 10)
    return int(round(local))


def resolve_country_region(country_code: str) -> str:
    if not country_code:
        return "US"
    return COUNTRY_TO_REGION.get(country_code.upper(), "US")


def normalize_region(code):
    if not code:
        return "US"
    up = code.upper()
    return up if up in REGIONS else "US"


# Brand-level stockist knowledge: which of each region's local retailers
# actually carry the brand. Retailers not listed are never shown for that
# brand, so a button only appears where the product can really be bought.
BRAND_STOCKISTS = {
    "cerave": ["Ulta", "Nykaa", "Tira", "Boots", "Chemist Warehouse", "Adore Beauty", "Shoppers Drug Mart", "Douglas"],
    "cetaphil": ["Ulta", "Nykaa", "Tira", "Boots", "Chemist Warehouse", "Shoppers Drug Mart"],
    "fresh": ["Sephora", "Nykaa", "Douglas"],
    "tatcha": ["Sephora", "Cult Beauty"],
    "thayers": ["Ulta", "Nykaa", "Boots"],
    "paula's choice": ["Sephora", "Ulta", "Nykaa", "Cult Beauty", "Adore Beauty", "Douglas", "Flaconi"],
    "sunday riley": ["Sephora", "Cult Beauty"],
    "the ordinary": ["Sephora", "Ulta", "Nykaa", "Boots", "Cult Beauty", "Adore Beauty", "Douglas", "Flaconi", "Shoppers Drug Mart"],
    "good molecules": ["Ulta"],
    "skinceuticals": ["Nykaa", "Adore Beauty", "Douglas", "Shoppers Drug Mart"],
    "drunk elephant": ["Sephora", "Cult Beauty", "Nykaa", "Tira", "Douglas"],
    "neutrogena": ["Ulta", "Nykaa", "Boots", "Chemist Warehouse", "Shoppers Drug Mart"],
    "kiehl's": ["Ulta", "Nykaa", "Boots", "Douglas", "Adore Beauty"],
    "la mer": ["Nykaa", "Boots", "Douglas", "Adore Beauty"],
    "eltamd": [],
    "la roche-posay": ["Ulta", "Nykaa", "Tira", "Boots", "Chemist Warehouse", "Adore Beauty", "Douglas", "Flaconi", "Shoppers Drug Mart"],
    "supergoop!": ["Sephora", "Ulta", "Cult Beauty"],
    "minimalist": ["Nykaa", "Tira"],
    "plum": ["Nykaa", "Tira"],
    "dot & key": ["Nykaa", "Tira"],
    "the inkey list": ["Sephora", "Boots", "Cult Beauty"],
    "beauty pie": [],
    "ultra violette": ["Sephora", "Cult Beauty", "Adore Beauty"],
    "go-to": ["Adore Beauty"],
    "alpha-h": ["Adore Beauty", "Cult Beauty"],
    "eucerin": ["Boots", "Chemist Warehouse", "Shoppers Drug Mart"],
    "nivea": ["Boots", "Chemist Warehouse", "Flaconi"],
    "babor": ["Douglas", "Flaconi"],
    "vichy": ["Nykaa", "Boots", "Chemist Warehouse", "Douglas", "Flaconi", "Shoppers Drug Mart"],
    # Beauty / complexion
    "ilia": ["Sephora", "Cult Beauty"],
    "nars": ["Sephora", "Ulta", "Nykaa", "Boots", "Douglas", "Shoppers Drug Mart"],
    "laura mercier": ["Sephora", "Ulta", "Nykaa", "Boots", "Douglas"],
    "e.l.f.": ["Ulta", "Nykaa", "Boots", "Chemist Warehouse", "Shoppers Drug Mart"],
    "lakmé": ["Nykaa", "Tira"],
    "kay beauty": ["Nykaa"],
    "avène": ["Boots", "Nykaa", "Chemist Warehouse", "Shoppers Drug Mart", "Flaconi", "Notino"],
    "bioderma": ["Boots", "Nykaa", "Tira", "Chemist Warehouse", "Flaconi", "Notino", "Kruidvat"],
    "kosas": ["Sephora", "Cult Beauty"],
    "maybelline": ["Ulta", "Nykaa", "Tira", "Boots", "Chemist Warehouse", "Douglas", "Flaconi", "Shoppers Drug Mart"],
    "glossier": ["Sephora"],
    "rare beauty": ["Sephora"],
    "laneige": ["Sephora", "Nykaa", "Tira", "Boots", "Cult Beauty", "Adore Beauty", "Douglas"],
    "rhode": ["Sephora"],
    "summer fridays": ["Sephora", "Cult Beauty"],
    "benefit": ["Sephora", "Ulta", "Nykaa", "Boots", "Douglas", "Adore Beauty", "Shoppers Drug Mart"],
    "thrive causemetics": [],
    "essence": ["Ulta", "Boots", "Douglas", "Flaconi", "Nykaa"],
    "tower 28": ["Sephora"],
    "colorescience": ["Ulta"],
    "clinique": ["Sephora", "Ulta", "Nykaa", "Boots", "Douglas", "Adore Beauty", "Shoppers Drug Mart"],
}

# Brands that don't sell through Amazon — never show an Amazon button.
_EXTRA_STOCKISTS = {
    "Kruidvat": ["cerave", "la roche-posay", "neutrogena", "nivea", "maybelline", "essence", "eucerin", "vichy"],
    "Notino": ["cerave", "la roche-posay", "the ordinary", "paula's choice", "vichy", "nivea", "eucerin", "kiehl's",
               "clinique", "nars", "benefit", "laneige", "maybelline", "essence", "laura mercier", "la mer", "babor"],
    "Nocibé": ["clinique", "nars", "benefit", "laura mercier", "kiehl's", "la mer", "babor"],
    "Sephora France": ["drunk elephant", "the ordinary", "fresh", "nars", "benefit", "clinique", "laura mercier",
                       "rare beauty", "supergoop!", "laneige", "kiehl's"],
}
for _store, _brands in _EXTRA_STOCKISTS.items():
    for _b in _brands:
        BRAND_STOCKISTS.setdefault(_b, []).append(_store)

NO_AMAZON = {"glossier", "rare beauty", "rhode", "beauty pie", "drunk elephant", "thrive causemetics"}

# Brands that sell direct; shown as an "Official site" button.
OFFICIAL_SITES = {
    "beauty pie": "https://www.beautypie.com",
    "glossier": "https://www.glossier.com",
    "rhode": "https://www.rhodeskin.com",
    "thrive causemetics": "https://thrivecausemetics.com",
    "eltamd": "https://eltamd.com",
    "go-to": "https://gotoskincare.com",
    "colorescience": "https://www.colorescience.com",
}


def _amazon_url(sku: str, region: str) -> str:
    r = REGIONS[region]
    q = urllib.parse.quote_plus(sku)
    amazon_tag = os.environ.get(r["tag_env"], "").strip() or os.environ.get(
        "AMAZON_AFFILIATE_TAG", ""
    ).strip()
    url = f"https://www.{r['amazon_domain']}/s?k={q}"
    if amazon_tag:
        url += f"&tag={amazon_tag}"
    return url


def stockists_for(brand: str, name: str, region: str) -> list[dict]:
    """Only retailers known to carry this brand in this region. Each link
    searches the store for the exact brand + product name."""
    region = normalize_region(region)
    key = (brand or "").strip().lower()
    sku = f"{brand} {name}"
    q = urllib.parse.quote_plus(sku)
    out = []
    if key not in NO_AMAZON:
        out.append({"name": "Amazon", "url": _amazon_url(sku, region)})
    carried = BRAND_STOCKISTS.get(key, [])
    for extra in REGIONS[region]["extras"]:
        if extra["name"] in carried:
            out.append({"name": extra["name"], "url": extra["url_template"].format(q=q)})
    if key in OFFICIAL_SITES:
        out.append({"name": "Official site", "url": OFFICIAL_SITES[key]})
    return out


def review_sources_for(brand: str, name: str, region: str, stockists: list[dict]) -> list[dict]:
    """Where to read real customer reviews for this exact product."""
    q = urllib.parse.quote_plus(f"{brand} {name}")
    out = [{"source": s["name"], "label": f"Customer reviews on {s['name']}", "url": s["url"]}
           for s in stockists if s["name"] != "Official site"][:2]
    out.append({
        "source": "Reddit",
        "label": "Real-user threads on r/SkincareAddiction",
        "url": f"https://www.reddit.com/r/SkincareAddiction/search/?q={q}",
    })
    return out


def retailers_for(sku: str, region: str):
    region = normalize_region(region)
    r = REGIONS[region]
    q = urllib.parse.quote_plus(sku)
    amazon_tag = os.environ.get(r["tag_env"], "").strip() or os.environ.get(
        "AMAZON_AFFILIATE_TAG", ""
    ).strip()
    amazon_url = f"https://www.{r['amazon_domain']}/s?k={q}"
    if amazon_tag:
        amazon_url += f"&tag={amazon_tag}"
    out = [{"name": "Amazon", "url": amazon_url}]
    for extra in r["extras"]:
        out.append({"name": extra["name"], "url": extra["url_template"].format(q=q)})
    return out
