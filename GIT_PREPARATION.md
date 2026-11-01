# Historical pre-Git preparation — see MIGRATION_HANDOFF.md

This older note predates the local monorepo initialization. The root now has
an audited local `main` commit, but **no remote or GitHub push**. Follow
`MIGRATION_HANDOFF.md` and `migration/SECURITY_AUDIT.md` for current status.

# CEPA source-control preparation (historical)

The root, Backend, Flutter, and OnionAI folders are not Git checkouts. Nothing was initialized, committed, pushed, or uploaded.

## Recommended repository boundary

Start with a **private Backend-only repository** for the Render demo. Its root can be `C:\Cepa\Backend`, matching `main:app`, `requirements.txt`, `.python-version`, and `migrations/`. This avoids accidentally uploading the OnionAI models, training datasets, review assets, phone APKs, or Flutter Firebase project configuration. Keep the laptop worker and Flutter source local until their separate publication decisions are made. A later monorepo is possible, but only after a deliberate allowlist review; the root `.gitignore` is a safety net, not a substitute for review.

## Local inventory and exclusions

- `C:\Cepa\cepa_backend_snapshot.tar.gz` is a local archive; do not publish it. No backup contents were inspected.
- `C:\Cepa\onionAI project` contains model checkpoints (`*.pt`), source archives (`*.zip`), derived datasets, real images, reports, training runs and curation assets. These are not needed by the Render FastAPI service and are ignored by the new root/OnionAI rules.
- `C:\Cepa\Frontend\cepa` contains generated APK/build output and `android/app/google-services.json`. The latter is Firebase client configuration rather than a server-side credential, but it is excluded from future Git preparation pending a Flutter publication/build-provisioning decision. `lib/firebase_options.dart` remains source-required and should be reviewed before any Flutter publication.
- The Backend `.venv`, local `.env*`, caches, database files, test photos and logs are ignored. The worker token, JWT secret, and database URL must be supplied via private environment variables, never committed.

No `.env`, private-key, keystore, or service-account file was found in the scoped source inventory. A path-based scan found Firebase client configuration and authentication-related source code, not evidence of a hard-coded backend production secret. This is not a guarantee that arbitrary archives or image metadata are free of sensitive data; review the exact staged file list before any future commit. `.gitignore` does not remove already-tracked files and `git add -f` can bypass it.

## Pre-publish checks (only after repository creation is explicitly approved)

From the proposed Backend repository, inspect `git status --short`, `git diff --cached --name-only`, and the full staged diff. Confirm no `.env`, credential, image, archive, checkpoint, or dataset has been staged. Do not use `git add .` without that review. Publishing remains outside this preparation request.
