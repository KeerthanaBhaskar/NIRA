# NIRA v2 — Live Catalog, Makeup Tab, Weather-Aware Rituals & Calm AI Coach

NIRA grows from a skincare routine builder into a full personal-care companion. Users get a bigger, always-fresh product shelf, a dedicated Makeup side that respects their skin profile, routine tweaks that react to today's UV & humidity, and a soft AI coach they can ask anything.

## Who it's for
Beauty-curious users who already love their NIRA skincare routine and want recommendations that go beyond "cleanse-tone-moisturize" — makeup picks that work with their skin type, products that are actually trending in their country right now, and gentle guidance when they're unsure.

## Core features and experience

### 1. Live, always-fresh Skincare catalog
Today the Products tab shows 33 hand-curated items. Phase 1 fuses that curated layer with a live Open Beauty Facts feed so the shelf grows into **hundreds of real products per region**. Browsing feels like a magazine, not an API dump — each card still gets a tier badge, local price, Amazon deep-link, and safety flags.

Every list quietly tracks a **"usage trend"**: ↑ 12% this week, ↓ 4% this week, or ✨ new this week. Trend is derived from Open Beauty Facts' weekly popularity delta per region. Trend badges appear on cards and sort chips so users can toggle "Trending" vs "All".

### 2. Makeup — a parallel world on its own tab
A fifth bottom tab called **"Beauty"** sits between Products and Profile. It mirrors the skincare shelf's clean editorial look.

Users browse by:
- **Category:** Foundation · Concealer · Blush · Bronzer · Highlighter · Lip · Eye · Brow · Setting · Primer
- **Coverage** (for complexion products): Sheer · Light · Medium · Full
- **Finish:** Matte · Satin · Dewy
- **Smart-match toggle:** "Suited to my skin" uses the user's existing skin profile (oily → long-wear matte, dry → dewy hydrating, sensitive → fragrance-free, acne-prone → non-comedogenic). The toggle filters without hiding anything else.

Every makeup product gets the same treatment skincare already has: real local price, region-aware Amazon affiliate link + local retailer (Nykaa, Boots, Douglas…), expandable ingredient list, ingredient deep-dive, and safety flags.

Beauty data is powered by the free Makeup API (makeup-api.herokuapp.com) plus a curated seed of ~25 top makeup products across regions so the tab is never empty.

### 3. Weather-aware daily tip
Home tab gets a small weather card above the regimen checklist. One tap "Allow location" and NIRA reads the user's **UV index and humidity** from Open-Meteo (free, no key) and nudges the routine:
- UV ≥ 7 → "Reapply SPF every 2 hours; add a UV-protective serum step."
- Humidity ≤ 30 → "Air is dry — swap gel moisturizer for a cream, add a hydrating mist."
- Humidity ≥ 85 → "Keep it light — gel textures only, double your BHA toner."
- UV ≤ 2 and overcast → "Still wear SPF, but you can skip reapplication indoors."

The tip rewrites each morning. If location permission is denied, the card hides itself (no nag).

### 4. Calm AI Skincare Coach (tucked, not front-and-center)
A small **"Ask NIRA"** chip appears in two unobtrusive places:
- Bottom-right of Home (above the tab bar, pill-shaped)
- Inside product detail ("Ask about this product" — pre-loads the context)

Tapping it opens a soft bottom-sheet chat. The coach knows the user's skin profile, current routine, and the open product (if applicable). It can answer:
- "Can I use retinol with my BHA toner?"
- "Why is this moisturizer irritating my skin?"
- "What should I do when I'm travelling in dry weather?"

Powered by Gemini 2.5 Flash via the Emergent LLM key. Chat history is kept on-device per session. No typing-indicator theatrics — just a calm one-shot answer with suggested follow-up chips.

### 5. Region-filtered everything (already live) now applies to Makeup + Live Catalog too
Same affiliate tag (`keerthanabhas-20`), same six regions, same currency conversion. The Beauty tab and the live Products catalog both honour the Shop Region setting.

