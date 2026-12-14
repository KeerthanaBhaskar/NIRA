# NIRA — Clearer Trending Heading, Smart Product Autocomplete, One-Photo Shelf Scan

NIRA is a skincare companion that builds an AM/PM routine around a person's skin and the products they already own.
This update makes adding owned products fast and reliable, whether by typing or by one photo of the whole shelf, and tidies the Home trending heading.

## Who it's for
People setting up NIRA who already own a skincare collection. This includes niche or K-beauty brands such as Medicube, and people who can't easily photograph each bottle.

## Core features and experience

**1. Trending heading (Home)**
- New wording: **"Trending US · Week of Dec 14"** as a small label, with **"What's popular"** as the heading.
- "Near you" and the "W51" week code are removed. The date is the Monday of the current week and changes every week.
- The country follows the person's region, e.g. "Trending FR · Week of Dec 14".

**2. Type-ahead product suggestions (My Shelf)**
- A dropdown of matching products appears as the person types, starting from 2 letters.
  - Typing a brand alone (e.g. "Medicube") lists that brand's products.
  - Typing more narrows the list (e.g. "Medicube pore" leads to "Zero Pore Pad 2.0").
- Suggestions come from three sources, merged with duplicates removed:
  1. NIRA's own product list (shown first).
  2. The live product database (Open Beauty Facts).
  3. AI suggestions, which cover brands missing from the other two.
- Each suggestion shows the brand, product name and step (Cleanser, Toner pad, Serum…). Tapping one fills in the details form for a quick check, then adds it.
- If nothing fits, "Add '…' as typed" stays at the bottom of the list.
- AI suggestions wait until the person stops typing for a moment, and repeat searches are remembered. This keeps the cost of AI use low.

**3. One photo of the whole shelf**
- A new **"Photograph my whole shelf"** option sits next to "Snap the bottle" and "From photos".
- The AI reads every product it can see in one picture, up to 12.
- A checklist shows each product found, with brand, name and step, all ticked by default.
  - The person can untick wrong items, fix a name or step, then tap **"Add selected"**.
- Each added product gets the usual NIRA verdict ("Keep using" or "Swap suggested" with a reason). The routine updates to work around them.
- If no products can be read, the person is asked to try a closer, clearer photo or to type the names.

**4. One Ask NIRA, no pop-up**
- The floating Ask NIRA button and its pop-up chat are removed from Home and from every other screen that has one.
- The **Ask NIRA tab** is now the only place to chat with the coach, so there are never two separate conversations.
- On a product page, "Ask NIRA about this" switches to the Ask NIRA tab. The chat opens with that product already loaded, showing product-specific starter questions (e.g. "Is this safe for my skin?").

## User flow
1. Home shows "Trending US · Week of Dec 14" above "What's popular".
2. Person opens **My Shelf** (from Home, Profile or right after a scan).
3. **Typing:** enters "Medicube", sees a dropdown of Medicube products, taps one, confirms the step, and it's added with a verdict.
4. **Whole-shelf photo:** taps "Photograph my whole shelf", takes or picks one photo, reviews the checklist, unticks mistakes, then taps "Add selected". Verdicts appear one by one.
5. Returns to Home or Routine, where owned products appear as "You own this" and poor fits show a "Better fit" swap.

## UI/UX feel
- Same calm, warm NIRA look.
- The dropdown sits right under the search box, with clear rows of at least 48px.
  - A tiny label marks AI-sourced rows ("suggested").
  - A small spinner shows while more results load.
- The checklist is a simple list with tick boxes, editable names and step chips, and one clear main button.
- It works one-handed on phones and stays centred on tablets and foldables.

## Implementation phases
- **Phase 1 (MVP, built now):**
  - New trending heading with the week-of date.
  - Type-ahead suggestions from all three sources.
  - Whole-shelf photo with a confirmation checklist.
  - Verdicts and routine updates for everything added.
  - Remove the Ask NIRA pop-up and send every Ask NIRA entry to the tab.
- **Phase 2:**
  - Tag the time of day per product from the label (e.g. "night cream" → PM only).
  - Read the ingredient list from the bottle to check for clashes between owned products (e.g. retinol with acids).
- **Phase 3:**
  - Remember the person's past searches.
  - Barcode scanning for instant matches.
  - "Running low" refill reminders per owned product.

## Assumptions
- "Week of" shows the Monday of the current week, formatted as "Dec 14", and follows the selected region's country code.
- The heading keeps its current position. Only the text changes.
- Suggestions start after 2 letters and show up to 10 results. NIRA's own products show first, then the live database, then AI.
- AI suggestions only list products the AI is confident are real. Anything unknown can still be added as typed.
- The whole-shelf photo reads up to 12 products. Unclear or half-hidden items may be missed, and the person can add them by typing.
- Adding many products at once uses the existing hourly limits (30 adds per hour). The person is told if they hit the limit.
- Shelf photos are only used to read the labels and are not saved anywhere.
- The pop-up is removed everywhere, not just Home, so the app has one consistent Ask NIRA. The product-page shortcut is kept but now goes to the tab.
- The Ask NIRA tab keeps one ongoing conversation while the app is open. Opening it from a product page starts that conversation with the product loaded.
- The checklist is used only for the whole-shelf photo. Single-bottle photos keep the existing quick check form.
