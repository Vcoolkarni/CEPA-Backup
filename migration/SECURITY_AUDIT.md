# Pre-publication security and rights audit

Checked locally on 1 November 2026. A scan is not a guarantee; inspect the
exact staged paths and diff again before any push. No secret values are
recorded here.

- `Backend/.env.example` contains placeholders only. No real Backend `.env`
  was found in the scoped top level. Do not stage any future `.env`.
- `Frontend/cepa/android/app/google-services.json` exists but is ignored and
  must be restored privately. `lib/firebase_options.dart` includes generated
  Firebase **client** identifiers/API key. Such client config is not an admin
  credential, but Firebase security depends on project rules and authorized
  app registration; review with the owner before publication.
- No `service-account.json`, `.jks`, `.keystore`, `.p12`, or `.pem` file was
  found outside generated/dependency trees by the name scan. This does not
  prove archives or user photos are free of secrets/personal data.
- A content-pattern scan found only generated Firebase client config and
  placeholder PostgreSQL URLs in tests among candidate source files. Do not
  print or stage secrets discovered by future scans. Old credentials shared in
  chat or on expired Hostinger should be considered exposed and rotated, not
  copied into a new deployment.
- Real scan photos, reports, dataset images/ZIPs and source attribution with
  unresolved upstream rights are excluded from Git publication. Keep the
  detailed local inventory and binary archives in a private rights-aware
  transfer, not a public Git repo.
- Model weights are present and hashed but not automatically licensed for
  redistribution. Transfer privately until the dataset/model terms are
  established. Git LFS 3.7.1 is installed and could be used for **approved**
  weights later; it is not a reason to bypass rights review.
- The root is now a local Git checkout. The initial 236-file staging review
  found zero forbidden model/archive/APK/credential/personal-image paths and
  no staged file above 10 MB. Secret-pattern hits were placeholder URLs in
  `.env.example`/tests/docs; the Firebase client API key was identified in
  `firebase_options.dart` (not an admin secret). Existing source/font files
  caused whitespace warnings in `git diff --cached --check`; they were not
  rewritten merely for migration. Re-run staged-list/content checks before
  any future push. Never force-add ignored private files merely to make a
  repository appear complete.

Outstanding blocker: the connected account can access `Vcoolkarni` but
`Vcoolkarni/CEPA` returned 404 and was absent from the repository listing.
No private target, push, or repository visibility has been verified.
