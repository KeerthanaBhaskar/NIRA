"""Backend API tests for Aura Skincare app."""
import base64
import io
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', 'https://face-care-ai.preview.emergentagent.com').rstrip('/')
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def device_id():
    return f"TEST_{uuid.uuid4()}"


@pytest.fixture(scope="module")
def face_image_b64():
    # Try to synthesize a real face-featured JPEG via PIL. Otherwise fetch from unsplash.
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (256, 256), (230, 200, 180))
        d = ImageDraw.Draw(img)
        # face oval
        d.ellipse((48, 48, 208, 224), fill=(220, 185, 165), outline=(150, 110, 90))
        # eyes
        d.ellipse((90, 110, 115, 130), fill=(255, 255, 255), outline=(0, 0, 0))
        d.ellipse((141, 110, 166, 130), fill=(255, 255, 255), outline=(0, 0, 0))
        d.ellipse((98, 115, 108, 125), fill=(30, 30, 30))
        d.ellipse((149, 115, 159, 125), fill=(30, 30, 30))
        # eyebrows
        d.line((88, 100, 118, 96), fill=(60, 40, 30), width=3)
        d.line((138, 96, 168, 100), fill=(60, 40, 30), width=3)
        # nose
        d.line((128, 130, 122, 165), fill=(160, 120, 100), width=2)
        d.line((122, 165, 134, 165), fill=(160, 120, 100), width=2)
        # mouth
        d.arc((110, 175, 150, 200), start=0, end=180, fill=(150, 60, 60), width=3)
        # hair
        d.chord((48, 30, 208, 130), start=180, end=360, fill=(60, 40, 30))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        r = requests.get(
            "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=400&h=400&fit=crop",
            timeout=15,
        )
        return base64.b64encode(r.content).decode()


# ---------- Health ----------
class TestHealth:
    def test_root(self):
        r = requests.get(f"{API}/")
        assert r.status_code == 200
        assert r.json().get("ok") is True


# ---------- Products ----------
class TestProducts:
    def test_list_all(self):
        r = requests.get(f"{API}/products")
        assert r.status_code == 200
        products = r.json()["products"]
        assert len(products) > 10
        for p in products:
            assert "_id" not in p
            assert "id" in p and "ingredients" in p

    def test_filter_by_step(self):
        r = requests.get(f"{API}/products", params={"step": "cleanser"})
        assert r.status_code == 200
        products = r.json()["products"]
        assert all(p["step"] == "cleanser" for p in products)
        assert len(products) >= 2

    def test_filter_by_tier(self):
        r = requests.get(f"{API}/products", params={"tier": "luxury"})
        assert r.status_code == 200
        products = r.json()["products"]
        assert all(p["tier"] == "luxury" for p in products)

    def test_get_by_id(self):
        r = requests.get(f"{API}/products/cln-cerave-hydrating")
        assert r.status_code == 200
        p = r.json()
        assert p["id"] == "cln-cerave-hydrating"
        assert isinstance(p["ingredients"], list) and len(p["ingredients"]) > 3

    def test_get_by_id_404(self):
        r = requests.get(f"{API}/products/does-not-exist")
        assert r.status_code == 404

    def test_alternatives(self):
        r = requests.get(f"{API}/products/cln-cerave-hydrating/alternatives")
        assert r.status_code == 200
        alts = r.json()["alternatives"]
        assert all(a["id"] != "cln-cerave-hydrating" for a in alts)
        assert all(a["step"] == "cleanser" for a in alts)


