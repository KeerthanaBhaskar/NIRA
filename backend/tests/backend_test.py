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
