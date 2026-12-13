# NIRA — Live Catalog, Visual Skin Map, Smarter Quiz

A face-scan skincare companion that pulls real products from a live catalog, visualizes exactly where each concern shows up on a user's face, and keeps the shopping links honest — only the stores that actually sell the product, always the right bottle.

## Who it's for
People who already follow a routine but want help choosing the *right* products for their skin type and concerns, with trust: real product photos, real reviews, no fake-looking stock images, and buy links that actually open the correct product page.

## Core features and experience

**Live product catalog, everywhere.**
The old built-in product list goes away. Every product shown — in the routine, the Beauty tab, and "What's popular near you" — comes from a live catalog that refreshes on its own, so a new launch that's better for someone's skin can surface without an app update. Each product carries the brand's real packaging shot, correct name, correct retailer links, and a weekly-curated set of real customer-review quotes.

**Products tab becomes Ask NIRA.**
The generic shelf page disappears. In its place, Ask NIRA gets a dedicated room — a calm, full-screen conversation with NIRA about skincare questions, with a short list of starter prompts and recent threads. It keeps the floating button on other screens, but this is now its home.

**Beauty tab is skincare-first makeup only.**
Random concealers and foundations are gone. The new Beauty tab shows only *skincare-enhanced makeup*: pigmented products that double as skincare (Glow Recipe, Saie, Kosas, Tower 28, Ilia, Rare Beauty Soft Pinch, Jones Road, Merit), plus tinted sunscreens (Supergoop, EltaMD, Ilia Super Serum Skin Tint), plus treatment lip oils, eye creams-with-color, and brow serums. Also live, also filterable by the user's skin profile.

**Honest retailer buttons.**
A product that isn't sold at Sephora doesn't show a Sephora button. Drugstore picks show only Ulta Beauty + Amazon. The Amazon button always opens the user's own affiliate storefront, so the tag never gets stripped. Every button is verified to open the exact product — fixing today's bug where Bioderma's wipes photo links to the brand's micellar water instead.

