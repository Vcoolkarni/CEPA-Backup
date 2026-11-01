import 'dart:convert';
import 'dart:io';

import 'package:cepa/main.dart';
import 'package:cepa/models/suggestion_report.dart';
import 'package:cepa/data/gas_data.dart';
import 'package:cepa/data/mock_data.dart';
import 'package:cepa/l10n/cepa_localizations.dart';
import 'package:cepa/screens/home_screen.dart';
import 'package:cepa/screens/history_screen.dart';
import 'package:cepa/screens/camera_screen.dart';
import 'package:cepa/screens/detected_screen.dart';
import 'package:cepa/screens/gas_screen.dart';
import 'package:cepa/screens/profile_screen.dart';
import 'package:cepa/screens/report_screen.dart';
import 'package:cepa/services/cepa_api_service.dart';
import 'package:cepa/services/pdf_report_service.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _FakeCepaApi implements CepaApi {
  final ValueNotifier<CepaAuthState> _authState = ValueNotifier(
    CepaAuthState.loading,
  );

  @override
  ValueListenable<CepaAuthState> get authState => _authState;

  @override
  String? get username => _authState.value == CepaAuthState.authenticated
      ? MockData.username
      : null;

  @override
  Future<void> restoreSession() async {
    _authState.value = CepaAuthState.unauthenticated;
  }

  @override
  Future<void> login(String username, String password) async {
    if (!MockData.accepts(username, password)) {
      throw const CepaApiException(
        'Incorrect username or password. Please try again.',
      );
    }
    _authState.value = CepaAuthState.authenticated;
  }

  @override
  Future<void> register(String username, String password) async {
    if (username == 'existing') {
      throw const CepaApiException('Username already exists');
    }
    _authState.value = CepaAuthState.authenticated;
  }

  @override
  Future<void> logout() async {
    _authState.value = CepaAuthState.unauthenticated;
  }

  @override
  Future<void> deleteBatch(String batchId) async {}

  @override
  Future<SuggestionReport> getBatchSuggestion(String batchId) async =>
      const SuggestionReport(
        batchId: 'ON-TEST-ONE',
        summary: 'No supported visual defect was detected.',
        recommendedAction: 'Continue normal handling.',
        priority: 'normal',
        reason: 'No supported visual defect was detected.',
        handlingAdvice: ['Continue routine visual checks.'],
        limitations: [],
      );

  @override
  Future<Inspection> analyzeImage({
    required String imagePath,
    required bool imageIsAsset,
    required String location,
    required CepaCancellationToken cancellationToken,
    required void Function(int completedSteps) onProgress,
  }) async {
    for (var step = 1; step <= 7; step++) {
      await Future<void>.delayed(const Duration(milliseconds: 520));
      cancellationToken.throwIfCancelled();
      onProgress(step);
    }
    return _singleOnionInspection(
      imagePath: imagePath,
      imageIsAsset: imageIsAsset,
      location: location,
    );
  }
}

