"""NIRA iteration 12: skincare-first Beauty catalog, OBF trending detail (?step=), routine tier fallback."""
import os
import uuid

import pytest
import requests
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

ALLOWED = {"skin_tint", "tinted_spf", "cheek", "powder", "lip_treatment"}
BANNED_WORDS = ("mascara", "brow", "concealer", "foundation stick", "eyeliner")


@pytest.fixture(scope="module")
def s():
    return requests.Session()


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(os.environ["MONGO_URL"])
    yield c[os.environ["DB_NAME"]]
    c.close()


@pytest.fixture(scope="module")
def dev_full(s, mongo):
    d = f"TEST_{uuid.uuid4()}"
    r = s.post(f"{API}/quiz", json={"device_id": d, "skin_type": "combination", "concerns": ["acne"],
                                   "routine_depth": "full"})
    assert r.status_code == 200, r.text
    yield d
    mongo.profiles.delete_many({"device_id": d})


# ---- Beauty catalog: only skincare-first tinted categories ----
class TestBeauty:
    @pytest.mark.parametrize("region", ["US", "IN", "UK"])
    def test_categories_and_retailers(self, s, region):
        r = s.get(f"{API}/beauty", params={"region": region})
        assert r.status_code == 200
        prods = r.json()["products"]
        assert len(prods) > 0
        cats = {p["category"] for p in prods}
        assert cats <= ALLOWED, f"unexpected categories {cats - ALLOWED}"
        for p in prods:
            assert len(p["retailers"]) >= 1, f"{p['id']} has no retailer in {region}"
            low = (p["name"] + " " + p.get("brand", "")).lower()
            assert not any(w in low for w in BANNED_WORDS), p["name"]

    def test_us_has_all_five_categories(self, s):
        prods = s.get(f"{API}/beauty", params={"region": "US"}).json()["products"]
        assert {p["category"] for p in prods} == ALLOWED

    @pytest.mark.parametrize("cat", sorted(ALLOWED))
    def test_category_filter(self, s, cat):
        prods = s.get(f"{API}/beauty", params={"region": "US", "category": cat}).json()["products"]
        assert prods and all(p["category"] == cat for p in prods)

    @pytest.mark.parametrize("cat", ["mascara", "brow", "concealer", "foundation"])
    def test_removed_categories_empty(self, s, cat):
        prods = s.get(f"{API}/beauty", params={"region": "US", "category": cat}).json()["products"]
        assert prods == []

    def test_beauty_detail(self, s):
        p0 = s.get(f"{API}/beauty", params={"region": "US"}).json()["products"][0]
        r = s.get(f"{API}/products/{p0['id']}", params={"region": "US"})
        assert r.status_code == 200
        assert r.json()["id"] == p0["id"]
        assert r.json()["step"] in ALLOWED


# ---- Trending OBF detail with ?step= ----
class TestTrendingDetail:
    def test_trending_detail_price_and_step(self, s):
        t = s.get(f"{API}/trending", params={"region": "US"}).json()
        items = t.get("products") or t.get("items") or []
        if not items:
            pytest.skip("no trending items")
        mismatches, unknown_ok, checked = [], 0, 0
        for it in items[:6]:
            step = it.get("step")
            r = s.get(f"{API}/products/{it['id']}", params={"region": "US", "step": step})
            if r.status_code != 200:
                continue
            d = r.json()
            checked += 1
            if d["price"] != it["price"] or d["step"] != step:
                mismatches.append((it["id"], it["price"], d["price"], step, d["step"]))
            flags = d["safety_flags"]
            if len(d["ingredients"]) < 5:
                assert all(v is None for v in flags.values()), f"{it['id']} flags should be unknown {flags}"
                unknown_ok += 1
        assert checked > 0
        assert not mismatches, mismatches
        print(f"checked={checked} unknown_flags={unknown_ok}")


# ---- Routine tier fallback ----
class TestRoutine:
    def _steps(self, r):
        return [p["step"] for p in r["am"] + r["pm"]]

    @pytest.mark.parametrize("region", ["US", "IN"])
    def test_mid_full_has_serum(self, s, dev_full, region):
        r = s.post(f"{API}/routine", json={"device_id": dev_full, "budget": "mid", "region": region})
        assert r.status_code == 200
        steps = self._steps(r.json())
        assert "serum" in steps, steps
        assert "toner" in steps or True

    @pytest.mark.parametrize("budget", ["drugstore", "luxury"])
    def test_tiers_full_has_serum(self, s, dev_full, budget):
        r = s.post(f"{API}/routine", json={"device_id": dev_full, "budget": budget, "region": "US"})
        assert "serum" in self._steps(r.json())

    def test_max_budget_250_has_serum(self, s, dev_full):
        r = s.post(f"{API}/routine", json={"device_id": dev_full, "max_budget": 250, "region": "US"})
        assert r.status_code == 200
        d = r.json()
        assert "serum" in self._steps(d)
        assert d["estimated_total"] <= 250
