# Firebase gas sensor integration

`Frontend/cepa/lib/services/firebase_gas_service.dart` reads the Realtime
Database using `CepaFirebaseContract` in `lib/data/gas_data.dart`. Current
reading path: `/devices/cepa_01/current`; device status path:
`/devices/cepa_01/status`. The freshness timeout is 30 seconds. The app
distinguishes loading, live, offline, and error states instead of inventing
readings. Firebase initialization is in `lib/main.dart` and generated client
options are in `lib/firebase_options.dart`.

`android/app/google-services.json` is present on the old laptop but excluded
from Git; restore it privately or regenerate with authorized Firebase access.
Realtime Database rules, the hardware writer, project ownership, and a live
sensor reading were **not** validated during monorepo preparation. Firebase
client API keys are not server secrets, but rules and project access still
require owner review. Do not change gas paths to suit migration.
