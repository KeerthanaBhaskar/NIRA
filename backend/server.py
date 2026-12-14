import asyncio
from datetime import timedelta
from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import json
import logging
import uuid
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone

from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

from catalog import find_by_id, filter_products, _BASE_PRODUCTS
from regions import list_regions, normalize_region
from live_products import get_trending, _DEFAULT_STEP_PRICE as STEP_PRICE_USD
from beauty import filter_beauty, find_beauty_by_id, all_seed, categories_in
from live_catalog import warm as warm_live_catalog, fetch_obf_product, search_obf
import re
from regions import stockists_for, review_sources_for, convert_price, region_meta
from weather import fetch_weather, build_tip

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

app = FastAPI()
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------- Models ----------
class SkinProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    skin_type: str  # dry, oily, combination, normal, sensitive
    concerns: List[str] = []  # acne, hyperpigmentation, dryness, wrinkles, redness, oiliness, dullness, dehydration
    sensitivity: str = "low"  # low, medium, high
    age_range: Optional[str] = None
    source: str = "quiz"  # scan or quiz
    notes: Optional[str] = None
    concern_zones: List[str] = []  # forehead, t_zone, cheeks, chin, under_eyes, around_mouth
    avoid: List[str] = []  # fragrance, essential_oils, alcohol, strong_actives
    climate: Optional[str] = None  # humid, dry, temperate, cold, varies
    routine_depth: str = "full"  # minimal, balanced, full
    avatar_tone: Optional[str] = None  # tone_1..tone_6
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ScanRequest(BaseModel):
    image_base64: str
    device_id: str


class QuizAnswers(BaseModel):
    device_id: str
    skin_type: str
    concerns: List[str] = []
    sensitivity: str = "low"
    age_range: Optional[str] = None
    concern_zones: List[str] = []
    avoid: List[str] = []
    climate: Optional[str] = None
    routine_depth: str = "full"
    avatar_tone: Optional[str] = None


class ToneUpdate(BaseModel):
    avatar_tone: str


class PrefsUpdate(BaseModel):
    routine_depth: Optional[str] = None
    avatar_tone: Optional[str] = None


class ShelfIdentify(BaseModel):
    device_id: str
    image_base64: str


class ShelfItemIn(BaseModel):
    device_id: str
    name: str
    brand: str = ""
    step: Optional[str] = None
    catalog_id: Optional[str] = None
    source: str = "typed"  # typed | photo


class RoutineRequest(BaseModel):
    device_id: str
    budget: str = "mid"  # drugstore, mid, luxury (used when max_budget is not set)
    max_budget: Optional[int] = None  # explicit dollar cap for the whole routine
    region: str = "US"


class SavedRoutine(BaseModel):
    device_id: str
    budget: str
    am_products: List[str]
    pm_products: List[str]
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IngredientExplainRequest(BaseModel):
    ingredient: str


class WeatherTipRequest(BaseModel):
    lat: float
    lon: float


class CoachAskRequest(BaseModel):
    device_id: str
    question: str
    context: Optional[Dict[str, Any]] = None  # product/profile hints


# ---------- Helpers ----------
def _serialize(doc: dict) -> dict:
    if not doc:
        return doc
    doc.pop("_id", None)
    if isinstance(doc.get("created_at"), datetime):
        doc["created_at"] = doc["created_at"].isoformat()
    if isinstance(doc.get("updated_at"), datetime):
        doc["updated_at"] = doc["updated_at"].isoformat()
    return doc


ROUTINE_STEPS = {
    "minimal": (["cleanser", "moisturizer", "sunscreen"], ["cleanser", "moisturizer"]),
    "balanced": (["cleanser", "serum", "moisturizer", "sunscreen"], ["cleanser", "serum", "moisturizer"]),
    "full": (["cleanser", "toner", "serum", "moisturizer", "sunscreen"], ["cleanser", "toner", "serum", "moisturizer"]),
}
ESSENTIAL_OIL_TERMS = ("essential oil", "lavender", "limonene", "linalool", "citrus", "peppermint", "eucalyptus")
STRONG_ACTIVE_TERMS = ("retinol", "retinal", "tretinoin", "glycolic", "salicylic", "lactic", "mandelic")
COACH_LIMIT_PER_HOUR = 20


def _steps_for(profile: dict):
    return ROUTINE_STEPS.get(profile.get("routine_depth") or "full", ROUTINE_STEPS["full"])


def _avoid_ok(p: dict, avoid: List[str]) -> bool:
    ings = " ".join(p.get("ingredients", [])).lower()
    flags = p.get("safety_flags", {})
    if "fragrance" in avoid and not flags.get("fragrance_free", True):
        return False
    if "alcohol" in avoid and not flags.get("alcohol_free", True):
        return False
    if "essential_oils" in avoid and any(t in ings for t in ESSENTIAL_OIL_TERMS):
        return False
    if "strong_actives" in avoid and any(t in ings for t in STRONG_ACTIVE_TERMS):
        return False
    return True


def _fit_score(p: dict, profile: dict) -> int:
    keys = [profile.get("skin_type", "normal")] + (profile.get("concerns") or [])
    score = sum(1 for k in keys if k in p["suits"] or k in p["targets"])
    climate = profile.get("climate")
    if climate == "humid" and ("oily" in p["suits"] or "combination" in p["suits"]):
        score += 1
    if climate in ("dry", "cold") and "dry" in p["suits"]:
        score += 1
    return score


