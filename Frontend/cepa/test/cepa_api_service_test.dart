import 'dart:convert';
import 'dart:io';

import 'package:cepa/data/mock_data.dart';
import 'package:cepa/services/auth_session_store.dart';
import 'package:cepa/services/cepa_api_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class _TestSessionStore implements AuthSessionStore {
  String? token;
  @override
  Future<void> clear() async => token = null;
  @override
  Future<String?> readToken() async => token;
  @override
  Future<String?> readUsername() async => 'test';
  @override
  Future<void> save({required String token, required String username}) async =>
      this.token = token;
}

void main() {
  test('real API flow uses JWT and maps persisted OnionAI result', () async {
    final requests = <http.BaseRequest>[];
    var jobPolls = 0;
    final client = MockClient((request) async {
      requests.add(request);
      switch ('${request.method} ${request.url.path}') {
        case 'POST /api/auth/login':
          return http.Response(jsonEncode({'access_token': 'user-jwt'}), 200);
        case 'POST /api/batches':
          expect(request.headers['authorization'], 'Bearer user-jwt');
          return http.Response(jsonEncode({'batch_id': 'created'}), 200);
        case String path
            when path.startsWith('POST /api/batches/') &&
                path.endsWith('/image'):
          expect(
            request.headers['content-type'],
            startsWith('multipart/form-data;'),
          );
          expect(request.headers['authorization'], 'Bearer user-jwt');
          return http.Response(
            jsonEncode({'image_path': '/storage/images/a.jpg'}),
            200,
          );
        case 'POST /api/ml/jobs':
          expect(request.headers['authorization'], 'Bearer user-jwt');
          return http.Response(
            jsonEncode({'job_id': 'job-1', 'status': 'pending'}),
            200,
          );
        case 'GET /api/ml/jobs/job-1':
          jobPolls++;
          return http.Response(
            jsonEncode({'status': jobPolls == 1 ? 'processing' : 'completed'}),
            200,
          );
        case String path
            when path.startsWith('GET /api/batches/') &&
                path.endsWith('/ml-result'):
          return http.Response(
            jsonEncode({
              'result': {
                'success': true,
                'status': 'success',
                'message': 'Assessment completed.',
                'onions': [
                  {
                    'id': 3,
                    'type': 'Red-Onion',
                    'box': [10, 20, 110, 120],
                    'grade': 'Grade A',
                    'diameter_mm': 50.0,
                    'size_status': 'marketable',
                    'rotten': false,
                    'sprout': true,
                    'double_split': false,
                    'reason': 'Real model reason',
                    'defects': <Object>[],
                  },
                ],
                'summary': {
                  'grade_a_count': 1,
                  'urs_count': 0,
                  'defect_counts': {'rotten': 0},
                },
              },
            }),
            200,
          );
        default:
          return http.Response('not found', 404);
      }
    });
    final service = CepaApiService(
      sessionStore: _TestSessionStore(),
      client: client,
      baseUri: Uri.parse('http://backend.test'),
      pollInterval: Duration.zero,
    );
    await service.login('user', 'password');
    final temporary = File(
      '${Directory.systemTemp.path}/cepa-service-test.jpg',
    );
    await temporary.writeAsBytes([1, 2, 3]);
    addTearDown(() => temporary.deleteSync());
    final progress = <int>[];

    final inspection = await service.analyzeImage(
      imagePath: temporary.path,
      imageIsAsset: false,
      location: 'Nashik',
      cancellationToken: CepaCancellationToken(),
      onProgress: progress.add,
    );

    expect(inspection.batch?.total, 1);
    expect(inspection.batch?.gradeA, 1);
    expect(inspection.detectedOnions.single.id, 3);
    expect(inspection.detectedOnions.single.onionType, 'Red-Onion');
    expect(inspection.detectedOnions.single.boundingBox, [
      10.0,
      20.0,
      110.0,
      120.0,
    ]);
    expect(inspection.detectedOnions.single.grade, 'A');
    expect(inspection.detectedOnions.single.displaySize, '5.0 cm');
    expect(inspection.detectedOnions.single.sizeStatus, 'marketable');
    expect(inspection.detectedOnions.single.sprout, isTrue);
    expect(inspection.detectedOnions.single.reason, 'Real model reason');
    expect(progress.last, 7);
    expect(requests.length, 7);
  });

  for (final scenario in <String, Map<String, dynamic>>{
    'not-assessable results are rejected': {
      'success': false,
      'status': 'not_assessable',
      'message': 'No segmentation masks were found.',
      'onions': <Object>[],
    },
    'zero-onion results are rejected': {
      'success': true,
      'status': 'success',
      'onions': <Object>[],
    },
  }.entries) {
    test(scenario.key, () async {
      await expectLater(
        _analyzeStoredResult(scenario.value),
        throwsA(isA<CepaApiException>()),
      );
    });
  }
  test('multiple onion results are accepted and retain batch totals', () async {
    final inspection = await _analyzeStoredResult({
      'success': true,
      'status': 'success',
      'onion_count': 2,
      'summary': {
        'grade_a_count': 1,
        'urs_count': 1,
        'defect_counts': {'rotten': 1, 'sprout': 1},
      },
      'onions': [
        {
          'grade': 'Grade A',
          'diameter_mm': 50.0,
          'size_status': 'within_range',
          'rotten': false,
          'sprout': false,
          'double_split': false,
          'defects': [],
        },
        {
          'grade': 'URS',
          'diameter_mm': 55.0,
          'size_status': 'within_range',
          'rotten': true,
          'sprout': true,
          'double_split': false,
          'defects': [
            {'class': 'rotten'},
            {'class': 'sprout'},
          ],
        },
      ],
    });

    expect(inspection.detectedOnions, hasLength(2));
    expect(inspection.batch?.total, 2);
    expect(inspection.batch?.gradeA, 1);
    expect(inspection.batch?.urs, 1);
    expect(inspection.detectedOnions[1].rotten, isTrue);
    expect(inspection.detectedOnions[1].sprout, isTrue);
  });
  test('completed without size maps to a visible ungraded onion', () async {
    final inspection = await _analyzeStoredResult({
      'success': true,
      'status': 'completed_without_size',
      'message': 'Inspection completed without physical size.',
      'reference_confirmed': false,
      'onions': [
        {
          'grade': null,
          'diameter_mm': null,
          'size_status': 'unavailable_unverified',
          'rotten': true,
          'sprout': false,
          'double_split': false,
          'reason': 'Physical size and grade not assessed.',
          'defects': [
            {'class': 'rotten'},
          ],
        },
      ],
    });

    final onion = inspection.detectedOnions.single;
    expect(onion.grade, 'Not assessed');
    expect(onion.diameterMm, isNull);
    expect(onion.displaySize, '—');
    expect(onion.sizeStatus, 'unavailable_unverified');
    expect(onion.rotten, isTrue);
    expect(inspection.batch?.gradeA, 0);
    expect(inspection.batch?.urs, 0);
  });
  test('job not_assessable status is surfaced', () async {
    await expectLater(
      _analyzeStoredResult(const {}, jobStatus: 'not_assessable'),
      throwsA(
        isA<CepaApiException>().having(
          (error) => error.message,
          'message',
          contains('could not be assessed'),
        ),
      ),
    );
  });

  test('malformed job status is surfaced', () async {
    await expectLater(
      _analyzeStoredResult(const {}, jobStatus: null),
      throwsA(
        isA<CepaApiException>().having(
          (error) => error.message,
          'message',
          contains('malformed ML job status'),
        ),
      ),
    );
  });

  test('job polling has a hard deadline', () async {
    await expectLater(
      _analyzeStoredResult(
        const {},
        jobStatus: 'pending',
        jobTimeout: Duration.zero,
      ),
      throwsA(
        isA<CepaApiException>().having(
          (error) => error.message,
          'message',
          contains('timed out'),
        ),
      ),
    );
  });
  test('cancellation prevents starting a backend analysis', () async {
    final client = MockClient((request) async => http.Response('{}', 500));
    final service = CepaApiService(
      sessionStore: _TestSessionStore(),
      client: client,
      baseUri: Uri.parse('http://backend.test'),
    );
    await service.login('user', 'password').catchError((_) {});
    final cancellation = CepaCancellationToken()..cancel();

    expect(
      () => service.analyzeImage(
        imagePath: 'unused.jpg',
        imageIsAsset: false,
        location: 'Nashik',
        cancellationToken: cancellation,
        onProgress: (_) {},
      ),
      throwsA(isA<CepaApiException>()),
    );
  });
}