**Richer product detail page.**
Each product page keeps the safety-at-a-glance badges, adds 2–4 real reviewer quotes (curated weekly from Ulta/Amazon/the brand's own site, with source credit), and keeps the full ingredient list + "why this fits your skin" explainer. Live deal pricing is intentionally held back for a later phase — reviews come first.

**Visual face map on Profile.**
Today's profile just lists concerns. The new one picks the user's chosen avatar (light / medium / deep tone) at quiz time and draws their concerns right onto the face — acne circled on cheeks + chin, pores on the T-zone, oiliness where it actually shows up, dark spots where the user said they have them. Clear zones, soft circling, no cartoonish styling. Below the face, each concern gets a short written description so the user understands what's going on, not just the label.

**8-question quiz, not 4.**
The quiz goes deeper so the face map and the routine can both be accurate. New ground it covers: where each concern lives (per concern), climate the user lives in, product sensitivities and fragrance/essential-oil tolerance, current routine depth, and the chosen avatar skin tone. Still under two minutes end-to-end.

**New opening aesthetic.**
The welcome screen's existing stock photo is replaced with something more aesthetic and catchy — warm golden-hour skincare still life (serum bottle, soft drapery, morning light) rather than a model mid-spray. Same for the "Re-scan anytime" hero on the home screen: a cleaner close-up of texture/skin/product that reads as skincare, not stock. Every screen is re-measured to fit any modern iPhone — from an iPhone 12 or 13 up through iPhone 17 Pro, iPhone 18 Pro, and the folding iPhone Duo — so nothing gets cut off on a smaller device and nothing floats awkwardly on a larger one.

## User flow

1. First-time user → welcome screen (new aesthetic hero) → face scan *or* quiz.
2. Quiz runs for 8 questions, ending on avatar selection.
3. Home screen loads with the user's AM/PM routine, each line showing the real product's packaging shot, step number, safety badges.
4. Tapping a product → detail page with real photo, honest retailer buttons, review quotes, ingredient deep-dive.
5. "What's popular near you" rail on home → same honest-image + correct-link treatment.
6. Beauty tab → live grid of skincare-enhanced makeup, filterable by the user's skin type.
7. Ask NIRA tab → full-screen coach conversation, starter prompts, history.
8. Profile tab → visual face map with circled concern zones, written descriptions, avatar/region/reminders controls.

## UI/UX feel

Warm, editorial, grown-up. Cream background, deep brown and clay accents, generous white space, serif headlines paired with a soft sans-serif. No violet gradients, no purple glows, no AI-looking emoji. The face map uses soft hand-drawn circles with gentle labels, not clinical callouts. Every screen flexes across the full modern iPhone range — iPhone 12 and 13 at the small end up through iPhone 17 Pro, iPhone 18 Pro, and the folding iPhone Duo — with the bottom navigation and floating Ask NIRA button sitting cleanly above the home indicator on every one of them.

## Implementation phases

**Phase 1 — built now (MVP)**
- Live product catalog powering routine, Beauty tab, and trending rail
- Products tab replaced by full-screen Ask NIRA
- Beauty tab reshaped around skincare-enhanced makeup + tinted SPF + treatment lip/eye, live
- Retailer buttons cleaned: only real stockists; Amazon always routes via the user's affiliate storefront; link/image mismatch bug fixed
- Product detail page: 2–4 curated real-reviewer quotes per hero product, refreshed weekly
- Profile face map: avatar picker (light/medium/deep) + circled concern zones + written descriptions per concern
- Quiz expanded to 8 questions including zone-of-concern, climate, sensitivities, routine depth, avatar
- New welcome and home hero imagery (aesthetic, skincare-still-life)
- Responsive layout pass across every screen, covering every iPhone from the iPhone 12 / 13 at the small end up through iPhone 17 Pro, iPhone 18 Pro, and the folding iPhone Duo

**Phase 2 — later**
- Live deals with strike-through pricing (likely editor-curated weekly, or Amazon PA-API once the Associates account qualifies)
- User-written reviews inside NIRA, filtered by skin profile
- Barcode scanner → look up any bottle → "good for your skin?" verdict
- Shade-match helper for foundation/tinted SPF using an inner-forearm photo

**Phase 3 — later still**
- Routine streak + weekly skin report card
- Shelf-life PAO tracker (tap "Opened today", get expiry nudge)
- Shareable "My Shelf" card for Instagram/TikTok
- Cycle-aware suggestions (opt-in)

## Assumptions

- Review quotes are shown with source credit (store + reviewer first name/initial) so attribution is clear, not re-presented as NIRA's own copy.
- The weekly review refresh runs for hero products only (the ones that appear across many users' routines), not the full tail — scaling to the full tail belongs to a later phase.
- The three avatar options cover light, medium, and deep skin tones. Nothing more granular at MVP.
- The face map uses the same stylized illustration across avatars, retinted; no per-avatar bespoke art at MVP.
- Each brand's "which stores sell it" relationship is set once from public retailer listings; drift gets corrected on the weekly catalog refresh.
- The Beauty tab shares the same underlying catalog as skincare products; it isn't a separate pipeline.
- The welcome and re-scan hero images are generated / sourced to match the warm editorial feel and are royalty-free.
- Affiliate links on Amazon always carry the existing affiliate tag; non-Amazon retailer buttons are plain deep links, no affiliate program assumed.
- Written concern descriptions (two to three sentences each) are authored once per concern, not per user.
- The existing tab setup stays at four slots — Home, Routine, Beauty, Ask NIRA — with Profile reached from the top-right of the home screen rather than a fifth tab.
- No new login or account requirement — the device identity keeps powering profiles and history.
- Device support covers every modern iPhone from the iPhone 12 / 13 generation through the latest Pro and the folding iPhone Duo; sizes in between adapt by flexing, not by hard-coded breakpoints per model.