Inspection _singleOnionInspection({
  String imagePath = 'assets/samples/onion.png',
  bool imageIsAsset = true,
  String location = MockData.inspectionLocation,
}) => Inspection(
  id: 'ON-TEST-ONE',
  timestamp: DateTime(2026, 9, 12, 12),
  location: location,
  type: InspectionType.image,
  freshness: Freshness.fresh,
  imagePath: imagePath,
  imageIsAsset: imageIsAsset,
  batch: const BatchStats(total: 1, gradeA: 1, urs: 0, reject: 0, defects: {}),
  detectedOnions: const [
    DetectedOnion(
      id: 1,
      onionType: 'Red-Onion',
      boundingBox: [180, 180, 780, 780],
      grade: 'A',
      defects: 'None detected',
      diameterMm: 50,
      sizeStatus: 'marketable',
      rotten: false,
      sprout: false,
      doubleSplit: false,
      reason: 'Meets Grade A criteria',
    ),
  ],
  analysisStatus: 'success',
  analysisMessage: 'Assessment completed.',
);
Future<void> launch(
  WidgetTester tester, {
  double width = 360,
  double scale = 1,
  List<Inspection>? initialInspections,
}) async {
  tester.view.physicalSize = Size(width, 800);
  tester.view.devicePixelRatio = 1;
  tester.platformDispatcher.textScaleFactorTestValue = scale;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
  addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
  await tester.pumpWidget(
    CepaApp(
      locationLookup: () async => MockData.inspectionLocation,
      apiService: _FakeCepaApi(),
      initialInspections: initialInspections ?? MockData.inspections,
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> login(WidgetTester tester) async {
  await tester.enterText(find.byKey(const Key('username')), MockData.username);
  await tester.enterText(find.byKey(const Key('password')), MockData.password);
  await tester.ensureVisible(find.byKey(const Key('login')));
  await tester.tap(find.byKey(const Key('login')));
  await tester.pumpAndSettle();
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    CepaLanguageStore.current.value = CepaLanguage.english;
  });
  testWidgets('Wrong credentials stay on login; valid credentials open Home', (
    tester,
  ) async {
    await launch(tester);
    expect(find.text('PEOPLE  PLANTS  PROGRESS'), findsNothing);
    expect(find.byIcon(Icons.spa_outlined), findsNothing);
    await tester.enterText(find.byKey(const Key('username')), 'wrong');
    await tester.enterText(find.byKey(const Key('password')), 'wrong');
    await tester.ensureVisible(find.byKey(const Key('login')));
    await tester.tap(find.byKey(const Key('login')));
    await tester.pumpAndSettle();
    expect(
      find.text('Incorrect username or password. Please try again.'),
      findsOneWidget,
    );
    expect(find.byType(HomeScreen), findsNothing);
    await login(tester);
    expect(find.text('Recent Inspections'), findsOneWidget);
    expect(find.byKey(const Key('username')), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Password visibility and keyboard submission work', (
    tester,
  ) async {
    await launch(tester);
    await tester.enterText(
      find.byKey(const Key('username')),
      MockData.username,
    );
    await tester.enterText(
      find.byKey(const Key('password')),
      MockData.password,
    );
    await tester.ensureVisible(find.byTooltip('Show password'));
    await tester.tap(find.byTooltip('Show password'));
    await tester.pump();
    expect(
      tester.widget<TextField>(find.byKey(const Key('password'))).obscureText,
      isFalse,
    );
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pumpAndSettle();
    expect(find.byType(HomeScreen), findsOneWidget);
  });

  testWidgets('Hindi and Marathi selections update the app-wide interface', (
    tester,
  ) async {
    await launch(tester);
    await tester.tap(find.byType(DropdownButton<CepaLanguage>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('हिन्दी').last);
    await tester.pumpAndSettle();
    expect(find.text('हिन्दी'), findsOneWidget);
    expect(find.text('उपयोगकर्ता नाम'), findsOneWidget);
    await login(tester);
    expect(find.text('इस सप्ताह'), findsOneWidget);
    await tester.tap(find.byType(DropdownButton<CepaLanguage>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('मराठी').last);
    await tester.pumpAndSettle();
    expect(find.text('या आठवड्यात'), findsOneWidget);
  });

  testWidgets(
    'History search, tabs, freshness filters, empty state and retention work',
    (tester) async {
      await launch(tester);
      await login(tester);
      await tester.tap(find.text('View all →'));
      await tester.pumpAndSettle();
      expect(find.byType(HistoryScreen), findsOneWidget);
      await tester.enterText(find.byKey(const Key('history-search')), '0011');
      await tester.pumpAndSettle();
      expect(find.text('ON-2026-0011'), findsOneWidget);
      expect(find.text('ON-2026-0012'), findsNothing);
      await tester.tap(find.text('Home'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('History'));
      await tester.pumpAndSettle();
      expect(
        tester
            .widget<TextField>(find.byKey(const Key('history-search')))
            .controller!
            .text,
        '0011',
      );
      await tester.tap(find.byTooltip('Clear search'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Gas Detection'));
      await tester.pumpAndSettle();
      expect(find.text('GAS-2026-0007'), findsOneWidget);
      expect(find.text('ON-2026-0012'), findsNothing);
      await tester.tap(find.byTooltip('Filter inspections'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Spoiled'));
      await tester.pumpAndSettle();
      expect(find.text('No inspections found'), findsOneWidget);
      await tester.ensureVisible(find.text('Clear all filters'));
      await tester.tap(find.text('Clear all filters'));
      await tester.pumpAndSettle();
      expect(find.text('ON-2026-0012'), findsOneWidget);
      await tester.enterText(find.byKey(const Key('history-search')), '31 Aug');
      await tester.pumpAndSettle();
      expect(find.text('ON-2026-0010'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('Remaining primary destinations are connected', (tester) async {
    await launch(tester);
    await login(tester);
    await tester.tap(find.text('Gas'));
    await tester.pumpAndSettle();
    expect(find.byType(GasScreen), findsOneWidget);
    expect(find.text('MQ-135 Response Index'), findsOneWidget);
    expect(find.text('Humidity'), findsNothing);
    await tester.tap(find.text('Profile'));
    await tester.pumpAndSettle();
    expect(find.byType(ProfileScreen), findsOneWidget);
    await tester.tap(find.text('Camera'));
    await tester.pumpAndSettle();
    expect(find.byType(CameraScreen), findsOneWidget);
    expect(
      find.byWidgetPredicate(
        (widget) => widget is ColoredBox && widget.color == Colors.black,
      ),
      findsOneWidget,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('Single-onion result opens its report', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) => DetectedScreen(
            inspection: _singleOnionInspection(),
            onResults: () => Navigator.push(
              context,
              MaterialPageRoute<void>(
                builder: (_) => ReportScreen(
                  inspection: _singleOnionInspection(),
                  onGeneratePdf: () {},
                ),
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Individual Onion Assessment'), findsOneWidget);
    expect(find.text('Onion #1'), findsOneWidget);
    expect(find.byKey(const Key('onion-overlay')), findsOneWidget);
    await tester.ensureVisible(find.byKey(const Key('view-batch-results')));
    await tester.tap(find.byKey(const Key('view-batch-results')));
    await tester.pumpAndSettle();
    expect(find.byType(ReportScreen), findsOneWidget);
    expect(find.text('Individual Onion Result'), findsOneWidget);
    expect(find.text('Grade Distribution'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Multiple onions show matching overlays and result cards', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final inspection = Inspection(
      id: 'ON-MULTI',
      timestamp: DateTime(2026, 9, 24),
      location: MockData.inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
      batch: const BatchStats(
        total: 2,
        gradeA: 1,
        urs: 1,
        reject: 0,
        defects: {'Visible rot': 1},
      ),
      detectedOnions: const [
        DetectedOnion(
          id: 4,
          onionType: 'Red-Onion',
          boundingBox: [60, 80, 380, 420],
          grade: 'A',
          defects: 'None detected',
          diameterMm: 50,
          sizeStatus: 'within_range',
          rotten: false,
          sprout: false,
          doubleSplit: false,
          reason: 'Meets Grade A criteria',
        ),
        DetectedOnion(
          id: 7,
          onionType: 'Yellow-Onion',
          boundingBox: [420, 100, 800, 500],
          grade: 'URS',
          defects: 'Visible rot',
          diameterMm: null,
          sizeStatus: 'unavailable_unverified',
          rotten: true,
          sprout: false,
          doubleSplit: false,
          reason: 'Not assessed',
        ),
      ],
      analysisStatus: 'completed_without_size',
    );

    await tester.pumpWidget(
      MaterialApp(
        home: DetectedScreen(inspection: inspection, onResults: () {}),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('onion-overlay')), findsOneWidget);
    expect(find.byKey(const Key('onion-card-1')), findsOneWidget);
    expect(find.byKey(const Key('onion-card-2')), findsOneWidget);
    expect(find.text('Onion #1'), findsOneWidget);
    expect(find.text('Onion #2'), findsOneWidget);
    expect(find.text('Red-Onion'), findsOneWidget);
    expect(find.text('Yellow-Onion'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Zero-onion result is handled without crashing', (tester) async {
    final inspection = Inspection(
      id: 'ON-ZERO',
      timestamp: DateTime(2026, 9, 24),
      location: MockData.inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
      batch: const BatchStats(
        total: 0,
        gradeA: 0,
        urs: 0,
        reject: 0,
        defects: {},
      ),
      detectedOnions: const [],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: DetectedScreen(inspection: inspection, onResults: () {}),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('no-onions-result')), findsOneWidget);
    expect(find.byKey(const Key('onion-card-1')), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Missing geometry shows cards without invented overlays', (
    tester,
  ) async {
    final inspection = Inspection(
      id: 'ON-NO-GEOMETRY',
      timestamp: DateTime(2026, 9, 24),
      location: MockData.inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
      batch: const BatchStats(
        total: 1,
        gradeA: 0,
        urs: 0,
        reject: 0,
        defects: {},
      ),
      detectedOnions: const [
        DetectedOnion(
          id: 1,
          onionType: 'Red-Onion',
          grade: 'Not assessed',
          defects: 'None detected',
          diameterMm: null,
          sizeStatus: 'unavailable_unverified',
          rotten: false,
          sprout: false,
          doubleSplit: false,
          reason: 'Physical size not assessed',
        ),
      ],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: DetectedScreen(inspection: inspection, onResults: () {}),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('geometry-unavailable')), findsOneWidget);
    expect(find.byKey(const Key('onion-overlay')), findsNothing);
    expect(find.byKey(const Key('onion-card-1')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
  testWidgets('Unavailable sensor does not fabricate or save readings', (
    tester,
  ) async {
    await launch(tester);
    await login(tester);
    await tester.tap(find.text('Gas'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byKey(const Key('toggle-monitoring')));
    await tester.tap(find.byKey(const Key('toggle-monitoring')));
    await tester.pump();
    await tester.tap(find.byKey(const Key('toggle-monitoring')));
    await tester.pumpAndSettle();
    expect(find.text('Sensor data is unavailable.'), findsOneWidget);
    final now = DateTime.now();
    final prefix =
        'GAS-${now.year}${now.month.toString().padLeft(2, '0')}${now.day.toString().padLeft(2, '0')}';
    expect(find.textContaining(prefix), findsNothing);
    expect(tester.takeException(), isNull);
  });

  test('Sensor timestamps expire at the centralized freshness timeout', () {
    final now = DateTime(2026, 9, 12, 12);
    expect(
      isFreshSensorTimestamp(
        now.subtract(const Duration(seconds: 29)),
        now: now,
      ),
      isTrue,
    );
    expect(
      isFreshSensorTimestamp(
        now.subtract(const Duration(seconds: 31)),
        now: now,
      ),
      isFalse,
    );
  });

  testWidgets('Weekly type menu updates real totals and Back returns Home', (
    tester,
  ) async {
    final now = DateTime.now();
    await launch(
      tester,
      initialInspections: [
        Inspection(
          id: 'weekly-image',
          timestamp: now,
          location: 'Test',
          type: InspectionType.image,
          freshness: Freshness.fresh,
          imagePath: 'assets/samples/onion.png',
        ),
        Inspection(
          id: 'weekly-gas',
          timestamp: now,
          location: 'Test',
          type: InspectionType.gas,
          freshness: Freshness.fresh,
          imagePath: 'assets/samples/onion.png',
        ),
      ],
    );
    await login(tester);
    await tester.ensureVisible(find.byKey(const Key('weekly-filter')));
    await tester.tap(find.byKey(const Key('weekly-filter')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Image Scan').last);
    await tester.pumpAndSettle();
    expect(
      tester.widget<Text>(find.byKey(const Key('weekly-count-fresh'))).data,
      '1',
    );
    await tester.tap(find.byKey(const Key('weekly-filter')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('All').last);
    await tester.pumpAndSettle();
    expect(
      tester.widget<Text>(find.byKey(const Key('weekly-count-fresh'))).data,
      '2',
    );
    await tester.tap(find.text('History'));
    await tester.pumpAndSettle();
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.byType(HomeScreen), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Login remains usable with the keyboard visible', (tester) async {
    await launch(tester);
    tester.view.viewInsets = const FakeViewPadding(bottom: 300);
    addTearDown(tester.view.resetViewInsets);
    await tester.pumpAndSettle();
    await login(tester);
    expect(find.byType(HomeScreen), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  for (final width in [320.0, 600.0]) {
    testWidgets('Screens support width $width and enlarged text', (
      tester,
    ) async {
      await launch(tester, width: width, scale: 1.6);
      await login(tester);
      expect(tester.takeException(), isNull);
      await tester.tap(find.text('History'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });
  }

  test('ML and Gas reports generate distinct valid PDF documents', () async {
    final ml = await PdfReportService.build(_singleOnionInspection());
    final gasInspection = Inspection(
      id: 'GAS-PDF-TEST',
      timestamp: DateTime(2026, 9, 11, 10, 30),
      location: MockData.inspectionLocation,
      type: InspectionType.gas,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
      gas: GasReading(
        gasResponse: 12,
        vocResponse: 34,
        nh3Response: 8,
        temperature: 24.6,
        humidity: 82,
        timestamp: DateTime(2026, 9, 11, 10, 30),
      ),
    );
    final gas = await PdfReportService.build(gasInspection);
    expect(ascii.decode(ml.take(5).toList()), '%PDF-');
    expect(ascii.decode(gas.take(5).toList()), '%PDF-');
    expect(ml.length, greaterThan(3000));
    expect(gas.length, greaterThan(3000));
    expect(ml, isNot(equals(gas)));
    if (const bool.fromEnvironment('CAPTURE_PDF')) {
      final directory = Directory('build/report_previews')
        ..createSync(recursive: true);
      File('${directory.path}/ml-report.pdf').writeAsBytesSync(ml);
      File('${directory.path}/gas-report.pdf').writeAsBytesSync(gas);
    }
  });

  if (const bool.fromEnvironment('CAPTURE_UI')) {
    testWidgets('Capture review previews', (tester) async {
      for (final entry in {
        'Inter': 'assets/fonts/Inter.ttf',
        'PlayfairDisplay': 'assets/fonts/PlayfairDisplay.ttf',
        'MaterialIcons': 'fonts/MaterialIcons-Regular.otf',
      }.entries) {
        await (FontLoader(
          entry.key,
        )..addFont(rootBundle.load(entry.value))).load();
      }
      await launch(tester);
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/login.png'),
      );
      await login(tester);
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/home.png'),
      );
      await tester.tap(find.text('History'));
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/history.png'),
      );
      await tester.tap(find.text('Gas'));
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/gas.png'),
      );
      await tester.tap(find.text('Profile'));
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/profile.png'),
      );
      await tester.tap(find.text('Camera'));
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/camera.png'),
      );
      await tester.ensureVisible(find.byKey(const Key('scan-image')));
      await tester.tap(find.byKey(const Key('scan-image')));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 800));
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/processing.png'),
      );
      await tester.pump(const Duration(seconds: 5));
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/detected.png'),
      );
      await tester.ensureVisible(find.byKey(const Key('view-batch-results')));
      await tester.tap(find.byKey(const Key('view-batch-results')));
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(CepaApp),
        matchesGoldenFile('../build/previews/report.png'),
      );
    });
  }
}
