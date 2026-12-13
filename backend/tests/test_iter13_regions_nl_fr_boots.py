"""NIRA iteration 13: NL/FR regions, UK Boots sitesearch URL, IN cheek/powder, new OBF-matched products."""
import os
from urllib.parse import urlparse

import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

NEW_PRODUCTS = ["cln-cerave-foaming", "moi-neutrogena-aqua-gel", "spf-cerave-am-lotion"]
REGION_STORES = {
    "NL": {"amazon": "www.amazon.nl", "hosts": {"www.amazon.nl", "www.douglas.nl", "www.kruidvat.nl"}},
    "FR": {"amazon": "www.amazon.fr", "hosts": {"www.amazon.fr", "www.sephora.fr", "www.nocibe.fr", "www.notino.fr"}},
}


@pytest.fixture(scope="module")
def s():
    return requests.Session()


def _prod(s, pid, region):
    r = s.get(f"{API}/products/{pid}", params={"region": region})
    assert r.status_code == 200, r.text
    d = r.json()
    return d.get("product", d)


# --- Regions list ---
def test_regions_include_nl_fr(s):
    regs = {r["code"]: r for r in s.get(f"{API}/regions").json()["regions"]}
    for code, label in (("NL", "Netherlands"), ("FR", "France")):
        assert code in regs
        assert regs[code]["label"] == label
        assert regs[code]["currency"] == "EUR" and regs[code]["currency_symbol"] == "€"


# --- UK Boots bug fix ---
@pytest.mark.parametrize("pid", ["cln-cerave-foaming", "cln-cetaphil-gentle", "moi-lrp-cicaplast"])
def test_uk_boots_sitesearch_url(s, pid):
    p = _prod(s, pid, "UK")
    boots = [x for x in p["retailers"] if x["name"] == "Boots"]
    assert boots, f"No Boots retailer for {pid}: {p['retailers']}"
    url = boots[0]["url"]
    assert url.startswith("https://www.boots.com/sitesearch?searchTerm="), url
    assert "/search/" not in url
    for rs in p.get("review_sources", []):
        if rs["source"] == "Boots":
            assert rs["url"].startswith("https://www.boots.com/sitesearch?searchTerm=")


def test_uk_beauty_boots_url(s):
    items = s.get(f"{API}/beauty", params={"region": "UK"}).json()
    prods = items.get("products", items.get("items", []))
    urls = [r["url"] for p in prods for r in p.get("retailers", []) if r["name"] == "Boots"]
    assert urls, "No Boots links in UK beauty"
    assert all(u.startswith("https://www.boots.com/sitesearch?searchTerm=") for u in urls)


# --- NL / FR product pricing + stores ---
@pytest.mark.parametrize("region", ["NL", "FR"])
@pytest.mark.parametrize("pid", ["cln-cerave-foaming", "moi-lrp-cicaplast", "srm-ordinary-niacinamide"])
def test_region_eur_and_local_stores(s, region, pid):
    p = _prod(s, pid, region)
    assert p["currency"] == "EUR" and p["currency_symbol"] == "€"
    assert p["price_local"] == round(p["price"] * 0.92)
    assert p["retailers"], "no retailers"
    hosts = {urlparse(r["url"]).netloc for r in p["retailers"] if r["name"] != "Official site"}
    assert hosts <= REGION_STORES[region]["hosts"], hosts
    assert REGION_STORES[region]["amazon"] in hosts


@pytest.mark.parametrize("region", ["NL", "FR"])
def test_region_products_list_eur(s, region):
    r = s.get(f"{API}/products", params={"region": region})
    assert r.status_code == 200
    d = r.json()
    prods = d.get("products", d if isinstance(d, list) else [])
    assert len(prods) > 10
    assert all(p.get("currency") == "EUR" for p in prods)


@pytest.mark.parametrize("region", ["NL", "FR"])
def test_region_beauty_eur(s, region):
    d = s.get(f"{API}/beauty", params={"region": region}).json()
    prods = d.get("products", d.get("items", []))
    assert prods
    for p in prods:
        assert p["currency_symbol"] == "€"
        hosts = {urlparse(x["url"]).netloc for x in p["retailers"] if x["name"] != "Official site"}
        assert hosts <= REGION_STORES[region]["hosts"], (p["id"], hosts)


# --- India Beauty cheek + powder ---
def test_in_beauty_cheek_powder(s):
    d = s.get(f"{API}/beauty", params={"region": "IN"}).json()
    prods = d.get("products", d.get("items", []))
    cats = {}
    for p in prods:
        cats.setdefault(p["category"], []).append(p["id"])
    assert "bt-elf-putty-blush" in cats.get("cheek", [])
    assert "bt-kay-beauty-cheek-tint" in cats.get("cheek", [])
    assert "bt-elf-halo-powder" in cats.get("powder", [])
    for p in prods:
        if p["category"] in ("cheek", "powder"):
            assert p["currency_symbol"] == "₹" and p["retailers"]


def test_in_beauty_category_filter(s):
    for cat, pid in (("cheek", "bt-kay-beauty-cheek-tint"), ("powder", "bt-elf-halo-powder")):
        d = s.get(f"{API}/beauty", params={"region": "IN", "category": cat}).json()
        prods = d.get("products", d.get("items", []))
        assert prods and all(p["category"] == cat for p in prods)
        assert pid in [p["id"] for p in prods]


# --- New live packaging matches ---
@pytest.mark.parametrize("pid", NEW_PRODUCTS)
def test_new_products_live_photo(s, pid):
    p = _prod(s, pid, "US")
    assert p["live"] is True
    assert p["image"] and p["image"].startswith("https://images.openbeautyfacts.org/")
    assert p["image_source"] == "Open Beauty Facts"


def test_eucerin_tinted_beauty_detail(s):
    r = s.get(f"{API}/beauty/bt-eucerin-oil-control-tinted", params={"region": "UK"})
    assert r.status_code == 200
    d = r.json()
    p = d.get("product", d)
    assert p["category"] == "tinted_spf"
    assert p["currency_symbol"] == "£"
