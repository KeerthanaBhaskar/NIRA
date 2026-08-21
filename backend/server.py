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
    budget: str = "mid"  # drugstore, mid, luxury


class SavedRoutine(BaseModel):
    device_id: str
    budget: str
    am_products: List[str]
    pm_products: List[str]
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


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


def build_routine(skin_type: str, concerns: List[str], tier: str) -> Dict[str, List[dict]]:
    suits_keywords = [skin_type] + concerns
    am, pm = [], []
    for step in ROUTINE_STEPS_AM:
        picks = filter_products(step=step, tier=tier, time_of_day="am")
        # prefer a match by concerns/skin type
        picks.sort(
            key=lambda p: sum(1 for k in suits_keywords if k in p["suits"] or k in p["targets"]),
            reverse=True,
        )
        if picks:
            am.append(picks[0])
    for step in ROUTINE_STEPS_PM:
        picks = filter_products(step=step, tier=tier, time_of_day="pm")
        picks.sort(
            key=lambda p: sum(1 for k in suits_keywords if k in p["suits"] or k in p["targets"]),
            reverse=True,
        )
        if picks:
            pm.append(picks[0])
    return {"am": am, "pm": pm}


# ---------- Endpoints ----------
@api_router.get("/")
async def root():
    return {"message": "Aura Skincare API", "ok": True}


@api_router.get("/products")
async def list_products(step: Optional[str] = None, tier: Optional[str] = None, time_of_day: Optional[str] = None):
    return {"products": filter_products(step=step, tier=tier, time_of_day=time_of_day)}


@api_router.get("/products/{product_id}")
async def get_product(product_id: str):
    p = find_by_id(product_id)
    if not p:
        raise HTTPException(404, "Product not found")
    return p


@api_router.get("/products/{product_id}/alternatives")
async def alternatives(product_id: str, tier: Optional[str] = None):
    p = find_by_id(product_id)
    if not p:
        raise HTTPException(404, "Product not found")
    alt = filter_products(step=p["step"], tier=tier or p["tier"], time_of_day=p["time_of_day"][0])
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
        # default baseline
        profile = {"skin_type": "normal", "concerns": []}
    tier = req.budget if req.budget in ("drugstore", "mid", "luxury") else "mid"
    routine = build_routine(profile.get("skin_type", "normal"), profile.get("concerns", []), tier)
    return {"budget": tier, "skin_type": profile.get("skin_type"), "concerns": profile.get("concerns", []), **routine}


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
