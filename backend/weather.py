"""Weather-aware ritual tip via Open-Meteo (free, no key)."""
from __future__ import annotations
import logging
import httpx

logger = logging.getLogger(__name__)
OM_URL = "https://api.open-meteo.com/v1/forecast"


async def fetch_weather(lat: float, lon: float) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=6) as client:
            r = await client.get(OM_URL, params={
                "latitude": lat, "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,uv_index",
                "timezone": "auto",
            })
        if r.status_code != 200:
            return None
        data = r.json().get("current") or {}
        return {
            "temperature": data.get("temperature_2m"),
            "humidity": data.get("relative_humidity_2m"),
            "uv_index": data.get("uv_index"),
        }
    except Exception:
        logger.exception("open-meteo failed")
        return None


def build_tip(w: dict) -> dict:
    uv = w.get("uv_index") or 0
    hum = w.get("humidity") or 50
    temp = w.get("temperature")

    if uv >= 7:
        tip = {"headline": "UV is high today.", "body": "Reapply SPF every 2 hours. Consider adding a UV-protective serum.", "icon": "sun"}
    elif hum <= 30:
        tip = {"headline": "The air is dry.", "body": "Swap gel moisturizer for a cream and layer a hydrating mist.", "icon": "wind"}
    elif hum >= 85:
        tip = {"headline": "Humidity is heavy.", "body": "Keep it light — gel textures only. Double up your BHA toner at night.", "icon": "droplet"}
    elif uv <= 2:
        tip = {"headline": "Low UV, cloudy day.", "body": "Still wear SPF, but you can skip reapplication indoors.", "icon": "cloud"}
    else:
        tip = {"headline": "A balanced day.", "body": "Stick to your usual AM / PM ritual. Hydrate well.", "icon": "sun"}
    tip["uv_index"] = uv
    tip["humidity"] = hum
    tip["temperature"] = temp
    return tip
