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
            {"name": "Boots", "url_template": "https://www.boots.com/search/{q}"},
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
}


# ISO country codes → app region. Used for auto-detection.
COUNTRY_TO_REGION = {
    "US": "US", "CA": "CA", "IN": "IN",
    "GB": "UK", "UK": "UK", "IE": "UK",
    "AU": "AU", "NZ": "AU",
    "DE": "DE", "AT": "DE", "CH": "DE",
    "FR": "DE", "IT": "DE", "ES": "DE", "NL": "DE", "BE": "DE",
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
