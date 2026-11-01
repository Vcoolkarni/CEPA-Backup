# Flutter Android app

`Frontend/cepa/lib/main.dart` starts the app and Firebase. `lib/services/
cepa_api_service.dart` handles JWT-authenticated FastAPI calls, batch upload,
job polling/result retrieval and errors. `auth_session_store.dart` persists
the session. `multi_image_inspection_service.dart` contains current
multi-image aggregation and the configured demonstration size override;
read `lib/config/demo_config.dart` before changing grade/size display.

Screens in `lib/screens/` cover login/sign-up, home, camera, processing,
detected onions, results/reports, history, gas, profile and AI suggestions.
`lib/services/pdf_report_service.dart` generates reports. UI assets/fonts
are declared in `pubspec.yaml`; `pubspec.lock` is part of the source handoff.
The backend URL is a compile-time `CEPA_BACKEND_URL` Dart define. Build a new
APK for a new backend; do not ship a guessed URL or worker token. Native
Android authentication is separate from Firebase gas data.

Run `flutter pub get`, `flutter analyze`, `flutter test`, and an Android debug
build from `Frontend/cepa`. An Android Firebase client configuration file is
needed at `android/app/google-services.json` but is intentionally excluded
from Git pending authorized private restoration. `lib/firebase_options.dart`
contains generated client identifiers and should remain aligned with the
same Firebase project.
