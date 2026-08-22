# Aura Skincare — Product Requirements

## Product
A mobile-first (React Native / Expo) skincare app that scans the user's face via AI (Gemini Vision) or a quick 4-question quiz, then generates an AM & PM skincare routine curated to the user's budget tier (drugstore / mid / luxury). Every recommended product includes its full ingredient list so users know exactly what they're applying.

## Users
Skincare-curious consumers who want a personalized routine without a dermatologist visit. Single-device experience; no account required.

## Core Features
1. **Face Scan** — camera capture on the device, base64 upload to backend, backend calls Gemini 2.5 Flash to return `{skin_type, concerns, sensitivity, notes}` (with enum guarding).
2. **Skincare Quiz** — 4-step fallback (skin type → concerns → sensitivity → age) when the user declines camera or prefers privacy.
3. **Curated Catalog** — 18 products across 5 steps (cleanser, toner, serum, moisturizer, sunscreen) and 3 tiers (drugstore, mid, luxury) with brand, price, key actives, and full INCI ingredient list.
4. **Routine Builder** — budget-aware AM (5 steps) and PM (4 steps) routines. Users pick their budget with a live slider ($40 – $700). Three quick presets (Drugstore/Mid/Luxury) sit above the slider. The backend targets a fair per-step share of the budget and greedily downgrades the priciest step until the routine fits.
5. **Product Swap (persistent)** — Every step has a Swap button that opens a bottom sheet listing all products at that step for that time-of-day, with prices, tier badge, and safety pills. The chosen product replaces the card and is stored on-device (`aura_routine_overrides_v2`), so both the Routine tab and Home checklist reflect the user's picks across sessions.
6. **Product Detail** — hero image, why-it-fits copy, key actives chips, expandable full ingredient list.
7. **Home Regimen Checklist** — daily AM/PM checklist with completion tracking stored on-device.
8. **Profile** — read-only skin analysis, reset flow, retake quiz / re-scan.
9. **Ingredient Safety Flags** — automatic pregnancy-safe, fragrance-free, and alcohol-free badges derived from ingredients (word-boundary INCI matching against common risky terms).
10. **Where-to-Buy Affiliate Links** — every product deep-links to Amazon, Sephora, and Ulta search with an affiliate tag placeholder (`?tag=aura-20`). Disclosure copy is shown on each product page.
11. **Progress Photos** — private on-device weekly selfie log with side-by-side compare of any two entries. Data never leaves the device.
12. **Routine Reminders** — local daily notifications for AM and PM rituals with independent time pickers (defaults 8:00 AM / 9:30 PM). Handles permission denial gracefully.

## Tech
- Expo Router (Stack + Tabs), react-native-safe-area-context, expo-camera, expo-image, expo-linear-gradient, @gorhom/bottom-sheet, expo-notifications, @react-native-community/datetimepicker.
- FastAPI + Motor + MongoDB, `emergentintegrations` LlmChat with Gemini 2.5 Flash.
- Device-local profile keyed by generated `device_id` (AsyncStorage).

## Non-Goals
- Multi-user accounts, in-app purchases (retailer links only), and social features.

## Design
Editorial LIGHT — warm clay neutrals (`#FAF9F5` surface, `#C58C73` brand), Cormorant Garamond (system serif fallback) + Satoshi (system sans), zero shadows, magazine spacing.

## Monetization
1. **Amazon / Sephora / Ulta affiliate links** on every product card. `Amazon Associates` tag placeholder present; brand-side referral programs can be layered in for Sephora Rewards and Ulta.
2. Future — subscription tier ("Aura Plus") unlocking multi-face scan comparisons, expert-curated seasonal routines, and ingredient recall alerts.
