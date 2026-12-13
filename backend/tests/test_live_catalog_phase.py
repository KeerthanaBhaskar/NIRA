"""NIRA Phase: Live Catalog, Visual Skin Map, Smarter Quiz — backend regression tests."""
import os
import uuid
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import pytest
import requests
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def s():
    return requests.Session()


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(os.environ["MONGO_URL"])
    yield c[os.environ["DB_NAME"]]
    c.close()


@pytest.fixture(scope="module")
def dev(mongo):
    d = f"TEST_{uuid.uuid4()}"
    yield d
    mongo.profiles.delete_many({"device_id": d})
    mongo.coach_usage.delete_many({"device_id": d})


# ---- Product detail: catalog / beauty / obf ----
class TestProductDetail:
    def _check(self, p):
        for k in ("image", "live", "retailers", "review_sources"):
            assert k in p, f"missing {k}"
        assert p["image"] is None or "openbeautyfacts.org" in p["image"]
        assert isinstance(p["retailers"], list) and isinstance(p["review_sources"], list)

    def test_catalog_cerave(self, s):
        p = s.get(f"{API}/products/cln-cerave-hydrating?region=US").json()
        self._check(p)
        names = [r["name"] for r in p["retailers"]]
        assert "Amazon" in names and "Ulta" in names and "Sephora" not in names

    def test_beauty_laneige(self, s):
        p = s.get(f"{API}/products/bt-laneige-lip-mask?region=US").json()
        self._check(p)
        assert p["brand"] == "Laneige"

    def test_obf_from_trending_matches(self, s):
        tr = s.get(f"{API}/trending?region=US").json()["products"]
        assert tr, "trending empty"
        for t in tr[:3]:
            assert t["id"].startswith("obf-")
            r = s.get(f"{API}/products/{t['id']}?region=US", timeout=30)
            assert r.status_code == 200, r.text
            p = r.json()
            self._check(p)
            assert p["id"] == t["id"]
            assert p["name"] == t["name"], (p["name"], t["name"])
            assert p["brand"].lower() == t["brand"].lower()
            for ret in p["retailers"]:
                assert p["name"].split()[0].lower() in unquote_plus(ret["url"]).lower(), ret

    def test_unknown_404(self, s):
        assert s.get(f"{API}/products/nope-xyz").status_code == 404
        assert s.get(f"{API}/products/obf-0000000000000").status_code == 404


# ---- Verified stockists ----
class TestStockists:
    def test_glossier_no_amazon(self, s):
        ps = s.get(f"{API}/beauty?region=US").json()["products"]
        gl = [p for p in ps if p["brand"].lower() in ("glossier", "rare beauty", "rhode")]
        assert gl
        for p in gl:
            assert "Amazon" not in [r["name"] for r in p["retailers"]], p["id"]

    def test_every_beauty_product_has_retailer(self, s):
        for region in ("US", "IN", "UK"):
            ps = s.get(f"{API}/beauty?region={region}").json()["products"]
            empty = [p["id"] for p in ps if not p["retailers"]]
            assert not empty, f"{region}: products with no retailers {empty}"


# ---- Quiz / routine depth / avoid / tone ----
class TestQuizRoutine:
    def test_quiz_new_fields(self, s, dev):
        body = {"device_id": dev, "skin_type": "combination", "concerns": ["acne"], "sensitivity": "medium",
                "concern_zones": ["t_zone", "chin"], "avoid": ["fragrance", "strong_actives"],
                "climate": "humid", "routine_depth": "minimal", "avatar_tone": "tone_3"}
        r = s.post(f"{API}/quiz", json=body)
        assert r.status_code == 200
        g = s.get(f"{API}/profile/{dev}").json()
        for k in ("concern_zones", "avoid", "climate", "routine_depth", "avatar_tone"):
            assert g[k] == body[k]
        assert "_id" not in g

    def test_routine_minimal_and_avoid(self, s, dev):
        r = s.post(f"{API}/routine", json={"device_id": dev, "budget": "mid", "region": "US"}).json()
        assert [p["step"] for p in r["am"]] == ["cleanser", "moisturizer", "sunscreen"]
        assert [p["step"] for p in r["pm"]] == ["cleanser", "moisturizer"]
        for p in r["am"] + r["pm"]:
            ings = " ".join(p.get("ingredients", [])).lower()
            assert not any(t in ings for t in ("retinol", "salicylic", "glycolic")), p["id"]
            assert "image" in p and (p["image"] is None or "openbeautyfacts" in p["image"])

    def test_routine_budget_minimal(self, s, dev):
        r = s.post(f"{API}/routine", json={"device_id": dev, "max_budget": 60, "region": "US"}).json()
        assert len(r["am"]) == 3 and len(r["pm"]) == 2

    def test_full_depth(self, s):
        d = f"TEST_{uuid.uuid4()}"
        s.post(f"{API}/quiz", json={"device_id": d, "skin_type": "dry", "routine_depth": "bogus"})
        r = s.post(f"{API}/routine", json={"device_id": d, "budget": "mid"}).json()
        assert len(r["am"]) == 5 and len(r["pm"]) == 4
        MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].profiles.delete_many({"device_id": d})

    def test_patch_tone(self, s, dev):
        r = s.patch(f"{API}/profile/{dev}/tone", json={"avatar_tone": "tone_5"})
        assert r.status_code == 200 and r.json()["avatar_tone"] == "tone_5"
        assert s.get(f"{API}/profile/{dev}").json()["avatar_tone"] == "tone_5"

    def test_patch_tone_404(self, s):
        assert s.patch(f"{API}/profile/TEST_none_{uuid.uuid4()}/tone", json={"avatar_tone": "tone_1"}).status_code == 404


