# Cepa Android frontend

Flutter frontend for onion quality inspection. Open this folder in Android Studio.

## Implemented

- Login: username `demo`, password `cepa123`; validation error and password visibility toggle. Demo session is held in memory and resets on restart.
- Home: hero, weekly summary, recent inspections, and inspection-specific PDF actions.
- History: search by date/batch ID, type tabs, freshness filter, empty state and clear actions. Filters and scroll state survive Home/History navigation in the current session.
- Camera: embedded live preview, in-app shutter capture, gallery picker, bundled sample fallback and capture guidance.
- Processing, Detected Onions and Batch Results: complete simulated scan flow with all checklist stages, persistent captured image, unique batch metadata, detection overlays, grade chart and defect summary.
- Gas: changing simulated Gas Response, VOC Response, NH3 Response and Temperature cards. Stopping a run creates a mock Gas History entry. Values are relative/index values. Humidity stays in the data model and is not displayed.
- Profile: locally persisted account fields and notification toggles, language/help/about actions, and logout.
- Languages: centralized English, Hindi and Marathi UI text with an app-wide selector. Cepa branding remains unchanged.
- Reports: ML/image and Gas PDF reports use their corresponding approved reference formats and inspection-specific data; Android's share sheet provides save/share options.
- Bottom navigation connects Home, History, Camera, Gas and Profile. Android Back from a primary tab returns Home.

Mock records, weekly summary and credentials are centralized in `lib/data/mock_data.dart`.
The weekly totals represent a separate sample aggregate; the history preview is not a full weekly ledger.
No authentication service, backend, database, ML or live hardware integration is included.
The tested Firebase paths and field names are recorded in `lib/data/gas_data.dart` as a future adapter contract; this build does not initialize Firebase or modify the hardware project.

## Assets and references

See `assets/README.md` for replaceable artwork and font provenance.
Original UI images in `../UI_Ref_Images` and approved report PDFs in `../Document` are read-only references and are not bundled.

## Verification

```sh
flutter analyze
flutter test
flutter build apk --debug
```

Optional review previews (not baseline assertions in the regular test run):

```sh
flutter test --update-goldens --dart-define=CAPTURE_UI=true
```

Previews are written to `build/previews/`. Tests cover demo login, password visibility/keyboard submission, navigation, History search/filters, and narrow/tablet widths with enlarged text.
