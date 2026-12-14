# Iteration 15: shelf type-ahead suggest (nira/live/ai + cache) and whole-shelf identify-many
import base64
import os
import time

import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
DEV = "t-dev-1"
PHOTO = "/app/test_reports/shelf_photo.jpg"


@pytest.fixture(scope="module")
def s():
    x = requests.Session()
    x.headers.update({"Content-Type": "application/json"})
    return x


# --- Type-ahead suggest (fast path) ---
class TestSuggestFast:
    def test_short_query_empty(self, s):
        r = s.get(f"{API}/shelf/suggest", params={"q": "m", "region": "US"})
        assert r.status_code == 200
        assert r.json()["results"] == []

    def test_short_query_empty_ai(self, s):
        r = s.get(f"{API}/shelf/suggest", params={"q": "m", "ai": "true", "device_id": DEV})
        assert r.status_code == 200 and r.json()["results"] == []

    def test_medicube_fast(self, s):
        t = time.time()
        r = s.get(f"{API}/shelf/suggest", params={"q": "medicube", "region": "US"}, timeout=30)
        el = time.time() - t
        assert r.status_code == 200
        res = r.json()["results"]
        print(f"fast medicube {el:.2f}s -> {[(x['source'], x['brand'], x['name']) for x in res]}")
        assert 0 < len(res) <= 10
        assert all(x["source"] in ("nira", "live") for x in res)
        assert any("medicube" in (x["brand"] + x["name"]).lower() for x in res)
        for x in res:
            assert {"brand", "name", "step", "source"} <= set(x)
        keys = [(x["brand"] + x["name"]).lower() for x in res]
        assert len(keys) == len(set(keys)), "duplicates"

    def test_nira_first(self, s):
        r = s.get(f"{API}/shelf/suggest", params={"q": "cerave", "region": "US"}, timeout=30)
        res = r.json()["results"]
        print([(x["source"], x["brand"], x["name"]) for x in res])
        srcs = [x["source"] for x in res]
        if "nira" in srcs and "live" in srcs:
            assert srcs.index("live") > max(i for i, v in enumerate(srcs) if v == "nira")

    def test_no_device_ai_returns_empty(self, s):
        r = s.get(f"{API}/shelf/suggest", params={"q": "medicube", "ai": "true"})
        assert r.status_code == 200 and r.json()["results"] == []


# --- AI suggest + server-side cache (2 identical calls, 1 LLM) ---
class TestSuggestAI:
    def test_ai_and_cache(self, s):
        params = {"q": "Medicube pore", "ai": "true", "device_id": DEV}
        t = time.time()
        r1 = s.get(f"{API}/shelf/suggest", params=params, timeout=60)
        e1 = time.time() - t
        assert r1.status_code == 200
        res1 = r1.json()["results"]
        print(f"ai first {e1:.2f}s -> {[(x['brand'], x['name'], x['step']) for x in res1]}")
        assert 0 < len(res1) <= 6
        assert all(x["source"] == "ai" for x in res1)
        t = time.time()
        r2 = s.get(f"{API}/shelf/suggest", params=params, timeout=60)
        e2 = time.time() - t
        print(f"ai second {e2:.2f}s")
        assert r2.json()["results"] == res1
        assert e2 < 1.5

    def test_fast_medicube_pore(self, s):
        r = s.get(f"{API}/shelf/suggest", params={"q": "Medicube pore", "region": "US"}, timeout=30)
        print([(x["source"], x["brand"], x["name"]) for x in r.json()["results"]])
        assert r.status_code == 200


# --- Whole-shelf photo identify (1 LLM) ---
class TestIdentifyMany:
    def test_identify_many(self, s):
        b64 = base64.b64encode(open(PHOTO, "rb").read()).decode()
        r = s.post(f"{API}/shelf/identify-many", json={"device_id": DEV, "image_base64": b64}, timeout=90)
        assert r.status_code == 200, r.text
        prods = r.json()["products"]
        print(prods)
        assert isinstance(prods, list) and len(prods) <= 12
        steps = {"cleanser", "toner", "serum", "treatment", "eye", "moisturizer", "sunscreen"}
        for p in prods:
            assert {"brand", "name", "step"} <= set(p)
            assert p["name"]
            assert p["step"] in steps