# ---- Beauty ----
class TestBeauty:
    def test_categories(self, s):
        d = s.get(f"{API}/beauty?region=US").json()
        ids = [c if isinstance(c, str) else c.get("id") for c in d["categories"]]
        # iteration 12: skincare-first tints only (no concealer/brow/lash)
        assert ids == ["skin_tint", "tinted_spf", "cheek", "powder", "lip_treatment"]

    def test_tinted_spf(self, s):
        ps = s.get(f"{API}/beauty?region=US&category=tinted_spf").json()["products"]
        assert ps and all(p["category"] == "tinted_spf" for p in ps)

    def test_in_region_lakme(self, s):
        ps = s.get(f"{API}/beauty?region=IN").json()["products"]
        assert any("Lakm" in p["brand"] for p in ps)
        us = s.get(f"{API}/beauty?region=US").json()["products"]
        assert not any("Lakm" in p["brand"] for p in us)


# ---- Coach + weather ----
class TestCoachWeather:
    def test_coach_answer(self, s, dev):
        r = s.post(f"{API}/coach/ask", json={"device_id": dev, "question": "Is niacinamide ok for me?"}, timeout=60)
        assert r.status_code == 200, r.text
        assert len(r.json()["answer"]) > 10

    def test_coach_rate_limit(self, s, mongo):
        d = f"TEST_rl_{uuid.uuid4()}"
        now = datetime.now(timezone.utc)
        mongo.coach_usage.insert_many([{"device_id": d, "at": now} for _ in range(20)])
        try:
            r = s.post(f"{API}/coach/ask", json={"device_id": d, "question": "hi"}, timeout=30)
            assert r.status_code == 429
        finally:
            mongo.coach_usage.delete_many({"device_id": d})

    def test_weather_tip(self, s):
        r = s.post(f"{API}/weather/tip", json={"lat": 40.71, "lon": -74.0}, timeout=30)
        assert r.status_code == 200
        assert {"headline", "body", "icon"} <= set(r.json().keys())


# ---- Iteration 11 additions: stockists, images, IN filter, Bioderma trending ----
class TestIter11:
    def test_rhode_sephora_official(self, s):
        ps = s.get(f"{API}/beauty?region=US").json()["products"]
        rh = [p for p in ps if p["brand"].lower() == "rhode"]
        assert rh, "no rhode products"
        for p in rh:
            names = [r["name"] for r in p["retailers"]]
            assert "Sephora" in names and any("fficial" in n for n in names), (p["id"], names)

    def test_no_stock_photos_anywhere(self, s):
        bad = []
        for url in (f"{API}/products?region=US", f"{API}/beauty?region=US", f"{API}/trending?region=US"):
            for p in s.get(url).json()["products"]:
                img = p.get("image") or ""
                if any(x in img for x in ("unsplash", "pexels")):
                    bad.append(p["id"])
        assert not bad, bad

    def test_in_tinted_spf(self, s):
        d = s.get(f"{API}/beauty?region=IN&category=tinted_spf").json()
        assert d["region"] == "IN"
        for p in d["products"]:
            assert p["category"] == "tinted_spf"
            assert p.get("currency") == "INR"

    def test_bioderma_trending_detail(self, s):
        tr = s.get(f"{API}/trending?region=US").json()["products"]
        bio = [t for t in tr if "bioderma" in t["brand"].lower()]
        if not bio:
            pytest.skip("Bioderma not in this week's trending")
        for t in bio:
            p = s.get(f"{API}/products/{t['id']}?region=US", timeout=30).json()
            assert p["name"] == t["name"]
            # same packshot (OBF detail uses 400px, rail uses 200px rendition)
            assert p["image"].rsplit(".", 2)[0] == t["image"].rsplit(".", 2)[0]
            for r in p["retailers"]:
                assert "bioderma" in unquote_plus(r["url"]).lower()
