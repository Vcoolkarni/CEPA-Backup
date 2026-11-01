# Test map

- Backend: `cd Backend`; `python -m unittest discover -v`; syntax checks with
  `python -m py_compile ...`. Portable tests mock or use SQLite where
  appropriate; PostgreSQL-only claim locking needs a real Neon smoke run.
- OnionAI bulb: `cd 'onionAI project'`; `python -m unittest -v
  test_pipeline.py test_onion_worker.py` (34 maintained tests in the previous
  local run). Broad discovery includes a legacy absolute-path segmentation
  test that fails when `C:\onionAI project` does not exist.
- Plant research: run the classification and autonomous curation test
  discovery commands in `migration/VERIFICATION_CHECKLIST.md`. They do not
  establish expert disease accuracy.
- Flutter: `cd Frontend/cepa`; `flutter analyze`; `flutter test`; build with
  the actual `CEPA_BACKEND_URL`. Widget tests include auth, history,
  multi-onion result cards, reports and gas live/offline presentation.
- Hosted end-to-end: only after Neon/Render exist, verify DB migrations,
  HTTPS health, auth, batch/image, job claim/download/result, Flutter
  result/history, PDF and physical gas reading separately. No mocked local
  suite is a substitute for this.