def _pool(step: str, tod: str, region: str, profile: dict, tier: Optional[str] = None) -> List[dict]:
    picks = filter_products(step=step, tier=tier, time_of_day=tod, region=region)
    safe = [p for p in picks if _avoid_ok(p, profile.get("avoid") or [])]
    return safe or picks


def build_routine(profile: dict, tier: str, region: str = "US") -> Dict[str, List[dict]]:
    am_steps, pm_steps = _steps_for(profile)
    out = {"am": [], "pm": []}
    for tod, steps in (("am", am_steps), ("pm", pm_steps)):
        for step in steps:
            picks = _pool(step, tod, region, profile, tier=tier) or _pool(step, tod, region, profile)
            picks.sort(key=lambda p: (-_fit_score(p, profile), not p.get("live")))
            if picks:
                out[tod].append(picks[0])
    return out


def _routine_total(am: List[dict], pm: List[dict]) -> int:
    seen: dict[str, int] = {}
    for p in am + pm:
        seen[p["id"]] = p["price"]
    return sum(seen.values())


def build_routine_by_budget(profile: dict, max_budget: int, region: str = "US") -> Dict[str, List[dict]]:
    """Pick a routine across all tiers that fits max_budget and scales the
    tier of each pick to the budget. We favour concern-match, then prefer
    products priced near max_budget/steps. If still over budget we greedily
    swap the priciest step for a cheaper option."""
    am_steps, pm_steps = _steps_for(profile)
    total_steps = len(am_steps) + len(pm_steps)
    target_step_price = max(1, max_budget / total_steps)

    def _candidates(step: str, tod: str) -> List[dict]:
        picks = _pool(step, tod, region, profile)
        # Best fit first, live-verified next, then closest to the step's
        # fair share of the budget.
        picks.sort(key=lambda p: (-_fit_score(p, profile), not p.get("live"), abs(p["price"] - target_step_price)))
        return picks

    am_state = [{"lst": _candidates(s, "am"), "idx": 0, "step": s, "time": "am"} for s in am_steps]
    pm_state = [{"lst": _candidates(s, "pm"), "idx": 0, "step": s, "time": "pm"} for s in pm_steps]
    all_states = am_state + pm_state

    def _pick(s):
        return s["lst"][s["idx"]] if s["lst"] else None

    def _current_lists():
        am = [_pick(s) for s in am_state if s["lst"]]
        pm = [_pick(s) for s in pm_state if s["lst"]]
        return am, pm

    for _ in range(120):
        am_pick, pm_pick = _current_lists()
        total = _routine_total(am_pick, pm_pick)
        if total <= max_budget:
            break
        best = None  # (state, new_idx, savings)
        for s in all_states:
            if not s["lst"]:
                continue
            cur_price = s["lst"][s["idx"]]["price"]
            for j in range(len(s["lst"])):
                if j == s["idx"]:
                    continue
                candidate_price = s["lst"][j]["price"]
                if candidate_price < cur_price:
                    savings = cur_price - candidate_price
                    if not best or savings > best[2]:
                        best = (s, j, savings)
                    break
        if not best:
            break
        best[0]["idx"] = best[1]

    am_pick, pm_pick = _current_lists()
    return {"am": am_pick, "pm": pm_pick}


# ---------- Endpoints ----------
@api_router.get("/")
async def root():
    return {"message": "NIRA Skincare API", "ok": True}


@api_router.get("/regions")
async def get_regions():
    return {"regions": list_regions()}


@api_router.get("/trending")
async def trending(region: str = "US"):
    """Weekly-refreshed 'Trending in your region' rail, powered by
    Open Beauty Facts (ODbL)."""
    return await get_trending(db, region)


@api_router.get("/beauty")
async def beauty_list(
    region: str = "US",
    category: Optional[str] = None,
    coverage: Optional[str] = None,
    finish: Optional[str] = None,
    skin_type: Optional[str] = None,
    concerns: Optional[str] = None,
):
    return {
        "region": normalize_region(region),
        "categories": categories_in(region),
        "products": filter_beauty(region=region, category=category, coverage=coverage, finish=finish,
                                  skin_type=skin_type, concerns=(concerns or "").split(",") if concerns else None),
    }


@api_router.get("/beauty/{product_id}")
async def beauty_detail(product_id: str, region: str = "US"):
    p = find_beauty_by_id(product_id, region=region)
    if not p:
        raise HTTPException(404, "Beauty product not found")
    return p


@api_router.post("/weather/tip")
async def weather_tip(req: WeatherTipRequest):
    w = await fetch_weather(req.lat, req.lon)
    if not w:
        raise HTTPException(502, "Weather service unavailable")
    return build_tip(w)


