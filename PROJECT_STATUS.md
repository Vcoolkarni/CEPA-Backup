# CEPA component status — 1 November 2026

| Component | Status | Evidence / next gate |
| --- | --- | --- |
| Flutter bulb app | Working locally | Analyzer and widget tests pass; physical phone against new HTTPS backend unverified. |
| Backend API | Working in local tests | Auth/batch/image/job/result/history/suggestion suite passes. Real Neon smoke pending. |
| Bulb OnionAI worker/pipeline | Working locally | Focused 34-test suite passes; no new hosted job tested. |
| Bulb model checkpoints | Present locally | Key checkpoint SHA-256 values in `migration/MODEL_AND_ARCHIVE_HASHES.md`. |
| Firebase gas view | Integrated in Flutter | Real sensor/project permissions not verified in this migration. Android Firebase config needs private restoration. |
| Neon database | Pending | Fresh project reported by user; no URL entered or migration applied. |
| Render web service | Pending | Setup documented; no service created/deployed. |
| Plant-disease model | Experimental only | Binary source-label research baseline; not field-capable or four-class validated. |
| Plant-disease dataset | Blocked for training | Zero expert-confirmed training examples; rights/identity gates remain. |
| ESP8266 firmware | Missing from workspace | No `.ino` or hardware source found; request separately. |
| Private GitHub monorepo | Local preparation only | `Vcoolkarni/CEPA` returned 404 for connected account; no push verified. |

Do not mark any pending item complete without direct verification. The
generated `migration/LOCAL_INVENTORY.csv` is a local 70,000+ file transfer
inventory, not a list of files safe to publish.