# ---------- Safety Flags + Retailers (new feature) ----------
class TestSafetyAndRetailers:
    def test_product_has_safety_flags_shape(self):
        r = requests.get(f"{API}/products/cln-cerave-hydrating")
        assert r.status_code == 200
        p = r.json()
        assert "safety_flags" in p
        sf = p["safety_flags"]
        for k in ("pregnancy_safe", "fragrance_free", "alcohol_free"):
            assert k in sf
            assert isinstance(sf[k], bool)

    def test_product_has_retailers_shape(self):
        r = requests.get(f"{API}/products/cln-cerave-hydrating")
        p = r.json()
        assert "retailers" in p
        rets = p["retailers"]
        names = [x["name"] for x in rets]
        assert set(names) == {"Amazon", "Sephora", "Ulta"}
        for x in rets:
            assert x["url"].startswith("http")

    def test_salicylic_flags_not_pregnancy_safe(self):
        # ton-paula-bha contains Salicylic Acid
        r = requests.get(f"{API}/products/ton-paula-bha")
        assert r.status_code == 200
        p = r.json()
        assert p["safety_flags"]["pregnancy_safe"] is False

    def test_alcohol_denat_flags_not_alcohol_free(self):
        # Regression: 'ethanol' must NOT match inside 'Phenoxyethanol'.
        # cln-cerave-hydrating contains Phenoxyethanol only → alcohol_free True.
        r = requests.get(f"{API}/products/cln-cerave-hydrating")
        assert r.json()["safety_flags"]["alcohol_free"] is True

    def test_moi_cerave_pm_alcohol_free_true(self):
        # moi-cerave-pm has Tocopherol (no drying alcohols) → alcohol_free True.
        r = requests.get(f"{API}/products/moi-cerave-pm")
        assert r.status_code == 200
        assert r.json()["safety_flags"]["alcohol_free"] is True

    def test_scan_endpoint_enum_guard_in_code(self):
        # Static assertion that server.py clamps skin_type/sensitivity to the
        # allowed enum before persisting the scan profile.
        import pathlib
        src = pathlib.Path("/app/backend/server.py").read_text()
        assert '"dry", "oily", "combination", "normal", "sensitive"' in src
        assert '"low", "medium", "high"' in src
        # Must be applied at profile construction, not just in prompt text
        assert 'if parsed.get("skin_type") in {' in src
        assert 'if parsed.get("sensitivity") in {' in src

    def test_products_list_all_have_flags_and_retailers(self):
        r = requests.get(f"{API}/products")
        for p in r.json()["products"]:
            assert "safety_flags" in p and "retailers" in p
            assert len(p["retailers"]) == 3