@api_router.post("/coach/ask")
async def coach_ask(req: CoachAskRequest):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(500, "LLM key missing")
    question = (req.question or "").strip()[:600]
    if not question:
        raise HTTPException(400, "Question required")
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    used = await db.coach_usage.count_documents({"device_id": req.device_id, "at": {"$gte": since}})
    if used >= COACH_LIMIT_PER_HOUR:
        raise HTTPException(429, "You've asked a lot this hour — NIRA needs a short breather. Try again soon.")
    usage = await db.coach_usage.insert_one({"device_id": req.device_id, "at": datetime.now(timezone.utc)})
    profile = await db.profiles.find_one({"device_id": req.device_id}, {"_id": 0}) or {}
    skin = profile.get("skin_type", "normal")
    concerns = ", ".join(profile.get("concerns", []) or []) or "none"
    zones = ", ".join(profile.get("concern_zones", []) or []) or "not specified"
    avoid = ", ".join(profile.get("avoid", []) or []) or "nothing specific"
    climate = profile.get("climate") or "unknown"
    ctx = req.context or {}
    product_ctx = ""
    if ctx.get("product_name"):
        product_ctx = f"\nUser is asking about: {ctx['product_name']} by {ctx.get('brand','')} (key ingredients: {', '.join(ctx.get('key_ingredients', []) or [])})."

    system = (
        "You are NIRA, a calm skincare coach. Reply in warm, plain English — one tight paragraph (≤80 words), "
        "no lists unless asked, no clinical jargon. Reference the user's skin profile when relevant. "
        "If a question is unsafe (e.g. mixing retinol with AHA/BHA, pregnancy risks), gently flag it. "
        "After the paragraph, propose 3 short follow-up chips (≤5 words each) as STRICT JSON. "
        "Return JSON ONLY: {\"answer\": \"...\", \"follow_ups\": [\"...\", \"...\", \"...\"]}."
    )
    user_text = (
        f"User skin: {skin}. Concerns: {concerns}. Concern zones: {zones}. Avoids: {avoid}. "
        f"Climate: {climate}.{product_ctx}\n\nQuestion: {question}"
    )
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY, session_id=f"coach-{req.device_id}-{uuid.uuid4()}",
        system_message=system,
    ).with_model("gemini", "gemini-2.5-flash")
    try:
        raw = await chat.send_message(UserMessage(text=user_text))
    except Exception as e:
        await db.coach_usage.delete_one({"_id": usage.inserted_id})
        raise HTTPException(502, f"Coach unavailable: {e}")
    text = str(raw).strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    if "{" in text and "}" in text:
        text = text[text.index("{") : text.rindex("}") + 1]
    try:
        parsed = json.loads(text)
    except Exception:
        parsed = {"answer": str(raw)[:400], "follow_ups": []}
    return {
        "answer": parsed.get("answer", ""),
        "follow_ups": (parsed.get("follow_ups") or [])[:3],
    }


@api_router.get("/products")
async def list_products(
    step: Optional[str] = None,
    tier: Optional[str] = None,
    time_of_day: Optional[str] = None,
    region: str = "US",
):
    return {
        "region": normalize_region(region),
        "products": filter_products(step=step, tier=tier, time_of_day=time_of_day, region=region),
    }


@api_router.get("/products/{product_id}")
async def get_product(product_id: str, region: str = "US", step: Optional[str] = None):
    p = find_by_id(product_id, region=region) or find_beauty_by_id(product_id, region=region)
    if p:
        return p
    if product_id.startswith("obf-"):
        p = await _obf_detail(product_id[4:], region, step)
        if p:
            return p
    raise HTTPException(404, "Product not found")


async def _obf_detail(code: str, region: str, step: Optional[str] = None) -> Optional[dict]:
    """Detail view for a trending product straight from its live OBF record."""
    rec = await fetch_obf_product(code)
    if not rec:
        return None
    region = normalize_region(region)
    meta = region_meta(region)
    name = rec["obf_name"]
    stockists = stockists_for(rec["brand"], name, region)
    usd = STEP_PRICE_USD.get(step or "", 18)
    joined = " ".join(rec["ingredients"]).lower()
    known = len(rec["ingredients"]) >= 5
    return {
        "id": f"obf-{code}", "name": name, "brand": rec["brand"], "step": step or "trending", "tier": "live",
        "price": usd, "price_local": convert_price(usd, region), "currency": meta["currency"],
        "currency_symbol": meta["currency_symbol"], "price_estimated": True,
        "time_of_day": ["am", "pm"], "suits": [], "targets": [], "image": rec["image"],
        "image_source": "Open Beauty Facts", "source_url": rec["source_url"], "live": True,
        "why_it_fits": "Trending with shoppers in your region this week. Check the ingredient list against your sensitivities before buying.",
        "key_ingredients": rec["ingredients"][:3], "ingredients": rec["ingredients"],
        "ingredients_source": "Open Beauty Facts" if rec["ingredients"] else None,
        # Without a usable ingredient list we can't vouch for anything — report unknown.
        "safety_flags": {
            "pregnancy_safe": (not any(t in joined for t in ("retinol", "salicylic"))) if known else None,
            "fragrance_free": (not any(t in joined for t in ("parfum", "fragrance"))) if known else None,
            "alcohol_free": ("alcohol denat" not in joined) if known else None,
        },
        "retailers": stockists,
        "review_sources": review_sources_for(rec["brand"], name, region, stockists),
    }


@api_router.get("/products/{product_id}/alternatives")
async def alternatives(product_id: str, tier: Optional[str] = None, region: str = "US"):
    p = find_by_id(product_id, region=region)
    if not p:
        return {"alternatives": []}
    alt = filter_products(step=p["step"], tier=tier or p["tier"], time_of_day=p["time_of_day"][0], region=region)
    alt = [x for x in alt if x["id"] != product_id]
    return {"alternatives": alt}


