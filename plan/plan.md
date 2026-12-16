# NIRA — Push Code to GitHub (no app changes)

NIRA's full code (the mobile app and its server) gets pushed to the owner's GitHub repository.
Pushing is done with Emergent's own "Save to GitHub" button. Nothing in NIRA changes.

## Who it's for
The NIRA owner, who wants a copy of the code in their GitHub repository.

## Core features and experience
- **Save to GitHub:** a button in the chat screen. It sends the whole codebase to a chosen repository and branch.
- **Requirements:**
  - A paid Emergent plan.
  - GitHub connected to the Emergent profile.
  - Write access to the chosen repository.
- **What gets pushed:** all the app code, including the generated product and cover images.
  - Secret keys are not included. They stay in Emergent's secure settings, outside the code.

## User flow
1. **Connect GitHub (only once):** click the profile → **Connect GitHub**, then allow Emergent to access your repositories on GitHub.
2. **Push:** click **Save to GitHub** in the chat, pick the repository and branch (or create a new branch), then click **PUSH TO GITHUB**. No commit message is needed.
3. **If it fails:**
   - **"Conflict detected":** push to a new branch and merge it on GitHub later.
   - **Connection problems:** on GitHub, go to Settings → Applications → Installed GitHub Apps, uninstall "Emergent", then connect again from the Emergent profile.
   - **Permission errors:** check you have write access to the repository, or create a new repository for this project.
   - **Still failing:** email support@emergent.sh with a screenshot, the job ID (the (i) button at the top right of the chat) and a short description.

## UI/UX feel
No change to NIRA.

## Implementation phases
- **Phase 1 (now):** no build work. The owner pushes with Save to GitHub.
- **Phase 2 (optional, later):** a short README in the repository explaining what NIRA does and how it's organised.
- **Phase 3 (optional, later):** a regular habit of pushing after each feature, so GitHub always holds the latest version.

## Assumptions
- The push can't be done from inside the chat; only the Save to GitHub button can do it.
- The owner already has, or will create, a GitHub repository to receive the code.
- No code changes are wanted before the push.
