# CEPA architecture

## App, backend and worker

```mermaid
flowchart LR
  F[Flutter Android] -->|JWT / batches / image / job / history| B[FastAPI]
  B --> P[(Neon PostgreSQL — planned)]
  W[RTX laptop OnionAI worker] -->|worker token / claim / image / result| B
  W --> M[Bulb ML checkpoints]
  F -->|gas status and readings| G[(Firebase Realtime Database)]
```

## Asynchronous bulb inspection

```mermaid
sequenceDiagram
  participant F as Flutter
  participant B as FastAPI
  participant D as PostgreSQL
  participant W as OnionAI worker
  F->>B: JWT batch + image + POST /api/ml/jobs
  B->>D: pending job + original image bytes
  W->>B: GET /api/ml/jobs/next (worker token)
  B->>D: claim pending → processing (SKIP LOCKED)
  W->>B: GET /api/ml/jobs/{id}/image
  W->>W: analyze_image(reference_confirmed=True)
  W->>B: POST /api/ml/jobs/{id}/result
  B->>D: persist result + completed atomically
  F->>B: poll job; GET batch ML result
```

```mermaid
flowchart TD
  I[Image] --> S[Onion/reference segmentation]
  I --> Y[YOLO defect detection]
  S --> R{50×50 mm reference genuinely confirmed?}
  R -->|yes| Z[Physical diameter]
  R -->|no| U[Size unavailable]
  Y --> A[Defect-to-onion association]
  Z --> Q[Quality and grade rules]
  U --> Q
  A --> Q
  Q --> O[Per-onion + batch JSON / reports]
```

```mermaid
flowchart LR
  E[ESP8266 firmware — not in workspace] -->|sensor upload, external configuration| G[(Firebase RTDB)]
  G -->|current reading + status paths| FS[Flutter FirebaseGasService]
  FS --> UI[Live/offline gas screen]
```

## Research boundary and database

```mermaid
flowchart LR
  C[COLD image-level labels] --> X[Binary EfficientNet-B0 research]
  D[App/School detection ZIPs] --> V[Automated curation + quarantine]
  X -. not integrated .-> F[Production Flutter/worker]
  V -. not approved for training .-> F
```

```mermaid
erDiagram
  users ||--o{ batches : owns
  batches ||--o{ onions : contains
  onions ||--o{ defects : has
  batches ||--o{ ml_jobs : queues
  batches ||--o| batch_images : stores
```

Statuses: `pending → processing → completed`; processing failures return to
`pending` below the retry limit, otherwise `failed`. Stale processing jobs
are recovered before the next claim. This diagram describes implemented API
logic, not a verified Neon/Render deployment.
