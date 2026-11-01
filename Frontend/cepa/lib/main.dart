import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'data/gas_data.dart';
import 'data/mock_data.dart';
import 'firebase_options.dart';
import 'l10n/cepa_localizations.dart';
import 'screens/camera_screen.dart';
import 'screens/detected_screen.dart';
import 'screens/gas_screen.dart';
import 'screens/history_screen.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';
import 'screens/processing_screen.dart';
import 'screens/profile_screen.dart';
import 'screens/report_screen.dart';
import 'screens/signup_screen.dart';
import 'screens/suggestion_report_screen.dart';
import 'services/cepa_api_service.dart';
import 'services/pdf_report_service.dart';
import 'services/location_service.dart';
import 'services/multi_image_inspection_service.dart';
import 'theme/cepa_theme.dart';
import 'widgets/cepa_bottom_navigation.dart';
import 'widgets/cepa_ui.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform);
  runApp(const CepaApp());
}

class CepaApp extends StatelessWidget {
  const CepaApp({
    super.key,
    this.locationLookup = LocationService.currentLocation,
    this.apiService,
    this.initialInspections = const [],
  });

  final Future<String> Function() locationLookup;
  final CepaApi? apiService;
  final List<Inspection> initialInspections;
  @override
  Widget build(BuildContext context) => ValueListenableBuilder<CepaLanguage>(
    valueListenable: CepaLanguageStore.current,
    builder: (context, language, _) => MaterialApp(
      title: 'Cepa',
      debugShowCheckedModeBanner: false,
      theme: CepaTheme.light,
      locale: Locale(language.code),
      supportedLocales: CepaLanguage.values.map((item) => Locale(item.code)),
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: _AppSession(
        locationLookup: locationLookup,
        apiService: apiService,
        initialInspections: initialInspections,
      ),
    ),
  );
}

class _AppSession extends StatefulWidget {
  const _AppSession({
    required this.locationLookup,
    required this.initialInspections,
    this.apiService,
  });

  final Future<String> Function() locationLookup;
  final CepaApi? apiService;
  final List<Inspection> initialInspections;
  @override
  State<_AppSession> createState() => _AppSessionState();
}

class _AppSessionState extends State<_AppSession> {
  late final CepaApi _apiService;
  CepaAuthState _authState = CepaAuthState.loading;
  CepaDestination _destination = CepaDestination.home;
  late final List<Inspection> _inspections;

  @override
  void initState() {
    super.initState();
    _inspections = [...widget.initialInspections];
    _apiService = widget.apiService ?? CepaApiService();
    _authState = _apiService.authState.value;
    _apiService.authState.addListener(_onAuthChanged);
    _apiService.restoreSession();
  }

  void _onAuthChanged() {
    if (mounted) setState(() => _authState = _apiService.authState.value);
  }

  @override
  void dispose() {
    _apiService.authState.removeListener(_onAuthChanged);
    super.dispose();
  }

