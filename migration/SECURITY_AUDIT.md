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
- The current project root is not yet a Git checkout. Before any initial
  commit or push, inspect `git status --short`, `git diff --cached --name-only`,
  `git diff --cached --check`, and a staged content scan. Never force-add an
  ignored private file merely to make a repository appear complete.

Outstanding blocker: the connected account can access `Vcoolkarni` but
`Vcoolkarni/CEPA` returned 404 and was absent from the repository listing.
No private target, push, or repository visibility has been verified.
