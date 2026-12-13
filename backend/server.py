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
from live_catalog import warm as warm_live_catalog, fetch_obf_product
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


@api_router.post("/scan")
async def analyze_scan(req: ScanRequest):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(500, "LLM key missing")

    system = (
        "You are a dermatology-trained skincare analyst. Given a face photo, "
        "return ONLY strict JSON with keys: skin_type (one of dry|oily|combination|normal|sensitive), "
        "concerns (subset of [acne, hyperpigmentation, dryness, wrinkles, redness, oiliness, dullness, "
        "dehydration, large_pores, dark_spots, texture, sun_damage]), sensitivity (low|medium|high), "
        "notes (one short sentence to the user). No prose, only JSON."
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

    profile = SkinProfile(
        skin_type=parsed.get("skin_type", "normal") if parsed.get("skin_type") in {"dry", "oily", "combination", "normal", "sensitive"} else "normal",
        concerns=parsed.get("concerns", []),
        sensitivity=parsed.get("sensitivity", "low") if parsed.get("sensitivity") in {"low", "medium", "high"} else "low",
        notes=parsed.get("notes"),
        source="scan",
    )
    doc = profile.dict()
    # Keep quiz-only preferences (zones, avoid list, climate, depth, tone) on re-scan.
    for k in ("concern_zones", "avoid", "climate", "routine_depth", "avatar_tone"):
        doc.pop(k, None)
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
