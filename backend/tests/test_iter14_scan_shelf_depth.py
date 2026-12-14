# Iteration 14: AI scan findings, routine depth prefs, My Shelf CRUD + routine merge
import base64
import os
import uuid

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
FACE = "/tmp/face.jpg"


def _db():
    env = dict(l.strip().split("=", 1) for l in open("/app/backend/.env") if "=" in l)
    return MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]


@pytest.fixture(scope="module")
def s():
    x = requests.Session()
    x.headers.update({"Content-Type": "application/json"})
    return x


# ---- AI scan: findings structure (1 LLM call) ----
class TestScan:
    def test_scan_returns_findings(self, s):
        dev = f"TEST_scan_{uuid.uuid4().hex[:6]}"
        b64 = base64.b64encode(open(FACE, "rb").read()).decode()
        try:
            r = s.post(f"{API}/scan", json={"device_id": dev, "image_base64": b64}, timeout=120)
            assert r.status_code == 200, r.text
            d = r.json()
            print("SCAN:", d.get("skin_type"), d.get("concerns"), d.get("findings"))
            assert d["source"] == "scan"
            assert isinstance(d["findings"], list)
            for f in d["findings"]:
                assert set(["concern", "zone", "severity", "x", "y", "r", "note"]) <= set(f)
                assert 0 <= f["x"] <= 1 and 0 <= f["y"] <= 1 and 0.04 <= f["r"] <= 0.25
                assert f["severity"] in ("mild", "moderate", "marked")
            g = s.get(f"{API}/profile/{dev}").json()
            assert g["findings"] == d["findings"]
        finally:
            _db().profiles.delete_one({"device_id": dev})


# ---- Routine depth prefs -> step counts ----
class TestDepth:
    dev = f"TEST_depth_{uuid.uuid4().hex[:6]}"

    @classmethod
    def teardown_class(cls):
        _db().profiles.delete_one({"device_id": cls.dev})

    def test_depth_counts(self, s):
        r = s.post(f"{API}/quiz", json={"device_id": self.dev, "skin_type": "oily", "concerns": ["acne"], "routine_depth": "full"})
        assert r.status_code == 200
        for depth, am, pm in (("minimal", 3, 2), ("balanced", 4, 3), ("full", 5, 4)):
            p = s.patch(f"{API}/profile/{self.dev}/prefs", json={"routine_depth": depth})
            assert p.status_code == 200 and p.json()["routine_depth"] == depth
            assert s.get(f"{API}/profile/{self.dev}").json()["routine_depth"] == depth
            rt = s.post(f"{API}/routine", json={"device_id": self.dev, "budget": "mid", "region": "US"}).json()
            assert (len(rt["am"]), len(rt["pm"])) == (am, pm), (depth, [p["step"] for p in rt["am"]], [p["step"] for p in rt["pm"]])

    def test_prefs_invalid(self, s):
        assert s.patch(f"{API}/profile/{self.dev}/prefs", json={"routine_depth": "huge"}).status_code == 400
        assert s.patch(f"{API}/profile/TEST_nope_xyz/prefs", json={"routine_depth": "full"}).status_code == 404


# ---- My Shelf CRUD + verdicts + routine merge (3 LLM calls) ----
class TestShelf:
    dev = f"TEST_shelf_{uuid.uuid4().hex[:6]}"
    items = {}

    @classmethod
    def teardown_class(cls):
        db = _db()
        for it in cls.items.values():
            db.shelf.delete_one({"device_id": cls.dev, "id": it["id"]})
        db.profiles.delete_one({"device_id": cls.dev})

    def test_search(self, s):
        r = s.get(f"{API}/shelf/search", params={"q": "cerave"})
        assert r.status_code == 200
        res = r.json()["results"]
        assert len(res) > 0 and all("cerave" in x["brand"].lower() for x in res)
        assert set(["catalog_id", "brand", "name", "step"]) <= set(res[0])
        TestShelf.cerave = res[0]

    def test_add_items(self, s):
        s.post(f"{API}/quiz", json={"device_id": self.dev, "skin_type": "oily", "concerns": ["acne", "oiliness"],
                                    "sensitivity": "high", "avoid": ["fragrance"], "routine_depth": "balanced"})
        c = TestShelf.cerave
        payloads = {
            "cat": {"device_id": self.dev, "name": c["name"], "brand": c["brand"], "catalog_id": c["catalog_id"]},
            "heavy": {"device_id": self.dev, "name": "Creme Rich Perfumed Body Butter with Mineral Oil and Lanolin", "brand": "TEST_Nivea", "step": "moisturizer"},
            "eye": {"device_id": self.dev, "name": "TEST_Eye Repair Cream", "brand": "CeraVe"},
        }
        for k, pl in payloads.items():
            r = s.post(f"{API}/shelf?region=US", json=pl, timeout=90)
            assert r.status_code == 200, r.text
            d = r.json()
            print(k, d["step"], d["verdict"], d["reason"], d["time_of_day"], (d.get("alternative") or {}).get("name"))
            assert d["verdict"] in ("keep", "swap") and d["reason"]
            assert "_id" not in d
            if d["verdict"] == "swap" and d["step"] != "eye":
                assert d["alternative"] and d["alternative"]["step"] == d["step"]
            TestShelf.items[k] = d
        assert TestShelf.items["eye"]["step"] == "eye"
        lst = s.get(f"{API}/shelf/{self.dev}").json()["items"]
        assert len(lst) == 3

    def test_routine_merge(self, s):
        if not TestShelf.items:
            pytest.skip("no items")
        rt = s.post(f"{API}/routine", json={"device_id": self.dev, "budget": "mid", "region": "US"}).json()
        allp = rt["am"] + rt["pm"]
        for it in TestShelf.items.values():
            if it["verdict"] == "keep":
                own = [p for p in allp if p.get("id") == f"own-{it['id']}"]
                assert own and own[0]["owned"] is True, it["name"]
            elif it.get("alternative"):
                rep = [p for p in allp if p.get("replaces") and it["name"] in p["replaces"]]
                assert rep and rep[0]["id"] == it["alternative"]["id"] and rep[0].get("swap_reason")
        order = ["cleanser", "toner", "serum", "treatment", "eye", "moisturizer", "sunscreen"]
        for tod in ("am", "pm"):
            steps = [p["step"] for p in rt[tod]]
            assert steps == sorted(steps, key=order.index), steps
        if TestShelf.items["eye"]["verdict"] == "keep":
            assert any(p["step"] == "eye" for p in allp)

    def test_delete(self, s):
        if not TestShelf.items:
            pytest.skip("no items")
        it = TestShelf.items.pop("heavy")
        assert s.delete(f"{API}/shelf/{self.dev}/{it['id']}").json()["ok"] is True
        assert s.delete(f"{API}/shelf/{self.dev}/{it['id']}").status_code == 404
        assert len(s.get(f"{API}/shelf/{self.dev}").json()["items"]) == 2

    def test_add_empty_name(self, s):
        assert s.post(f"{API}/shelf", json={"device_id": self.dev, "name": "  "}).status_code == 400
