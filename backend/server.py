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

from catalog import get_all_products, find_by_id, filter_products
from regions import list_regions, normalize_region
from live_products import get_trending
from beauty import filter_beauty, find_beauty_by_id, CATEGORIES as BEAUTY_CATS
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


ROUTINE_STEPS_AM = ["cleanser", "toner", "serum", "moisturizer", "sunscreen"]
ROUTINE_STEPS_PM = ["cleanser", "toner", "serum", "moisturizer"]


def build_routine(skin_type: str, concerns: List[str], tier: str, region: str = "US") -> Dict[str, List[dict]]:
    suits_keywords = [skin_type] + concerns
    am, pm = [], []
    for step in ROUTINE_STEPS_AM:
        picks = filter_products(step=step, tier=tier, time_of_day="am", region=region)
        picks.sort(
            key=lambda p: sum(1 for k in suits_keywords if k in p["suits"] or k in p["targets"]),
            reverse=True,
        )
        if picks:
            am.append(picks[0])
    for step in ROUTINE_STEPS_PM:
        picks = filter_products(step=step, tier=tier, time_of_day="pm", region=region)
        picks.sort(
            key=lambda p: sum(1 for k in suits_keywords if k in p["suits"] or k in p["targets"]),
            reverse=True,
        )
        if picks:
            pm.append(picks[0])
    return {"am": am, "pm": pm}


def _routine_total(am: List[dict], pm: List[dict]) -> int:
    seen: dict[str, int] = {}
    for p in am + pm:
        seen[p["id"]] = p["price"]
    return sum(seen.values())


def build_routine_by_budget(skin_type: str, concerns: List[str], max_budget: int, region: str = "US") -> Dict[str, List[dict]]:
    """Pick a routine across all tiers that fits max_budget and scales the
    tier of each pick to the budget. We favour concern-match, then prefer
    products priced near max_budget/steps. If still over budget we greedily
    swap the priciest step for a cheaper option."""
    suits_keywords = [skin_type] + concerns
    total_steps = len(ROUTINE_STEPS_AM) + len(ROUTINE_STEPS_PM)
    target_step_price = max(1, max_budget / total_steps)

    def _score(p: dict) -> int:
        return sum(1 for k in suits_keywords if k in p["suits"] or k in p["targets"])

    def _candidates(step: str, tod: str) -> List[dict]:
        picks = filter_products(step=step, time_of_day=tod, region=region)
        # Best concern match first; within same match prefer product priced
        # closest to the step's fair share of the budget.
        picks.sort(key=lambda p: (-_score(p), abs(p["price"] - target_step_price)))
        return picks

    am_state = [{"lst": _candidates(s, "am"), "idx": 0, "step": s, "time": "am"} for s in ROUTINE_STEPS_AM]
    pm_state = [{"lst": _candidates(s, "pm"), "idx": 0, "step": s, "time": "pm"} for s in ROUTINE_STEPS_PM]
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
):
    return {
        "region": normalize_region(region),
        "categories": BEAUTY_CATS,
        "products": filter_beauty(region=region, category=category, coverage=coverage, finish=finish, skin_type=skin_type),
    }


@api_router.get("/beauty/{product_id}")
async def beauty_detail(product_id: str, region: str = "US"):
    p = find_beauty_by_id(product_id, region=region)
    if not p:
        raise HTTPException(404, "Beauty product not found")
    return p


@api_router.post("/weather/tip")
async def weather_tip(req: WeatherTipRequest):
    w = fetch_weather(req.lat, req.lon)
    if not w:
        raise HTTPException(502, "Weather service unavailable")
    return build_tip(w)


@api_router.post("/coach/ask")
async def coach_ask(req: CoachAskRequest):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(500, "LLM key missing")
    profile = await db.profiles.find_one({"device_id": req.device_id}, {"_id": 0}) or {}
    skin = profile.get("skin_type", "normal")
    concerns = ", ".join(profile.get("concerns", []) or []) or "none"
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
        f"User skin: {skin}. Concerns: {concerns}.{product_ctx}\n\nQuestion: {req.question.strip()}"
    )
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY, session_id=f"coach-{req.device_id}-{uuid.uuid4()}",
        system_message=system,
    ).with_model("gemini", "gemini-2.5-flash")
    try:
        raw = await chat.send_message(UserMessage(text=user_text))
    except Exception as e:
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
async def get_product(product_id: str, region: str = "US"):
    p = find_by_id(product_id, region=region)
    if not p:
        raise HTTPException(404, "Product not found")
    return p


@api_router.get("/products/{product_id}/alternatives")
async def alternatives(product_id: str, tier: Optional[str] = None, region: str = "US"):
    p = find_by_id(product_id, region=region)
    if not p:
        raise HTTPException(404, "Product not found")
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


@api_router.post("/routine")
async def get_routine(req: RoutineRequest):
    profile = await db.profiles.find_one({"device_id": req.device_id}, {"_id": 0})
    if not profile:
        profile = {"skin_type": "normal", "concerns": []}
    if req.max_budget and req.max_budget > 0:
        routine = build_routine_by_budget(
            profile.get("skin_type", "normal"),
            profile.get("concerns", []),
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
        profile.get("skin_type", "normal"),
        profile.get("concerns", []),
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


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
