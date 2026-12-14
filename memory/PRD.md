# NIRA Skincare — Product Requirements

## Product
A mobile-first (React Native / Expo) skincare app that scans the user's face via AI (Gemini Vision) or a quick 4-question quiz, then generates an AM & PM skincare routine curated to the user's budget tier and shop region. Every recommended product includes its full ingredient list so users know exactly what they're applying.

## Features
1. **Face Scan** — Gemini 2.5 Flash analysis; enum-guarded response.
2. **Skincare Quiz** — 4-step fallback for no-consent users.
3. **Curated Catalog** — 33 products across 5 steps × 3 tiers × 6 regions with realistic regional availability.
4. **Routine Builder** — live budget slider ($40–$700+ USD, converted to local currency for display); fair-share-per-step algorithm.
5. **Product Swap (persistent)** — every step has a swap sheet listing all step-time products; picks persist on-device.
6. **Product Detail** — hero image, why-it-fits, key actives, expandable full INCI.
7. **Home Regimen Checklist** — daily AM/PM tick-off, tracked on-device.
8. **Ingredient Safety Flags** — pregnancy-safe / fragrance-free / alcohol-free (word-boundary INCI matching).
9. **Where-to-Buy Affiliate Links** — Amazon Associates tag `keerthanabhas-20` on region-appropriate marketplace; curated local retailers.
10. **Ingredient Deep Dive** — tap any INCI to open a Gemini-powered plain-English breakdown, cached in Mongo.
11. **Shop Region + Local Retailers** — auto-detected via `expo-localization` across 🇺🇸/🇨🇦/🇮🇳/🇬🇧/🇦🇺/🇩🇪.
12. **Currency-Aware Pricing** — `price_local` in the user's currency everywhere.
13. **Region-Filtered Catalog** — products only appear where they're sold.
14. **Trending Near You (Live Data)** — weekly-refreshed horizontal rail powered by Open Beauty Facts (ODbL license). One-tap deep-link to the region's Amazon with affiliate tag. Cached 7 days per (region, ISO week).
15. **Progress Photos** — private on-device selfie log + Before/After compare.
16. **Routine Reminders** — local daily AM/PM notifications with independent time pickers.

## Tech
- Expo Router (Stack + Tabs), react-native-safe-area-context, expo-camera, expo-image, expo-linear-gradient, expo-notifications, expo-localization, @react-native-community/slider, @react-native-community/datetimepicker, @gorhom/bottom-sheet.
- FastAPI + Motor + MongoDB, `emergentintegrations` LlmChat (Gemini 2.5 Flash), Open Beauty Facts REST v2 for live product data.
- Device-local profile keyed by generated `device_id` (AsyncStorage).

## Non-Goals
- Multi-user accounts, in-app purchases (retailer links only), social features.

## Design
Editorial LIGHT — warm clay neutrals (`#FAF9F5` surface, `#C58C73` brand), serif display (system fallback), zero shadows, magazine spacing.

## Monetization
1. **Amazon Associates** — `keerthanabhas-20` across 6 regional marketplaces (US live; IN/UK/AU/DE/CA slots ready for country-specific tags in `AMAZON_TAG_*` env vars).
2. **Live trending rail** — deep-links to Amazon so even browse-only users produce affiliate revenue.
3. Future — subscription tier ("NIRA Plus") for unlimited AI scans, seasonal routine refreshes, ingredient recall alerts.

