import 'dart:async';

import 'package:cepa/data/mock_data.dart';
import 'package:cepa/main.dart';
import 'package:cepa/models/suggestion_report.dart';
import 'package:cepa/services/cepa_api_service.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';

class _AuthFake implements CepaApi {
  final ValueNotifier<CepaAuthState> state = ValueNotifier(
    CepaAuthState.loading,
  );
  final Completer<void>? restoreGate;
  String? registeredUsername;
  bool loggedOut = false;

  _AuthFake({this.restoreGate});

  @override
  ValueListenable<CepaAuthState> get authState => state;

  @override
  String? get username => registeredUsername;

  @override
  Future<void> restoreSession() async {
    await restoreGate?.future;
    state.value = CepaAuthState.unauthenticated;
  }

  @override
  Future<void> login(String username, String password) async {
    state.value = CepaAuthState.authenticated;
  }

  @override
  Future<void> register(String username, String password) async {
    if (username == 'existing') {
      throw const CepaApiException('Username already exists');
    }
    registeredUsername = username;
    state.value = CepaAuthState.authenticated;
  }

  @override
  Future<void> logout() async {
    loggedOut = true;
    state.value = CepaAuthState.unauthenticated;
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
  }) => throw UnimplementedError();
}

void main() {
  testWidgets('startup shows loading state before session check completes', (
    tester,
  ) async {
    final gate = Completer<void>();
    final api = _AuthFake(restoreGate: gate);
    await tester.pumpWidget(
      CepaApp(apiService: api, locationLookup: () async => 'Test'),
    );

    expect(find.byKey(const Key('session-loading')), findsOneWidget);
    gate.complete();
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('login')), findsOneWidget);
  });

  testWidgets('new user can register and logout', (tester) async {
    final api = _AuthFake();
    await tester.pumpWidget(
      CepaApp(apiService: api, locationLookup: () async => 'Test'),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.byKey(const Key('open-signup')));
    await tester.tap(find.byKey(const Key('open-signup')));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const Key('signup-username')),
      'new-user',
    );
    await tester.enterText(
      find.byKey(const Key('signup-password')),
      'strong-pass',
    );
    await tester.enterText(
      find.byKey(const Key('signup-confirm-password')),
      'strong-pass',
    );
    await tester.tap(find.byKey(const Key('signup-submit')));
    await tester.pumpAndSettle();

    expect(api.registeredUsername, 'new-user');
    expect(find.text('Recent Inspections'), findsOneWidget);
    expect(find.text('ON-2026-0012'), findsNothing);

    await tester.tap(find.text('Profile'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Log Out'));
    await tester.tap(find.text('Log Out'));
    await tester.pumpAndSettle();

    expect(api.loggedOut, isTrue);
    expect(find.byKey(const Key('login')), findsOneWidget);
  });

  testWidgets('sign-up validates password confirmation', (tester) async {
    final api = _AuthFake();
    await tester.pumpWidget(
      CepaApp(apiService: api, locationLookup: () async => 'Test'),
    );
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byKey(const Key('open-signup')));
    await tester.tap(find.byKey(const Key('open-signup')));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const Key('signup-username')),
      'new-user',
    );
    await tester.enterText(
      find.byKey(const Key('signup-password')),
      'strong-pass',
    );
    await tester.enterText(
      find.byKey(const Key('signup-confirm-password')),
      'different',
    );
    await tester.tap(find.byKey(const Key('signup-submit')));
    await tester.pump();

    expect(find.text('Passwords do not match.'), findsOneWidget);
    expect(api.registeredUsername, isNull);
  });
}