CONCERN_KEYS = {"acne", "hyperpigmentation", "dryness", "wrinkles", "redness", "oiliness", "dullness",
                "dehydration", "large_pores", "dark_spots", "texture", "sun_damage"}
ZONE_KEYS = {"forehead", "t_zone", "cheeks", "under_eyes", "around_mouth", "chin"}


def _clean_findings(raw) -> List[dict]:
    out = []
    for f in raw if isinstance(raw, list) else []:
        try:
            if f.get("concern") not in CONCERN_KEYS:
                continue
            out.append({
                "concern": f["concern"],
                "zone": f.get("zone") if f.get("zone") in ZONE_KEYS else "cheeks",
                "severity": f.get("severity") if f.get("severity") in ("mild", "moderate", "marked") else "mild",
                "x": min(max(float(f.get("x", 0.5)), 0.0), 1.0),
                "y": min(max(float(f.get("y", 0.5)), 0.0), 1.0),
                "r": min(max(float(f.get("r", 0.1)), 0.04), 0.25),
                "note": str(f.get("note") or "")[:120],
            })
        except (TypeError, ValueError):
            continue
    return out[:6]


def _parse_json(raw) -> Optional[dict]:
    text = str(raw).strip().strip("`")
    if text.lower().startswith("json"):
        text = text[4:]
    if "{" not in text:
        return None
    try:
        return json.loads(text[text.index("{"): text.rindex("}") + 1])
    except Exception:
        return None


async def _rate_ok(device_id: str, kind: str, limit: int) -> bool:
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    used = await db.ai_usage.count_documents({"device_id": device_id, "kind": kind, "at": {"$gte": since}})
    if used >= limit:
        return False
    await db.ai_usage.insert_one({"device_id": device_id, "kind": kind, "at": datetime.now(timezone.utc)})
    return True


@api_router.post("/scan")
async def analyze_scan(req: ScanRequest):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(500, "LLM key missing")

    system = (
        "You are a dermatology-trained skincare analyst. Given a face photo, "
        "return ONLY strict JSON with keys: skin_type (one of dry|oily|combination|normal|sensitive), "
        "concerns (subset of [acne, hyperpigmentation, dryness, wrinkles, redness, oiliness, dullness, "
        "dehydration, large_pores, dark_spots, texture, sun_damage]), sensitivity (low|medium|high), "
        "notes (one short, kind sentence to the user), "
        "findings (array, max 6, only things genuinely visible) of objects: "
        "{concern (one of the concerns list), zone (forehead|t_zone|cheeks|under_eyes|around_mouth|chin), "
        "severity (mild|moderate|marked), x, y (centre of the area as fractions 0-1 of image width/height), "
        "r (radius as a fraction 0.04-0.25 of image width), note (max 12 words, plain language, e.g. 'A few small breakouts along the chin')}. "
        "No prose, only JSON."
    )
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"scan-{req.device_id}-{uuid.uuid4()}",
        system_message=system,
    ).with_model("gemini", "gemini-2.5-flash")

    image = ImageContent(image_base64=req.image_base64)
    msg = UserMessage(
        text="Analyze this face photo and return the JSON only.",
        file_contents=[image],
    )

    try:
        raw = await chat.send_message(msg)
    except Exception as e:
        logger.exception("LLM scan failed")
        raise HTTPException(502, f"AI analysis failed: {str(e)}")

    text = str(raw).strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
        text = text.strip("`").strip()
    # trim to JSON object
    if "{" in text and "}" in text:
        text = text[text.index("{") : text.rindex("}") + 1]

    try:
        parsed = json.loads(text)
    except Exception:
        logger.warning("Fallback parse. Raw: %s", raw)
        parsed = {
            "skin_type": "normal",
            "concerns": ["dullness"],
            "sensitivity": "low",
            "notes": "We could not read the image clearly — using a balanced baseline.",
        }

    findings = _clean_findings(parsed.get("findings"))
    profile = SkinProfile(
        skin_type=parsed.get("skin_type", "normal") if parsed.get("skin_type") in {"dry", "oily", "combination", "normal", "sensitive"} else "normal",
        concerns=[c for c in parsed.get("concerns", []) if c in CONCERN_KEYS],
        sensitivity=parsed.get("sensitivity", "low") if parsed.get("sensitivity") in {"low", "medium", "high"} else "low",
        notes=parsed.get("notes"),
        source="scan",
    )
    doc = profile.dict()
    # Keep quiz-only preferences (avoid list, climate, depth, tone) on re-scan.
    for k in ("avoid", "climate", "routine_depth", "avatar_tone"):
        doc.pop(k, None)
    doc["findings"] = findings
    doc["concern_zones"] = list(dict.fromkeys(f["zone"] for f in findings))
    doc["device_id"] = req.device_id
    await db.profiles.update_one({"device_id": req.device_id}, {"$set": doc}, upsert=True)
    return _serialize(doc)


