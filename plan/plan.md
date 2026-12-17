# NIRA — Accounts, Privacy Protection, Photo Consent and Voice Questions

NIRA is a skincare companion that reads a person's skin from a face scan or quiz and builds a routine around products they already own.
This update adds personal accounts, clear consent and legal wording around photos, encrypted on-phone photo storage, and the ability to ask NIRA questions out loud.

## Who it's for
- People using NIRA who want their profile, routine and shelf tied to their own account.
- The app owner, who needs NIRA to meet privacy rules and App Store / Google Play review standards before launch.

## Where user information lives today (for context)
- **Today:** there is no login. Each phone gets a random ID, and the profile, quiz answers, routine and shelf are saved on NIRA's server under that ID. Losing or changing the phone means losing everything.
- **Face scan photos:** sent once to the AI to read the skin, then kept only on the phone. They are never saved on the server.
- **Progress photos:** kept only on the phone, but not yet encrypted.
- **AI:** NIRA does not train its own model. Questions and photos go to a third-party AI (Google Gemini, through Emergent's managed AI key) only to produce an answer.

## Core features and experience

**1. Email + password accounts (required before the scan or quiz)**
- New users create an account with name, email and password before scanning or taking the quiz. Returning users sign in.
- Passwords are stored only as one-way scrambled hashes, never readable, even by NIRA.
- People stay signed in on their phone. Their session key is kept in the phone's secure keychain.
- "Forgot password" emails a 6-digit reset code, sent through Emergent's managed email service.
- Everything (profile, scan results, routine, shelf, coach history) belongs to the account. Each person can only ever see their own data.
- People already using NIRA on this phone keep their data: when they create an account on the same phone, their existing profile, routine and shelf move into it.
- **Delete my account** in Profile permanently erases the account and all server data, and clears photos from the phone (an App Store requirement).
- **Download my data** in Profile sends a copy of everything NIRA holds to the person's email.
- An admin account for the owner is created automatically, with its login details saved privately for the owner. It is for signing in and testing only; there is no admin dashboard in this phase.

**2. Consent and legal wording around photos**
- Before the first face scan, a consent screen explains in plain language:
  - The photo is analysed by a third-party AI to estimate skin type and visible concerns.
  - The photo is not stored on NIRA's servers. It stays encrypted on the phone and can be deleted at any time.
  - Only the results (skin type, concerns, circled areas) are saved to the account.
  - Face images may count as biometric data in some places (e.g. EU/UK GDPR, Illinois, Texas, Washington). NIRA does not use them to identify anyone.
  - NIRA offers cosmetic guidance, not a medical diagnosis.
- The person ticks "I agree" (with links to the Privacy Policy and Terms) before the camera opens. Consent is recorded with the date and policy version, and can be withdrawn in Profile, which deletes stored photos.
- A shorter notice appears before shelf and progress photos ("used only to read product labels / track your skin; not shared or sold").
- In-app **Privacy Policy** and **Terms of Use** pages use standard template wording covering:
  - what is collected and why, and the third parties involved (AI provider, email service, hosting)
  - how long data is kept, and the user's rights (access, deletion, correction, withdrawing consent)
  - age requirement, the not-medical-advice disclaimer, affiliate-link disclosure, and contact details
- Sign-up requires accepting the Terms and Privacy Policy.

**3. Encrypted progress and scan photos (on phone only)**
- Face scan and progress photos are saved on the phone with AES-256 encryption. The key is kept in the phone's secure keychain, so the photo files can't be read even if copied off the phone.
- Photos never sync to the server. Deleting the app, signing out "and remove photos", or deleting the account removes them.
- All traffic between the app and server is encrypted in transit (HTTPS). Server data is encrypted at rest by the hosting provider.

**4. Permissions: explained up front, asked when needed**
- A new "Before you start" screen after sign-up lists Camera (scan and product photos), Photos (pick existing pictures) and Microphone (voice questions), each with a one-line reason.
- The phone's own permission pop-ups appear the first time each feature is used, not all at once. Apple and Google recommend this and it raises approval rates. A pop-up for a feature someone never uses is a common reason for rejection.
- If someone declines, that feature explains why it's useful and offers "Open Settings". The rest of the app keeps working.
- The App Store and Play Store permission descriptions are included in the app build, so the store pop-ups show NIRA's wording automatically once published.

**5. Voice questions in Ask NIRA**
- A microphone button next to the text box records a spoken question. It is turned into text by AI speech recognition and sent like a typed question.
- The recording is used only to create the text and is not stored.

## Data and AI training guidance (built into the policy)
- **Kept on the server:** account (name, email, hashed password), skin profile (skin type, concerns, zones, sensitivities, climate, routine length, tone), scan results (no photos), shelf products and verdicts, routine choices, consent records, and a limited-time coach chat history.
- **Never on the server:** face photos, progress photos, shelf photos, voice recordings.
- **Model training:** not part of this phase. Photos and chats are not used to train anything.
  - A future opt-in "Help improve NIRA" switch (off by default) could share de-identified results only, such as skin type, concerns and which products worked. Faces, names and emails would never be shared.

## User flow
1. Welcome → **Create account** (name, email, password, accept Terms & Privacy) or **Sign in**.
2. "Before you start" screen explains camera, photos and microphone → Continue.
3. Choose face scan or quiz. If scanning, the consent screen comes first → I agree → camera permission pop-up → scan → results.
4. Home, Routine, Beauty, Ask NIRA work as today, now tied to the account. In Ask NIRA, tap the mic → microphone pop-up the first time → speak → answer.
5. Profile → Privacy & data: view policies, withdraw photo consent, delete photos, download my data, sign out, delete account.

## UI/UX feel
- Same calm, warm NIRA look. Sign-in screens are simple single-column forms with large fields and clear error messages.
- Legal text is written plainly with short bullet points, and the full policy is one tap away.
- The consent screen uses one clear "I agree and continue" button and never pre-ticks consent.

## Implementation phases
- **Phase 1 (MVP, built now):**
  - Email + password accounts, password reset by email code, and moving existing data into the new account.
  - Data separated per account, account deletion and data download.
  - Photo consent screens, Privacy Policy and Terms pages, and the "Before you start" permissions screen.
  - Encrypted on-phone storage for scan and progress photos.
  - Microphone permission and voice questions in Ask NIRA.
- **Phase 2:**
  - Sign in with Apple and Google.
  - Optional encrypted cloud backup of progress photos.
  - Two-step verification for accounts.
  - Automatic deletion of old coach chats after a set time.
- **Phase 3:**
  - Opt-in de-identified data sharing to improve recommendations.
  - Region-specific cookie and consent wording (EU/UK).
  - Admin dashboard for support and data requests.

## Assumptions
- **Contact email:** a dedicated NIRA address is recommended over a personal email, e.g. privacy@ or hello@ on a NIRA domain, or a free mailbox created for NIRA. The policies show the editable placeholder "privacy@nira-app.com" until the owner supplies the real address and company name, both changeable in one place.
- **Legal text:** the Privacy Policy and Terms use standard template wording. They are not legal advice and should be reviewed by a lawyer before launch.
- **Minimum age:** 16 and up, stated at sign-up, which avoids extra parental-consent rules in the EU and US.
- **Sign-in rules:** sign-in uses email + password only in this phase. Passwords need at least 8 characters. Email verification at sign-up is not required in this phase; the reset code proves ownership when needed.
- **Admin account:** login details are kept in the project's private credentials file, not shown in the app.
- **Coach chats:** saved on the server for 90 days, then deleted.
- **Region:** region and budget settings stay on the phone, as today.
- **Voice questions:** use Emergent's managed AI key for speech recognition, with no extra setup. Voice works in Expo Go and on devices. In the web preview it depends on the browser.
- **Photo encryption:** the existing unencrypted progress photos on a phone are encrypted automatically the first time the person signs in.
- **Store submission:** permission descriptions are added to the app configuration now. Store review itself happens when the owner publishes with the Publish button.