## User flow (first-time user)
1. Opens NIRA → auto-detects region (already) → onboarding scan/quiz runs.
2. Lands on Home → sees today's regimen, a small weather card asking for location, and the Trending rail from phase 1.
3. Taps **Beauty** tab → explores foundations in Medium coverage, Dewy finish, toggles "Suited to my skin" → sees matches with local prices.
4. Taps a product → sees ingredients + safety → taps Amazon → buys.
5. Later taps **Ask NIRA** chip → asks "Can I use this foundation on a BHA day?" → gets a calm, context-aware answer.

## UI/UX feel
- Keeps the existing editorial-LIGHT theme — warm clay neutrals, serif display, zero shadows, magazine spacing.
- The new Beauty tab reuses existing product-card patterns so the two shelves feel like one brand, not two apps.
- Weather card is a single quiet strip, never a modal.
- Chat sheet opens from the bottom, 70% height, textured paper background to feel like a journal rather than a chat app.
- Trend badges are tiny pill-shaped indicators (↑ 12% in matte beige, ↓ 4% in soft red), never shouty.

## Implementation phases

### Phase 1 — MVP (built now)
- Live skincare catalog on the Products tab (Open Beauty Facts + curated hybrid, region-filtered, trend badges, cached weekly).
- Beauty tab (foundation/lip/eye/complexion categories; coverage + finish + skin-match filters; Makeup API + 25-product curated seed; affiliate links & region currency).
- Weather & UV daily tip on Home (Open-Meteo + location permission, graceful fall-back if denied).
- Ask NIRA calm chat (floating chip on Home + "Ask about this" button on product detail; Gemini 2.5 Flash; on-device history).

### Phase 2 — Next
- Barcode scanner that reads any product bottle → OBF lookup → "good for your skin?" verdict.
- Routine Streak + weekly completion report card.
- Shelf-life PAO tracker — tap "Opened today" on any product; NIRA reminds you to replace it.
- Shareable "My Shelf" card for Instagram/TikTok.
- Shade-match helper for foundation (upload a photo of your inner forearm → match suggestions).

### Phase 3 — Future
- Cycle-aware skincare suggestions (optional opt-in, tied to menstrual cycle for users who want it).
- Price-drop alerts on wishlisted products (Amazon price history via affiliate SDK).
- Dermatologist telconsult booking.
- Monthly "Skin Report Card" PDF comparing scans + routine adherence.
- Community reviews filtered by skin profile.

## Assumptions

- A fifth bottom tab (**Beauty**) between Products and Profile. Four tabs becomes five; still within the 5-tab guideline.
- Makeup is a separate shelf from the skincare routine — it does **not** get injected into AM/PM steps, since makeup isn't skincare and the routine builder stays focused.
- Live catalog is **hybrid**: curated products stay first-class citizens; Open Beauty Facts fills the long tail. If OBF is slow/empty for a step, the curated catalog is the fallback.
- Trend data is derived from OBF's popularity_key week-over-week, not a separate analytics pipeline. "↑ 12%" is week-over-week delta per region per product.
- Location permission for the weather tip is **ask-on-tap**, not on launch. If denied, the card never nags again (respects the permissions contract).
- AI chat is one-shot Q&A (no streaming), context-aware, with 2-3 suggested follow-up chips. History is per session only, cleared on app restart, nothing stored server-side.
- Ingredient explainer modal (already shipped) is reused for makeup ingredients too.
- Makeup-API gives mostly US-branded products. Non-US regions get curated local picks (e.g. Nykaa Cosmetics, SUGAR in India; Charlotte Tilbury in UK; MECCA Max in AU) layered on top. All link to the region's Amazon as a fallback.
- Amazon affiliate tag is already `keerthanabhas-20` and applies identically to makeup products.
- No new paid tier. All features free, monetized via affiliate deep-links.
- No new auth. Device-local profile continues.
- UV + humidity are the only weather signals used in Phase 1. Temperature, allergy, and pollen are considered Phase 2+.
- Chat does not call retailers or make transactions — it strictly advises.
- The existing Progress Photos, Reminders, and Scan features remain untouched.