@api_router.post("/quiz")
async def submit_quiz(q: QuizAnswers):
    profile = SkinProfile(
        skin_type=q.skin_type,
        concerns=q.concerns,
        sensitivity=q.sensitivity,
        age_range=q.age_range,
        concern_zones=q.concern_zones,
        avoid=q.avoid,
        climate=q.climate,
        routine_depth=q.routine_depth if q.routine_depth in ROUTINE_STEPS else "full",
        avatar_tone=q.avatar_tone,
        source="quiz",
    )
    doc = profile.dict()
    doc["findings"] = []
    doc["device_id"] = q.device_id
    await db.profiles.update_one({"device_id": q.device_id}, {"$set": doc}, upsert=True)
    return _serialize(doc)


@api_router.get("/profile/{device_id}")
async def get_profile(device_id: str):
    doc = await db.profiles.find_one({"device_id": device_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "No profile yet")
    return _serialize(doc)


@api_router.patch("/profile/{device_id}/tone")
async def update_tone(device_id: str, body: ToneUpdate):
    res = await db.profiles.update_one({"device_id": device_id}, {"$set": {"avatar_tone": body.avatar_tone}})
    if res.matched_count == 0:
        raise HTTPException(404, "No profile yet")
    return {"ok": True, "avatar_tone": body.avatar_tone}


@api_router.patch("/profile/{device_id}/prefs")
async def update_prefs(device_id: str, body: PrefsUpdate):
    upd = {}
    if body.routine_depth in ROUTINE_STEPS:
        upd["routine_depth"] = body.routine_depth
    if body.avatar_tone:
        upd["avatar_tone"] = body.avatar_tone
    if not upd:
        raise HTTPException(400, "Nothing to update")
    res = await db.profiles.update_one({"device_id": device_id}, {"$set": upd})
    if res.matched_count == 0:
        raise HTTPException(404, "No profile yet")
    return {"ok": True, **upd}


# ---------------- My Shelf: products the user already owns ----------------
SHELF_STEPS = ["cleanser", "toner", "serum", "treatment", "eye", "moisturizer", "sunscreen"]
STEP_KEYWORDS = [
    ("sunscreen", ("spf", "sunscreen", "sun screen", "uv ", "anthelios")),
    ("eye", ("eye",)),
    ("cleanser", ("cleanser", "wash", "micellar", "cleansing", "foam")),
    ("toner", ("toner", "tonic", "essence", "mist", " pad")),
    ("serum", ("serum", "ampoule", "niacinamide", "vitamin c", "hyaluronic", "%")),
    ("treatment", ("retinol", "retinal", "spot", "peel", "exfoliant", "aha", "bha", "acid")),
    ("moisturizer", ("cream", "moistur", "lotion", "gel", "balm", "night")),
]


def _guess_step(text: str) -> str:
    t = " " + text.lower()
    for step, words in STEP_KEYWORDS:
        if any(w in t for w in words):
            return step
    return "serum"


def _search_catalog(q: str, region: str) -> List[dict]:
    words = [w for w in q.lower().split() if w]
    if not words:
        return []
    pool = filter_products(region=region) + filter_beauty(region=region)
    hits = []
    for p in pool:
        hay = f"{p['brand']} {p['name']}".lower()
        score = sum(1 for w in words if w in hay)
        if score == len(words):
            hits.append(p)
    return hits[:8]


async def _review_item(item: dict, profile: dict, others: List[dict]) -> dict:
    """AI verdict for one owned product against the user's skin profile."""
    fallback = {"verdict": "keep", "reason": "Looks like a reasonable fit — keep using it while we learn more about your skin.",
                "time_of_day": ["am", "pm"] if item["step"] != "sunscreen" else ["am"], "key_ingredients": []}
    if not EMERGENT_LLM_KEY:
        return fallback
    system = (
        "You are a calm, honest skincare advisor. Judge whether ONE product the user already owns suits their skin. "
        "Return STRICT JSON: {verdict: 'keep' or 'swap', reason (max 28 words, warm, specific, second person), "
        "time_of_day (array of 'am'/'pm' when to use it), key_ingredients (array of up to 3 notable actives)}. "
        "Say 'swap' only if it is a poor match (e.g. heavy cream on oily acne skin, fragrance for sensitive skin, "
        "clashing actives with their other products, or poorly rated). Otherwise 'keep'."
    )
    shelf = "; ".join(f"{o['brand']} {o['name']} ({o['step']})" for o in others) or "nothing else"
    prompt = (
        f"Skin type: {profile.get('skin_type', 'normal')}. Concerns: {', '.join(profile.get('concerns') or []) or 'none'}. "
        f"Avoids: {', '.join(profile.get('avoid') or []) or 'nothing'}. Other products they use: {shelf}.\n"
        f"Product to judge: {item['brand']} {item['name']} (step: {item['step']})."
    )
    try:
        chat = LlmChat(api_key=EMERGENT_LLM_KEY, session_id=f"shelf-{uuid.uuid4()}", system_message=system).with_model("gemini", "gemini-2.5-flash")
        parsed = _parse_json(await chat.send_message(UserMessage(text=prompt))) or {}
    except Exception:
        logger.exception("shelf review failed")
        return fallback
    tod = [t for t in parsed.get("time_of_day", []) if t in ("am", "pm")] or fallback["time_of_day"]
    return {
        "verdict": "swap" if parsed.get("verdict") == "swap" else "keep",
        "reason": str(parsed.get("reason") or fallback["reason"])[:240],
        "time_of_day": tod,
        "key_ingredients": [str(k) for k in parsed.get("key_ingredients", [])][:3],
    }


def _best_alternative(item: dict, profile: dict, region: str) -> Optional[dict]:
    if item["step"] not in ROUTINE_STEPS["full"][0] + ROUTINE_STEPS["full"][1]:
        return None
    tod = item["time_of_day"][0] if item.get("time_of_day") else "am"
    picks = [p for p in _pool(item["step"], tod, region, profile) if p["name"].lower() != item["name"].lower()]
    picks.sort(key=lambda p: (-_fit_score(p, profile), not p.get("live"), p["price"]))
    return picks[0] if picks else None


async def _shelf_with_alts(device_id: str, region: str) -> List[dict]:
    items = await db.shelf.find({"device_id": device_id}, {"_id": 0}).sort("created_at", 1).to_list(50)
    for it in items:
        it["alternative"] = find_by_id(it["alternative_id"], region=region) if it.get("alternative_id") else None
    return items


@api_router.post("/shelf/identify")
async def shelf_identify(req: ShelfIdentify):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(500, "LLM key missing")
    if not await _rate_ok(req.device_id, "shelf_identify", 30):
        raise HTTPException(429, "Too many photos this hour — try typing the name instead.")
    system = (
        "Read the skincare product in the photo. Return STRICT JSON: {brand, name (product name without brand), "
        "step (cleanser|toner|serum|treatment|eye|moisturizer|sunscreen), found (true if a skincare product is clearly visible)}."
    )
    chat = LlmChat(api_key=EMERGENT_LLM_KEY, session_id=f"shelfid-{uuid.uuid4()}", system_message=system).with_model("gemini", "gemini-2.5-flash")
    try:
        raw = await chat.send_message(UserMessage(text="Identify this product. JSON only.", file_contents=[ImageContent(image_base64=req.image_base64)]))
    except Exception as e:
        logger.exception("shelf identify failed")
        raise HTTPException(502, f"Couldn't read the photo: {e}")
    parsed = _parse_json(raw) or {}
    found = bool(parsed.get("found")) and bool(parsed.get("name"))
    step = parsed.get("step") if parsed.get("step") in SHELF_STEPS else _guess_step(str(parsed.get("name", "")))
    return {"found": found, "brand": str(parsed.get("brand") or "")[:60], "name": str(parsed.get("name") or "")[:100], "step": step}


def _norm_key(brand: str, name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", f"{brand}{name}".lower())


async def _ai_suggest(q: str) -> List[dict]:
    key = q.lower().strip()
    cached = await db.suggest_cache.find_one({"q": key}, {"_id": 0})
    if cached:
        return cached["results"]
    system = (
        "You autocomplete skincare product names for a shopping app. Given a partial query, list up to 6 REAL, "
        "currently or recently sold SKINCARE products only — no makeup, haircare or body fragrance — (any country, including K-beauty/J-beauty and niche brands) "
        "that best match. Only include products you are confident exist. Return STRICT JSON: "
        "{results: [{brand, name (without brand), step (cleanser|toner|serum|treatment|eye|moisturizer|sunscreen)}]}."
    )
    try:
        chat = LlmChat(api_key=EMERGENT_LLM_KEY, session_id=f"suggest-{uuid.uuid4()}", system_message=system).with_model("gemini", "gemini-2.5-flash")
        parsed = _parse_json(await chat.send_message(UserMessage(text=f"Query: {q}"))) or {}
    except Exception:
        logger.exception("ai suggest failed")
        return []
    out = []
    for r in parsed.get("results", [])[:6]:
        if isinstance(r, dict) and r.get("name"):
            step = r.get("step") if r.get("step") in SHELF_STEPS else _guess_step(str(r["name"]))
            out.append({"brand": str(r.get("brand") or "")[:60], "name": str(r["name"])[:100], "step": step, "source": "ai"})
    await db.suggest_cache.update_one({"q": key}, {"$set": {"q": key, "results": out}}, upsert=True)
    return out


@api_router.get("/shelf/suggest")
async def shelf_suggest(q: str, device_id: str = "", region: str = "US", ai: bool = False):
    """Type-ahead: NIRA catalog first, then Open Beauty Facts; AI fills unknown brands (ai=true, called after a pause)."""
    q = q.strip()[:80]
    if len(q) < 2:
        return {"results": []}
    if ai:
        cached = await db.suggest_cache.find_one({"q": q.lower()}, {"_id": 0})
        if cached:
            return {"results": cached["results"]}
        if not EMERGENT_LLM_KEY or not device_id or not await _rate_ok(device_id, "shelf_suggest", 60):
            return {"results": []}
        return {"results": await _ai_suggest(q)}
    words = q.lower().split()
    pool = filter_products(region=region) + filter_beauty(region=region)
    nira = []
    for p in pool:
        hay = f"{p['brand']} {p['name']}".lower()
        if all(w in hay for w in words):
            nira.append({"brand": p["brand"], "name": p["name"], "step": p["step"], "catalog_id": p["id"], "source": "nira"})
    live = [{"brand": r["brand"] if any(c.isupper() for c in r["brand"]) else r["brand"].title(), "name": r["name"], "step": _guess_step(r["name"]), "source": "live"} for r in await search_obf(q)]
    seen, out = set(), []
    for r in nira + live:
        k = _norm_key(r["brand"], r["name"])
        if k and k not in seen:
            seen.add(k)
            out.append(r)
    return {"results": out[:10]}


@api_router.post("/shelf/identify-many")
async def shelf_identify_many(req: ShelfIdentify):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(500, "LLM key missing")
    if not await _rate_ok(req.device_id, "shelf_identify", 30):
        raise HTTPException(429, "Too many photos this hour — try typing the names instead.")
    system = (
        "The photo shows a shelf or collection of skincare products. Read every product whose label you can make out, up to 12. "
        "Return STRICT JSON: {products: [{brand, name (without brand), step (cleanser|toner|serum|treatment|eye|moisturizer|sunscreen)}]}. "
        "Skip anything you can't read with reasonable confidence. Empty list if none."
    )
    chat = LlmChat(api_key=EMERGENT_LLM_KEY, session_id=f"shelfmany-{uuid.uuid4()}", system_message=system).with_model("gemini", "gemini-2.5-flash")
    try:
        raw = await chat.send_message(UserMessage(text="List the products. JSON only.", file_contents=[ImageContent(image_base64=req.image_base64)]))
    except Exception as e:
        logger.exception("shelf identify-many failed")
        raise HTTPException(502, f"Couldn't read the photo: {e}")
    parsed = _parse_json(raw) or {}
    seen, out = set(), []
    for r in parsed.get("products", [])[:12]:
        if not isinstance(r, dict) or not r.get("name"):
            continue
        k = _norm_key(str(r.get("brand") or ""), str(r["name"]))
        if k in seen:
            continue
        seen.add(k)
        step = r.get("step") if r.get("step") in SHELF_STEPS else _guess_step(str(r["name"]))
        out.append({"brand": str(r.get("brand") or "")[:60], "name": str(r["name"])[:100], "step": step})
    return {"products": out}


@api_router.get("/shelf/search")
async def shelf_search(q: str, region: str = "US"):
    return {"results": [{"catalog_id": p["id"], "brand": p["brand"], "name": p["name"], "step": p["step"]} for p in _search_catalog(q, region)]}


@api_router.get("/shelf/{device_id}")
async def shelf_list(device_id: str, region: str = "US"):
    return {"items": await _shelf_with_alts(device_id, region)}


@api_router.post("/shelf")
async def shelf_add(body: ShelfItemIn, region: str = "US"):
    name = body.name.strip()[:100]
    if not name:
        raise HTTPException(400, "Product name required")
    if await db.shelf.count_documents({"device_id": body.device_id}) >= 20:
        raise HTTPException(400, "Your shelf is full (20 products).")
    if not await _rate_ok(body.device_id, "shelf_review", 30):
        raise HTTPException(429, "You've added a lot this hour — try again soon.")
    cat = find_by_id(body.catalog_id, region=region) if body.catalog_id else None
    step = body.step if body.step in SHELF_STEPS else (cat["step"] if cat else _guess_step(f"{body.brand} {name}"))
    profile = await db.profiles.find_one({"device_id": body.device_id}, {"_id": 0}) or {"skin_type": "normal", "concerns": []}
    others = await db.shelf.find({"device_id": body.device_id}, {"_id": 0}).to_list(50)
    item = {"id": str(uuid.uuid4()), "device_id": body.device_id, "name": name, "brand": body.brand.strip()[:60],
            "step": step, "catalog_id": body.catalog_id, "source": body.source,
            "created_at": datetime.now(timezone.utc).isoformat()}
    review = await _review_item(item, profile, others)
    item.update(review)
    if cat and review["verdict"] == "keep":
        item["key_ingredients"] = item["key_ingredients"] or cat.get("key_ingredients", [])[:3]
    alt = _best_alternative(item, profile, region) if review["verdict"] == "swap" else None
    item["alternative_id"] = alt["id"] if alt else None
    await db.shelf.insert_one(dict(item))
    item.pop("_id", None)
    item["alternative"] = alt
    return item


@api_router.delete("/shelf/{device_id}/{item_id}")
async def shelf_delete(device_id: str, item_id: str):
    res = await db.shelf.delete_one({"device_id": device_id, "id": item_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Not found")
    return {"ok": True}


def _owned_product(it: dict, region: str) -> dict:
    meta = region_meta(region)
    return {
        "id": f"own-{it['id']}", "owned": True, "shelf_id": it["id"], "name": it["name"], "brand": it["brand"],
        "step": it["step"], "tier": "owned", "price": 0, "price_local": 0, "currency": meta["currency"],
        "currency_symbol": meta["currency_symbol"], "time_of_day": it.get("time_of_day", ["am", "pm"]),
        "suits": [], "targets": [], "image": None, "why_it_fits": it.get("reason", ""),
        "key_ingredients": it.get("key_ingredients", []), "ingredients": [],
        "safety_flags": {"pregnancy_safe": None, "fragrance_free": None, "alcohol_free": None}, "retailers": [],
    }


async def _merge_shelf(routine: Dict[str, List[dict]], profile: dict, device_id: str, region: str) -> Dict[str, List[dict]]:
    """Keep what the user owns and likes, swap what doesn't fit, fill the gaps from the catalog."""
    items = await db.shelf.find({"device_id": device_id}, {"_id": 0}).to_list(50)
    if not items:
        return routine
    order = {s: i for i, s in enumerate(SHELF_STEPS)}
    out = {}
    for tod in ("am", "pm"):
        mine = [it for it in items if tod in it.get("time_of_day", ["am", "pm"])]
        slots = {p["step"]: p for p in routine[tod]}
        for it in mine:
            if it["verdict"] == "keep" or not it.get("alternative_id"):
                slots[it["step"]] = _owned_product(it, region)
            else:
                alt = find_by_id(it["alternative_id"], region=region)
                slots[it["step"]] = (
                    {**alt, "replaces": f"{it['brand']} {it['name']}".strip(), "swap_reason": it.get("reason")}
                    if alt else _owned_product(it, region)
                )
        for p in slots.values():
            if not p.get("owned") and not p.get("replaces"):
                p.setdefault("fills_gap", True)
        out[tod] = sorted(slots.values(), key=lambda p: order.get(p["step"], 99))
    return out


@api_router.post("/routine")
async def get_routine(req: RoutineRequest):
    profile = await db.profiles.find_one({"device_id": req.device_id}, {"_id": 0})
    if not profile:
        profile = {"skin_type": "normal", "concerns": []}
    if req.max_budget and req.max_budget > 0:
        routine = build_routine_by_budget(
            profile,
            req.max_budget,
            region=req.region,
        )
        routine = await _merge_shelf(routine, profile, req.device_id, req.region)
        total = _routine_total(routine["am"], routine["pm"])
        return {
            "budget": "custom",
            "max_budget": req.max_budget,
            "region": normalize_region(req.region),
            "estimated_total": total,
            "skin_type": profile.get("skin_type"),
            "concerns": profile.get("concerns", []),
            **routine,
        }
    tier = req.budget if req.budget in ("drugstore", "mid", "luxury") else "mid"
    routine = build_routine(
        profile,
        tier,
        region=req.region,
    )
    routine = await _merge_shelf(routine, profile, req.device_id, req.region)
    total = _routine_total(routine["am"], routine["pm"])
    return {
        "budget": tier,
        "region": normalize_region(req.region),
        "estimated_total": total,
        "skin_type": profile.get("skin_type"),
        "concerns": profile.get("concerns", []),
        **routine,
    }


@api_router.post("/routine/save")
async def save_routine(r: SavedRoutine):
    doc = r.dict()
    await db.saved_routines.update_one({"device_id": r.device_id}, {"$set": doc}, upsert=True)
    return _serialize(doc)


@api_router.get("/routine/saved/{device_id}")
async def get_saved_routine(device_id: str):
    doc = await db.saved_routines.find_one({"device_id": device_id}, {"_id": 0})
    if not doc:
        return {"device_id": device_id, "am_products": [], "pm_products": [], "budget": "mid"}
    return _serialize(doc)


@api_router.post("/ingredient/explain")
async def explain_ingredient(req: IngredientExplainRequest):
    """Return a plain-English breakdown of a single skincare ingredient.
    Results are cached in Mongo so we call the LLM at most once per ingredient."""
    key = req.ingredient.strip().lower()
    if not key:
        raise HTTPException(400, "Ingredient required")

    cached = await db.ingredient_explanations.find_one({"key": key}, {"_id": 0})
    if cached:
        return cached

    if not EMERGENT_LLM_KEY:
        raise HTTPException(500, "LLM key missing")

    system = (
        "You are a friendly skincare educator writing for beauty shoppers. "
        "Given a single skincare ingredient (INCI or common name), return STRICT JSON with keys: "
        "summary (one warm sentence, ≤22 words, plain English), "
        "what_it_does (one sentence describing the function), "
        "good_for (array of 2-4 short skin types or concerns it helps), "
        "watch_outs (one short sentence flagging cautions, or empty string if none), "
        "category (one of: humectant, emollient, occlusive, exfoliant, antioxidant, active, preservative, fragrance, uv_filter, botanical, surfactant, other). "
        "No prose outside JSON. No markdown."
    )
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"ing-{key}",
        system_message=system,
    ).with_model("gemini", "gemini-2.5-flash")

    try:
        raw = await chat.send_message(UserMessage(text=f"Ingredient: {req.ingredient}"))
    except Exception as e:
        logger.exception("Ingredient explain failed")
        raise HTTPException(502, f"Explainer failed: {e}")

    text = str(raw).strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
        text = text.strip("`").strip()
    if "{" in text and "}" in text:
        text = text[text.index("{") : text.rindex("}") + 1]

    try:
        parsed = json.loads(text)
    except Exception:
        parsed = {
            "summary": f"{req.ingredient} is a common cosmetic ingredient.",
            "what_it_does": "Used in skincare formulas — a full breakdown wasn't available.",
            "good_for": [],
            "watch_outs": "",
            "category": "other",
        }

    doc = {
        "key": key,
        "ingredient": req.ingredient.strip(),
        "summary": parsed.get("summary", ""),
        "what_it_does": parsed.get("what_it_does", ""),
        "good_for": parsed.get("good_for", []) or [],
        "watch_outs": parsed.get("watch_outs", "") or "",
        "category": parsed.get("category", "other"),
        "cached_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.ingredient_explanations.update_one({"key": key}, {"$set": doc}, upsert=True)
    return doc


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def warm_catalog():
    asyncio.create_task(warm_live_catalog(db, list(_BASE_PRODUCTS) + all_seed()))


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
