# CEPA environment variables — placeholders only

Never commit real values. Use a private local environment or Render's secret
settings. Do not place worker/backend secrets in the APK.

| Component | Variable | Meaning / example |
| --- | --- | --- |
| Backend | `DATABASE_URL` | Neon pooled PostgreSQL URL, `postgresql://<role>:<password>@<pooler-host>/<db>?sslmode=require` |
| Backend | `JWT_SECRET_KEY` | New random secret, `<random-jwt-secret>` |
| Backend and laptop worker | `ONIONAI_WORKER_TOKEN` | Same separate random token in both environments, `<random-worker-token>` |
| Backend | `CEPA_IMAGE_STORAGE` | `database` for Render Free; `filesystem` only with verified persistent storage |
| Backend, filesystem mode only | `CEPA_IMAGE_STORAGE_DIR` | Private persistent image directory; not used in database mode |
| Worker | `ONIONAI_BACKEND_URL` | Actual HTTPS Render URL, `https://<service>.onrender.com` |
| Worker | `ONIONAI_WORKER_ID` | Stable identifier, e.g. `onionai-rtx4050` |
| Worker / pipeline | `ONIONAI_DEVICE` | `cpu` default or a verified CUDA device |
| Flutter build | `CEPA_BACKEND_URL` | Supplied with `--dart-define=CEPA_BACKEND_URL=https://<service>.onrender.com` |
| Disposable DB smoke | `CEPA_TEST_DATABASE_URL` | **Direct**, empty Neon test database; alternatively hidden `--prompt` |
| Disposable DB smoke | `CEPA_TEST_POOLED_DATABASE_URL` | Matching pooled URL for API smoke; optional hidden `--prompt` |

Firebase uses generated client configuration in
`Frontend/cepa/lib/firebase_options.dart` and the separately provisioned
`Frontend/cepa/android/app/google-services.json`; these are **not** backend
environment secrets. The Realtime Database project, rules, and ESP8266
credentials are external and must be recovered from the authorized Firebase
owner. Do not invent them. `Backend/.env.example` is placeholder-only.
