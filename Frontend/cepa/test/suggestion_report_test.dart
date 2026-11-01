import 'dart:async';
import 'dart:convert';

import 'package:cepa/data/mock_data.dart';
import 'package:cepa/models/suggestion_report.dart';
import 'package:cepa/screens/report_screen.dart';
import 'package:cepa/screens/suggestion_report_screen.dart';
import 'package:cepa/services/auth_session_store.dart';
import 'package:cepa/services/cepa_api_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

const _response = {
  'batch_id': 'BATCH-1',
  'summary': 'The model detected visible rot.',
  'recommended_action': 'Separate affected onions.',
  'priority': 'high',
  'reason': 'Rotten was present in the model detections.',
  'handling_advice': ['Separate affected onions.', 'Inspect nearby onions.'],
  'limitations': ['Physical size grading was not confirmed.'],
};

class _MemoryStore implements AuthSessionStore {
  String? token;

  @override
  Future<void> clear() async => token = null;

  @override
  Future<String?> readToken() async => token;

  @override
  Future<String?> readUsername() async => 'tester';

  @override
  Future<void> save({required String token, required String username}) async {
    this.token = token;
  }
}

void main() {
  test('SuggestionReport parses the stable JSON contract', () {
    final report = SuggestionReport.fromJson(_response);

    expect(report.batchId, 'BATCH-1');
    expect(report.priority, 'high');
    expect(report.handlingAdvice, hasLength(2));
    expect(report.limitations, hasLength(1));
  });

  test('successful suggestion request is authenticated and parsed', () async {
    final store = _MemoryStore();
    var calls = 0;
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: store,
      client: MockClient((request) async {
        calls++;
        if (request.url.path == '/api/auth/login') {
          return http.Response(
            '{"access_token":"jwt-value","username":"tester"}',
            200,
          );
        }
        expect(request.method, 'POST');
        expect(request.url.path, '/api/batches/BATCH-1/suggestion');
        expect(request.headers['authorization'], 'Bearer jwt-value');
        return http.Response(jsonEncode(_response), 200);
      }),
    );

    await api.login('tester', 'password');
    final report = await api.getBatchSuggestion('BATCH-1');

    expect(calls, 2);
    expect(report.recommendedAction, 'Separate affected onions.');
  });

  test('backend suggestion error is surfaced', () async {
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: _MemoryStore(),
      client: MockClient((request) async {
        if (request.url.path == '/api/auth/login') {
          return http.Response('{"access_token":"jwt-value"}', 200);
        }
        return http.Response('{"detail":"ML result not available"}', 404);
      }),
    );
    await api.login('tester', 'password');

    expect(
      () => api.getBatchSuggestion('BATCH-1'),
      throwsA(
        isA<CepaApiException>().having(
          (error) => error.message,
          'message',
          'ML result not available',
        ),
      ),
    );
  });

  test(
    '401 clears the stored session and emits unauthenticated state',
    () async {
      final store = _MemoryStore();
      final api = CepaApiService(
        baseUri: Uri.parse('https://api.test'),
        sessionStore: store,
        client: MockClient((request) async {
          if (request.url.path == '/api/auth/login') {
            return http.Response('{"access_token":"jwt-value"}', 200);
          }
          return http.Response('{"detail":"Not authenticated"}', 401);
        }),
      );
      await api.login('tester', 'password');

      await expectLater(
        api.getBatchSuggestion('BATCH-1'),
        throwsA(isA<CepaAuthenticationException>()),
      );
      expect(store.token, isNull);
      expect(api.authState.value, CepaAuthState.unauthenticated);
    },
  );

  testWidgets('Suggestion Report renders priority, limitations and advice', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: SuggestionReportScreen(
          loadSuggestion: () async => SuggestionReport.fromJson(_response),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('AI Suggestion Report'), findsOneWidget);
    expect(find.byKey(const Key('priority-high')), findsOneWidget);
    expect(find.text('Separate affected onions.'), findsNWidgets(2));
    expect(find.text('Inspect nearby onions.'), findsOneWidget);
    expect(find.byKey(const Key('suggestion-limitations')), findsOneWidget);
    expect(find.byKey(const Key('indicative-price-estimate')), findsOneWidget);
    expect(find.text('Grade A: ₹35/kg'), findsOneWidget);
    expect(find.text('URS: ₹24/kg'), findsOneWidget);
  });

  testWidgets('empty limitations hides the limitations section', (
    tester,
  ) async {
    final response = Map<String, dynamic>.from(_response)
      ..['limitations'] = <String>[];
    await tester.pumpWidget(
      MaterialApp(
        home: SuggestionReportScreen(
          loadSuggestion: () async => SuggestionReport.fromJson(response),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('suggestion-limitations')), findsNothing);
  });

  testWidgets('failed suggestion shows a retry action', (tester) async {
    var attempts = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: SuggestionReportScreen(
          loadSuggestion: () async {
            attempts++;
            throw const CepaApiException('Suggestion unavailable.');
          },
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Suggestion unavailable.'), findsOneWidget);
    expect(find.byKey(const Key('retry-suggestion')), findsOneWidget);
    await tester.tap(find.byKey(const Key('retry-suggestion')));
    await tester.pumpAndSettle();
    expect(attempts, 2);
  });
  testWidgets('Suggestion Report shows loading while request is pending', (
    tester,
  ) async {
    final completer = Completer<SuggestionReport>();
    await tester.pumpWidget(
      MaterialApp(
        home: SuggestionReportScreen(loadSuggestion: () => completer.future),
      ),
    );
    await tester.pump();

    expect(find.byKey(const Key('suggestion-loading')), findsOneWidget);
    completer.complete(SuggestionReport.fromJson(_response));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('suggestion-loading')), findsNothing);
  });

  testWidgets('Batch Results exposes the AI suggestions entry point', (
    tester,
  ) async {
    var opened = false;
    final inspection = Inspection(
      id: 'BATCH-1',
      timestamp: DateTime(2026, 9, 24),
      location: 'Test',
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
    );
    await tester.pumpWidget(
      MaterialApp(
        home: ReportScreen(
          inspection: inspection,
          onGeneratePdf: () {},
          onSuggestions: () => opened = true,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.byKey(const Key('view-ai-suggestions')));
    await tester.tap(find.byKey(const Key('view-ai-suggestions')));
    expect(opened, isTrue);
  });
}
