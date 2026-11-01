# New-laptop verification checklist

Use PowerShell. Never paste secrets into chat or commit them. Commands assume
the clone is `C:\Cepa`; adjust the root if different. **These steps have not
been tested on a new laptop.**

1. `git --version`; `git lfs version`; `flutter --version`;
   `flutter doctor -v`; `python --version`; `nvidia-smi` (if NVIDIA GPU).
2. Verify the two required bulb checkpoints against
   `migration/MODEL_AND_ARCHIVE_HASHES.md` with `Get-FileHash -Algorithm SHA256`.
3. Backend: `cd C:\Cepa\Backend`; create/activate its Python 3.14 virtual
   environment; `pip install -r requirements.txt -r requirements-dev.txt`;
   `python -m py_compile main.py database.py auth.py ml_results.py ml_jobs.py`;
   `python -m unittest discover -v`.
4. OnionAI: `cd 'C:\Cepa\onionAI project'`; create its Python 3.13 environment;
   install GPU-compatible PyTorch then `requirements-demo.txt`;
   `python -m unittest -v test_pipeline.py test_onion_worker.py`;
   confirm `torch.cuda.is_available()` only if CUDA is expected.
5. Research-only: from the OnionAI directory run
   `python -m unittest discover -s plant_disease\classification -p 'test_*.py' -v`
   and `python -m unittest discover -s plant_disease\curation\autonomous -p 'test_*.py' -v`.
6. Flutter: `cd C:\Cepa\Frontend\cepa`; `flutter pub get`;
   `flutter analyze`; `flutter test`; configure authorized Firebase client
   file if needed; `flutter build apk --debug
   --dart-define=CEPA_BACKEND_URL=https://<actual-service>.onrender.com`.
7. Disposable database only: use `Backend/NEON_RENDER_SETUP.md` and run
   `python scripts\validate_fresh_postgres.py --prompt` with direct and pooled
   Neon URLs. It refuses a non-empty schema and **leaves test records**.
8. Hosted end-to-end (only after approved deployment): `/health`, register,
   login, create owned batch, upload image, worker claim/download/infer/result,
   Flutter result/history, gas sensor live/offline. Do not claim success from
   local mocks alone.

Known unrelated legacy test: broad `unittest discover` in OnionAI imports
`test_seg_real.py`, which references an old absolute `C:\onionAI project` path
and fails when that path does not exist. The maintained worker/pipeline suite
is the supported 34-test gate; do not edit model code merely to hide this.