Future<Inspection> _analyzeStoredResult(
  Map<String, dynamic> result, {
  Object? jobStatus = 'completed',
  Duration jobTimeout = const Duration(minutes: 1),
}) async {
  final client = MockClient((request) async {
    final path = request.url.path;
    if (path == '/api/auth/login') {
      return http.Response(jsonEncode({'access_token': 'jwt'}), 200);
    }
    if (path == '/api/batches' || path.contains('/image')) {
      return http.Response('{}', 200);
    }
    if (path == '/api/ml/jobs') {
      return http.Response(jsonEncode({'job_id': 'job-1'}), 200);
    }
    if (path == '/api/ml/jobs/job-1') {
      return http.Response(jsonEncode({'status': jobStatus}), 200);
    }
    if (path.endsWith('/ml-result')) {
      return http.Response(jsonEncode({'result': result}), 200);
    }
    return http.Response('{}', 404);
  });
  final service = CepaApiService(
    sessionStore: _TestSessionStore(),
    client: client,
    baseUri: Uri.parse('http://backend.test'),
    pollInterval: Duration.zero,
    jobTimeout: jobTimeout,
  );
  await service.login('user', 'password');
  final image = File('${Directory.systemTemp.path}/cepa-invalid-result.jpg');
  await image.writeAsBytes([1]);
  try {
    return await service.analyzeImage(
      imagePath: image.path,
      imageIsAsset: false,
      location: 'Nashik',
      cancellationToken: CepaCancellationToken(),
      onProgress: (_) {},
    );
  } finally {
    if (image.existsSync()) image.deleteSync();
  }
}