# ---------- Quiz + Profile ----------
class TestQuizProfile:
    def test_quiz_create(self, device_id):
        payload = {
            "device_id": device_id,
            "skin_type": "combination",
            "concerns": ["acne", "hyperpigmentation"],
            "sensitivity": "medium",
            "age_range": "25-34",
        }
        r = requests.post(f"{API}/quiz", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "_id" not in data
        assert data["skin_type"] == "combination"
        assert data["source"] == "quiz"
        assert data["device_id"] == device_id

    def test_profile_get(self, device_id):
        r = requests.get(f"{API}/profile/{device_id}")
        assert r.status_code == 200
        data = r.json()
        assert data["skin_type"] == "combination"
        assert "acne" in data["concerns"]

    def test_profile_404(self):
        r = requests.get(f"{API}/profile/nonexistent-{uuid.uuid4()}")
        assert r.status_code == 404


# ---------- Routine ----------
class TestRoutine:
    @pytest.mark.parametrize("budget", ["drugstore", "mid", "luxury"])
    def test_routine_budget(self, device_id, budget):
        r = requests.post(f"{API}/routine", json={"device_id": device_id, "budget": budget})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["budget"] == budget
        assert "am" in data and "pm" in data
        # All returned products should match tier
        for p in data["am"] + data["pm"]:
            assert p["tier"] == budget, f"{p['id']} tier mismatch for {budget}"

    def test_routine_am_has_sunscreen(self, device_id):
        r = requests.post(f"{API}/routine", json={"device_id": device_id, "budget": "mid"})
        data = r.json()
        steps = [p["step"] for p in data["am"]]
        assert "sunscreen" in steps

    def test_tier_routine_includes_estimated_total(self, device_id):
        # Iteration 3: /routine response now always includes estimated_total.
        r = requests.post(f"{API}/routine", json={"device_id": device_id, "budget": "mid"})
        data = r.json()
        assert "estimated_total" in data and isinstance(data["estimated_total"], int)
        # sum of unique products across am+pm
        seen = {}
        for p in data["am"] + data["pm"]:
            seen[p["id"]] = p["price"]
        assert data["estimated_total"] == sum(seen.values())


# ---------- Iteration 3: max_budget slider ----------
class TestRoutineMaxBudget:
    @pytest.fixture(scope="class")
    def budget_device(self):
        did = f"TEST_budget_{uuid.uuid4()}"
        # seed a profile
        requests.post(f"{API}/quiz", json={
            "device_id": did, "skin_type": "combination",
            "concerns": ["acne", "hyperpigmentation"], "sensitivity": "low"
        })
        return did

    def test_custom_budget_60_low(self, budget_device):
        r = requests.post(f"{API}/routine", json={"device_id": budget_device, "max_budget": 60})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["budget"] == "custom"
        assert data["max_budget"] == 60
        assert data["estimated_total"] <= 120, f"total {data['estimated_total']} way over 60"

    def test_custom_budget_200_moderate(self, budget_device):
        r = requests.post(f"{API}/routine", json={"device_id": budget_device, "max_budget": 200})
        data = r.json()
        assert data["budget"] == "custom"
        assert data["max_budget"] == 200
        # should reasonably fit under 200 (some overshoot allowed only if unavoidable)
        assert data["estimated_total"] <= 230
        # sanity: 9 steps -> some products picked
        assert len(data["am"]) >= 4 and len(data["pm"]) >= 3

    def test_custom_budget_600_higher(self, budget_device):
        r = requests.post(f"{API}/routine", json={"device_id": budget_device, "max_budget": 600})
        data = r.json()
        assert data["budget"] == "custom"
        assert data["max_budget"] == 600
        assert data["estimated_total"] <= 600

    def test_estimated_total_matches_unique_sum(self, budget_device):
        r = requests.post(f"{API}/routine", json={"device_id": budget_device, "max_budget": 250})
        data = r.json()
        seen = {}
        for p in data["am"] + data["pm"]:
            seen[p["id"]] = p["price"]
        assert data["estimated_total"] == sum(seen.values())

    def test_budget_scales_up_with_budget(self, budget_device):
        r_low = requests.post(f"{API}/routine", json={"device_id": budget_device, "max_budget": 60}).json()
        r_hi = requests.post(f"{API}/routine", json={"device_id": budget_device, "max_budget": 600}).json()
        assert r_hi["estimated_total"] >= r_low["estimated_total"]

    def test_products_step_time_filter_for_swap(self):
        # Swap sheet: GET /api/products?step=cleanser&time_of_day=am
        r = requests.get(f"{API}/products", params={"step": "cleanser", "time_of_day": "am"})
        assert r.status_code == 200
        prods = r.json()["products"]
        assert len(prods) >= 2
        for p in prods:
            assert p["step"] == "cleanser"
            assert "am" in p["time_of_day"]


# ---------- Scan (Gemini) ----------
class TestScan:
    def test_scan_with_face(self, face_image_b64):
        did = f"TEST_scan_{uuid.uuid4()}"
        r = requests.post(
            f"{API}/scan",
            json={"image_base64": face_image_b64, "device_id": did},
            timeout=60,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "_id" not in data
        assert data["source"] == "scan"
        assert data["skin_type"] in ["dry", "oily", "combination", "normal", "sensitive"]
        assert data["sensitivity"] in ["low", "medium", "high"]
        # verify saved
        g = requests.get(f"{API}/profile/{did}")
        assert g.status_code == 200
        assert g.json()["source"] == "scan"

# ---------- Iteration 5: Amazon affiliate tag + Ingredient Deep Dive ----------
class TestAffiliateTag:
    def test_amazon_url_carries_env_tag(self):
        # /app/backend/.env sets AMAZON_TAG_US=AMAZON_AFFILIATE_TAG=keerthanabhas-20
        r = requests.get(f"{API}/products/srm-ordinary-niacinamide")
        assert r.status_code == 200
        p = r.json()
        amazon = next((x for x in p["retailers"] if x["name"] == "Amazon"), None)
        assert amazon is not None
        assert "tag=keerthanabhas-20" in amazon["url"], amazon["url"]
        assert amazon["url"].startswith("https://www.amazon.com/s?k=")

    def test_all_products_have_amazon_tag(self):
        r = requests.get(f"{API}/products")
        for p in r.json()["products"]:
            amazon = next((x for x in p["retailers"] if x["name"] == "Amazon"), None)
            assert amazon is not None
            assert "tag=" in amazon["url"]


# ---------- Iteration 6: Multi-region ----------
REGION_EXPECTATIONS = {
    "US": ("amazon.com", {"Sephora", "Ulta"}),
    "IN": ("amazon.in", {"Nykaa", "Tira"}),
    "UK": ("amazon.co.uk", {"Boots", "Cult Beauty"}),
    "AU": ("amazon.com.au", {"Adore Beauty", "Chemist Warehouse"}),
    "DE": ("amazon.de", {"Douglas", "Flaconi"}),
    "CA": ("amazon.ca", {"Sephora", "Shoppers Drug Mart"}),
}


class TestRegions:
    def test_list_regions(self):
        r = requests.get(f"{API}/regions")
        assert r.status_code == 200
        regions = r.json()["regions"]
        codes = {x["code"] for x in regions}
        assert codes == {"US", "IN", "UK", "AU", "DE", "CA"}
        for r_ in regions:
            for k in ("code", "label", "flag", "currency"):
                assert k in r_ and r_[k]

    @pytest.mark.parametrize("region,expected", list(REGION_EXPECTATIONS.items()))
    def test_product_region_retailers(self, region, expected):
        domain, extras = expected
        r = requests.get(f"{API}/products/srm-ordinary-niacinamide", params={"region": region})
        assert r.status_code == 200
        rets = r.json()["retailers"]
        names = [x["name"] for x in rets]
        amazon = next(x for x in rets if x["name"] == "Amazon")
        assert f"www.{domain}/s?k=" in amazon["url"], amazon["url"]
        # per-region tag empty (except US) → falls back to keerthanabhas-20
        assert "tag=keerthanabhas-20" in amazon["url"], amazon["url"]
        assert set(names) - {"Amazon"} == extras

    def test_bogus_region_falls_back_to_us(self):
        r = requests.get(f"{API}/products/srm-ordinary-niacinamide", params={"region": "BOGUS"})
        assert r.status_code == 200
        rets = r.json()["retailers"]
        amazon = next(x for x in rets if x["name"] == "Amazon")
        assert "www.amazon.com/s?k=" in amazon["url"]
        names = {x["name"] for x in rets}
        assert {"Sephora", "Ulta"}.issubset(names)

    def test_alternatives_carry_region(self):
        r = requests.get(f"{API}/products/srm-ordinary-niacinamide/alternatives", params={"region": "IN"})
        assert r.status_code == 200
        alts = r.json()["alternatives"]
        assert len(alts) >= 1
        for a in alts:
            amazon = next(x for x in a["retailers"] if x["name"] == "Amazon")
            assert "amazon.in" in amazon["url"], amazon["url"]
            names = {x["name"] for x in a["retailers"]}
            assert {"Nykaa", "Tira"}.issubset(names)

    def test_routine_region_in(self):
        did = f"TEST_region_{uuid.uuid4()}"
        requests.post(f"{API}/quiz", json={
            "device_id": did, "skin_type": "combination",
            "concerns": ["acne"], "sensitivity": "low"
        })
        r = requests.post(f"{API}/routine", json={
            "device_id": did, "max_budget": 200, "region": "IN"
        })
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["region"] == "IN"
        assert data["max_budget"] == 200
        for p in data["am"] + data["pm"]:
            amazon = next(x for x in p["retailers"] if x["name"] == "Amazon")
            assert "amazon.in" in amazon["url"], amazon["url"]
            names = {x["name"] for x in p["retailers"]}
            assert {"Nykaa", "Tira"}.issubset(names)


class TestIngredientExplain:
    def test_explain_niacinamide(self):
        r = requests.post(f"{API}/ingredient/explain", json={"ingredient": "Niacinamide"}, timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()
        # shape
        for k in ("ingredient", "summary", "what_it_does", "good_for", "watch_outs", "category", "cached_at", "key"):
            assert k in data, f"missing key {k}: {data}"
        assert "_id" not in data
        assert data["key"] == "niacinamide"
        assert data["ingredient"].lower().startswith("niacinamide")
        assert isinstance(data["summary"], str) and len(data["summary"]) > 5
        assert isinstance(data["what_it_does"], str) and len(data["what_it_does"]) > 5
        assert isinstance(data["good_for"], list)
        assert isinstance(data["watch_outs"], str)
        assert isinstance(data["category"], str) and len(data["category"]) > 0

    def test_explain_cache_returns_same_cached_at(self):
        # First call may hit LLM or cache (depends on prior run). Second call must match.
        r1 = requests.post(f"{API}/ingredient/explain", json={"ingredient": "Niacinamide"}, timeout=60)
        assert r1.status_code == 200
        first_cached_at = r1.json()["cached_at"]
        r2 = requests.post(f"{API}/ingredient/explain", json={"ingredient": "Niacinamide"}, timeout=15)
        assert r2.status_code == 200
        assert r2.json()["cached_at"] == first_cached_at, "Second call should be served from Mongo cache"

    def test_explain_case_insensitive_cache_key(self):
        r1 = requests.post(f"{API}/ingredient/explain", json={"ingredient": "Hyaluronic Acid"}, timeout=60)
        assert r1.status_code == 200
        r2 = requests.post(f"{API}/ingredient/explain", json={"ingredient": "hyaluronic acid"}, timeout=15)
        assert r2.status_code == 200
        assert r1.json()["cached_at"] == r2.json()["cached_at"]
        assert r1.json()["key"] == "hyaluronic acid"

    def test_explain_empty_ingredient_400(self):
        r = requests.post(f"{API}/ingredient/explain", json={"ingredient": ""})
        assert r.status_code == 400

    def test_explain_whitespace_only_400(self):
        r = requests.post(f"{API}/ingredient/explain", json={"ingredient": "   "})
        assert r.status_code == 400

    def test_explain_no_id_leak(self):
        r = requests.post(f"{API}/ingredient/explain", json={"ingredient": "Glycerin"}, timeout=60)
        assert r.status_code == 200
        assert "_id" not in r.json()



# ---------- Iteration 6b: price_local + currency (this iteration) ----------
class TestRegionPricing:
    """Verify per-region price_local + currency + currency_symbol shape and math."""

    def test_us_price_local_equals_usd_price(self):
        r = requests.get(f"{API}/products/cln-cerave-hydrating", params={"region": "US"})
        assert r.status_code == 200
        p = r.json()
        assert p["currency"] == "USD"
        assert p["currency_symbol"] == "$"
        assert p["price_local"] == p["price"]

    def test_in_price_local_rounded_to_10_and_symbol(self):
        # price=15 USD * 83 = 1245 -> banker-rounded to nearest 10 (1240 or 1250)
        r = requests.get(f"{API}/products/cln-cerave-hydrating", params={"region": "IN"})
        p = r.json()
        assert p["currency"] == "INR"
        assert p["currency_symbol"] == "\u20b9"  # ₹
        assert p["price_local"] in (1240, 1250)
        assert p["price_local"] % 10 == 0
        amazon = next(x for x in p["retailers"] if x["name"] == "Amazon")
        assert "amazon.in" in amazon["url"]
        assert "tag=keerthanabhas-20" in amazon["url"]

    def test_uk_price_local_gbp(self):
        # price=15 USD * 0.79 = 11.85 -> round = 12
        r = requests.get(f"{API}/products/cln-cerave-hydrating", params={"region": "UK"})
        p = r.json()
        assert p["currency"] == "GBP"
        assert p["currency_symbol"] == "\u00a3"  # £
        assert p["price_local"] == 12

    def test_au_products_list_has_price_local(self):
        r = requests.get(f"{API}/products", params={"region": "AU"})
        assert r.status_code == 200
        assert r.json()["region"] == "AU"
        prods = r.json()["products"]
        assert len(prods) > 0
        for p in prods:
            assert p["currency"] == "AUD"
            assert p["currency_symbol"] == "A$"
            assert isinstance(p["price_local"], int)
            # 1.52 fx rate
            assert p["price_local"] == round(p["price"] * 1.52)

    def test_de_and_ca_symbols(self):
        r_de = requests.get(f"{API}/products/cln-cerave-hydrating", params={"region": "DE"}).json()
        assert r_de["currency"] == "EUR" and r_de["currency_symbol"] == "\u20ac"
        r_ca = requests.get(f"{API}/products/cln-cerave-hydrating", params={"region": "CA"}).json()
        assert r_ca["currency"] == "CAD" and r_ca["currency_symbol"] == "C$"

    def test_routine_in_products_have_price_local(self):
        did = f"TEST_priced_{uuid.uuid4()}"
        requests.post(f"{API}/quiz", json={
            "device_id": did, "skin_type": "combination",
            "concerns": ["acne"], "sensitivity": "low"
        })
        r = requests.post(f"{API}/routine", json={
            "device_id": did, "max_budget": 200, "region": "IN"
        })
        assert r.status_code == 200
        data = r.json()
        assert data["region"] == "IN"
        for p in data["am"] + data["pm"]:
            assert p["currency"] == "INR"
            assert p["currency_symbol"] == "\u20b9"
            assert isinstance(p["price_local"], int)
            assert p["price_local"] % 10 == 0

    def test_alternatives_carry_price_local(self):
        r = requests.get(f"{API}/products/cln-cerave-hydrating/alternatives", params={"region": "IN"})
        assert r.status_code == 200
        for a in r.json()["alternatives"]:
            assert a["currency"] == "INR"
            assert "price_local" in a