  void _openSignUp() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => SignUpScreen(
          onSignUp: (username, password) async {
            try {
              await _apiService.register(username, password);
              return null;
            } on CepaApiException catch (error) {
              return error.message;
            }
          },
        ),
      ),
    );
  }

  Future<void> _generatePdf(Inspection inspection) async {
    try {
      await PdfReportService.generateAndShare(
        inspection,
        inspector: _apiService.username,
      );
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('Could not generate the report.'))),
      );
    }
  }

  void _openReport(Inspection inspection) {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => ReportScreen(
          inspection: inspection,
          onGeneratePdf: () => _generatePdf(inspection),
          onSuggestions: inspection.type == InspectionType.image
              ? () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => SuggestionReportScreen(
                      loadSuggestion: () =>
                          _apiService.getBatchSuggestion(inspection.id),
                    ),
                  ),
                )
              : null,
        ),
      ),
    );
  }

  void _openCamera() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => CameraScreen(
          onAnalyze: (selectedImages) {
            Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) => ProcessingScreen(
                  process: (cancellationToken, onProgress) async {
                    final location = await widget.locationLookup();
                    return MultiImageInspectionService.process(
                      images: selectedImages,
                      isCancelled: () => cancellationToken.isCancelled,
                      onProgress: onProgress,
                      analyze: (selected, imageProgress) =>
                          _apiService.analyzeImage(
                            imagePath: selected.path,
                            imageIsAsset: selected.isAsset,
                            location: location,
                            cancellationToken: cancellationToken,
                            onProgress: imageProgress,
                          ),
                    );
                  },
                  onComplete: (inspection) {
                    if (!mounted) return;
                    setState(() => _inspections.insert(0, inspection));
                    Navigator.of(context).pushReplacement(
                      MaterialPageRoute<void>(
                        builder: (_) => DetectedScreen(
                          inspection: inspection,
                          onResults: () => _openReport(inspection),
                        ),
                      ),
                    );
                  },
                  onError: (error) {
                    if (!mounted) return;
                    Navigator.of(context).pop();
                    ScaffoldMessenger.of(
                      context,
                    ).showSnackBar(SnackBar(content: Text(error.toString())));
                  },
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  void _select(CepaDestination next) {
    if (next == CepaDestination.camera) {
      _openCamera();
      return;
    }
    setState(() => _destination = next);
  }

  Future<void> _deleteInspection(Inspection inspection) async {
    final batchIds = inspection.batchIds.isEmpty
        ? [inspection.id]
        : inspection.batchIds;
    for (final batchId in batchIds) {
      await _apiService.deleteBatch(batchId);
    }
    if (!mounted) return;
    setState(
      () => _inspections.removeWhere((item) => item.id == inspection.id),
    );
  }

  Future<void> _addGasHistory(GasReading reading) async {
    final location = await widget.locationLookup();
    if (!mounted) return;
    final inspection = InspectionFactory.gas(
      reading: reading,
      location: location,
    );
    setState(() => _inspections.insert(0, inspection));
  }

  @override
  Widget build(BuildContext context) {
    if (_authState == CepaAuthState.loading) {
      return const Scaffold(
        body: BotanicalBackground(
          child: Center(
            child: CircularProgressIndicator(key: Key('session-loading')),
          ),
        ),
      );
    }
    if (_authState == CepaAuthState.unauthenticated) {
      return LoginScreen(
        onSignUp: _openSignUp,
        onLogin: (username, password) async {
          try {
            await _apiService.login(username, password);
            return null;
          } on CepaApiException catch (error) {
            return error.message;
          }
        },
      );
    }
    return PopScope(
      canPop: _destination == CepaDestination.home,
      onPopInvokedWithResult: (didPop, result) {
        if (!didPop) _select(CepaDestination.home);
      },
      child: Scaffold(
        body: BotanicalBackground(
          child: SafeArea(
            bottom: false,
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 600),
                child: IndexedStack(
                  index: _destination.index,
                  children: [
                    HomeScreen(
                      inspections: _inspections,
                      onHistory: () => _select(CepaDestination.history),
                      onScan: _openCamera,
                      onGeneratePdf: _generatePdf,
                    ),
                    HistoryScreen(
                      inspections: _inspections,
                      onOpen: _openReport,
                      onGeneratePdf: _generatePdf,
                      onDelete: _deleteInspection,
                    ),
                    const SizedBox.shrink(),
                    GasScreen(onStopped: _addGasHistory),
                    ProfileScreen(
                      username: _apiService.username ?? '',
                      onLogout: () async {
                        await _apiService.logout();
                        if (mounted) {
                          setState(() => _destination = CepaDestination.home);
                        }
                      },
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
        bottomNavigationBar: CepaBottomNavigation(
          selectedDestination: _destination,
          onSelected: _select,
        ),
      ),
    );
  }
}