## Phase: Live Catalog, Visual Skin Map, Smarter Quiz (Dec 2026) — DONE
- Live catalog: curated products matched to Open Beauty Facts (backend/live_catalog.py, Mongo `catalog_live`, warmed on startup); real packaging shown only as small "Actual packaging" thumb on product page.
- List/hero visuals: label-free generated glazed-skin mood images per step/category (frontend/assets/images/cat-*.jpg, src/components/MoodImage.tsx). Welcome hero = diverse group of women (hero-welcome.jpg); Home hero = serum/balm still-life.
- Stockists: regions.py BRAND_STOCKISTS / NO_AMAZON / OFFICIAL_SITES; review_sources links (stockists + Reddit). Amazon affiliate tag preserved.
- Beauty: only sheer skincare-first tints — skin_tint, tinted_spf, cheek (skincare blush), powder (skin/SPF powder), lip_treatment. No mascara/brow/concealer.
- Tabs: Home, Routine, Beauty, Ask NIRA (full-screen coach). Profile at /profile from Home top-right; FaceMap SVG + tone swatches (PATCH /api/profile/{id}/tone).
- Quiz: 8 questions (skin type, concerns, zones, avoid list, climate, routine depth, age, avatar tone); routine honors depth/avoid/climate.
- Coach: 20 asks/hour/device (failed calls refunded). Weather/trending use async httpx.
- Safety badges show "unknown" when ingredient data is missing.
## Backlog
- Licensed review feed for verbatim quotes; more OBF matches; image regeneration script at /app/scripts/gen_hero.py

## Dec 2026 — regions, per-product photos, more live matches
- Regions added: Netherlands (amazon.nl, Douglas NL, Kruidvat) and France (amazon.fr, Sephora France, Nocibé, Notino), EUR. Product availability for NL/FR aliases DE+UK lists (regions.REGION_ALIASES). Optional AMAZON_TAG_NL / AMAZON_TAG_FR env (falls back to US tag).
- Boots link fixed: https://www.boots.com/sitesearch?searchTerm=…
- Per-product label-free mood photos (68) in frontend/assets/images/products, map src/product-moods.ts generated by /app/scripts/gen_product_moods.py (re-run after adding products).
- Live matches 26/68 (accent-folding, brand-wide search, 11 new OBF-present products). India now has skincare blush (e.l.f. Putty Blush, Kay Beauty) and powder (e.l.f. Halo Glow Setting Powder).

## Dec 2026 — Scan results, photo face map, step choice, My Shelf
- Scan returns `findings` [{concern, zone, severity, x, y, r, note}] (normalized coords). Photo resized (expo-image-manipulator) and stored ONLY on device (AsyncStorage `nira_face_photo`), never on server.
- New /scan-results screen (photo + numbered circles + plain-language list + 3/4/5 step DepthPicker) before Home. PATCH /api/profile/{id}/prefs {routine_depth}.
- Profile: scan users see their own photo with circles; quiz users keep the drawn avatar. Routine length picker + My Shelf link on Profile.
- My Shelf (/shelf): add owned products by photo (POST /api/shelf/identify, Gemini vision) or search/typed (GET /api/shelf/search). POST /api/shelf → AI verdict keep/swap + reason + alternative. DELETE /api/shelf/{device}/{id}. Rate-limited 30/hr each (ai_usage collection).
- Routine merges shelf: kept items replace catalog pick (owned, price 0, "You own this"), swap items replaced by alternative ("Better fit", replaces, swap_reason), extra steps (eye, treatment) inserted; remaining catalog picks flagged fills_gap.

## Dec 2026 — Trending heading, type-ahead, whole-shelf photo, single Ask NIRA
- Home trending label "TRENDING <REGION> · WEEK OF <Mon>" + "What's popular" (computed client-side).
- GET /api/shelf/suggest (catalog + OBF; ai=true → Gemini, cached in `suggest_cache`, cache checked before rate limit). Debounced 250ms / 800ms in shelf.tsx; stale AI rows dropped per term.
- POST /api/shelf/identify-many → up to 12 products → checklist → sequential POST /api/shelf.
- AskNira pop-up removed; src/coach-store.ts holds one session conversation; product page startCoachAbout() + navigate to /(tabs)/coach.
- Phase 2/3 backlog: AM/PM from label, ingredient clash check, past searches, barcode scan, refill reminders.
