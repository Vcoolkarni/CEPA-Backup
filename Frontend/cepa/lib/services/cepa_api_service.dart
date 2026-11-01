import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

import '../data/mock_data.dart';
import '../models/suggestion_report.dart';
import 'auth_session_store.dart';

class CepaApiException implements Exception {
  const CepaApiException(this.message);
  final String message;
  @override
  String toString() => message;
}

class CepaAuthenticationException extends CepaApiException {
  const CepaAuthenticationException(super.message);
}

class CepaCancellationToken {
  bool _cancelled = false;
  bool get isCancelled => _cancelled;
  void cancel() => _cancelled = true;
  void throwIfCancelled() {
    if (_cancelled) throw const CepaApiException('Analysis cancelled.');
  }
}

enum CepaAuthState { loading, authenticated, unauthenticated }

abstract interface class CepaApi {
  ValueListenable<CepaAuthState> get authState;
  String? get username;
  Future<void> restoreSession();
  Future<void> login(String username, String password);
  Future<void> register(String username, String password);
  Future<void> logout();
  Future<void> deleteBatch(String batchId);
  Future<SuggestionReport> getBatchSuggestion(String batchId);
  Future<Inspection> analyzeImage({
    required String imagePath,
    required bool imageIsAsset,
    required String location,
    required CepaCancellationToken cancellationToken,
    required void Function(int completedSteps) onProgress,
  });
}

class CepaApiService implements CepaApi {
  CepaApiService({
    http.Client? client,
    Uri? baseUri,
    AuthSessionStore? sessionStore,
    this.pollInterval = const Duration(seconds: 2),
    this.jobTimeout = const Duration(minutes: 3),
  }) : _client = client ?? http.Client(),
       _sessionStore = sessionStore ?? const SecureAuthSessionStore(),
       _baseUri = baseUri ?? Uri.tryParse(_configuredBackendUrl.trim());

  static const _configuredBackendUrl = String.fromEnvironment(
    'CEPA_BACKEND_URL',
    defaultValue: '',
  );

  final http.Client _client;
  final AuthSessionStore _sessionStore;
  final Uri? _baseUri;
  final Duration pollInterval;
  final Duration jobTimeout;
  String? _accessToken;
  String? _username;
  final ValueNotifier<CepaAuthState> _authState = ValueNotifier(
    CepaAuthState.loading,
  );

  @override
  ValueListenable<CepaAuthState> get authState => _authState;

  @override
  String? get username => _username;

  Uri _uri(String path) {
    final base = _baseUri;
    if (base == null ||
        !base.hasAuthority ||
        (base.scheme != 'https' && base.scheme != 'http')) {
      throw const CepaApiException(
        'Backend URL is not configured. Rebuild CEPA with CEPA_BACKEND_URL.',
      );
    }
    return base.resolve(path);
  }
  Map<String, String> get _authHeaders {
    final token = _accessToken;
    if (token == null) throw const CepaApiException('Please log in again.');
    return {'Authorization': 'Bearer $token'};
  }

  Map<String, String> get _jsonHeaders => {
    ..._authHeaders,
    'Content-Type': 'application/json',
  };

  @override
  Future<void> login(String username, String password) async {
    final response = await _client
        .post(
          _uri('/api/auth/login'),
          headers: const {'Content-Type': 'application/json'},
          body: jsonEncode({'username': username, 'password': password}),
        )
        .timeout(const Duration(seconds: 20));
    final body = _decodeObject(response);
    final token = body['access_token'];
    if (response.statusCode != 200 || token is! String || token.isEmpty) {
      throw CepaApiException(
        _errorMessage(body, 'Invalid username or password.'),
      );
    }
    _accessToken = token;
    _username = body['username']?.toString() ?? username.trim();
    await _sessionStore.save(token: token, username: _username!);
    _authState.value = CepaAuthState.authenticated;
  }

  @override
  Future<void> register(String username, String password) async {
    final response = await _client
        .post(
          _uri('/api/auth/register'),
          headers: const {'Content-Type': 'application/json'},
          body: jsonEncode({'username': username, 'password': password}),
        )
        .timeout(const Duration(seconds: 20));
    final body = _decodeObject(response);
    if (response.statusCode < 200 ||
        response.statusCode >= 300 ||
        body['error'] != null) {
      throw CepaApiException(_errorMessage(body, 'Could not create account.'));
    }
    await login(username, password);
  }

  @override
  Future<void> restoreSession() async {
    final token = await _sessionStore.readToken();
    if (token == null || token.isEmpty) {
      await _clearSession();
      return;
    }
    _accessToken = token;
    _username = await _sessionStore.readUsername();
    try {
      final response = await _client
          .get(_uri('/api/batches'), headers: _authHeaders)
          .timeout(const Duration(seconds: 20));
      await _requireSuccess(response);
      _authState.value = CepaAuthState.authenticated;
    } on CepaAuthenticationException {
      // _getJson clears rejected credentials.
    } on CepaApiException {
      _authState.value = CepaAuthState.unauthenticated;
    }
  }

  @override
  Future<void> logout() => _clearSession();

  @override
  Future<void> deleteBatch(String batchId) async {
    try {
      final response = await _client
          .delete(
            _uri('/api/batches/${Uri.encodeComponent(batchId)}'),
            headers: _authHeaders,
          )
          .timeout(const Duration(seconds: 30));
      await _requireSuccess(response);
    } on TimeoutException {
      throw const CepaApiException(
        'The server did not respond while deleting the inspection.',
      );
    } on http.ClientException catch (error) {
      throw CepaApiException(
        'Could not delete the inspection: ${error.message}',
      );
    } on SocketException {
      throw const CepaApiException(
        'Could not reach the server. The inspection was not deleted.',
      );
    }
  }

  @override
  Future<SuggestionReport> getBatchSuggestion(String batchId) async {
    try {
      final response = await _client
          .post(
            _uri('/api/batches/${Uri.encodeComponent(batchId)}/suggestion'),
            headers: _jsonHeaders,
          )
          .timeout(const Duration(seconds: 30));
      await _requireSuccess(response);
      try {
        return SuggestionReport.fromJson(_decodeObject(response));
      } on FormatException {
        throw const CepaApiException(
          'The server returned an invalid suggestion report.',
        );
      }
    } on TimeoutException {
      throw const CepaApiException(
        'The server did not respond while generating suggestions.',
      );
    } on http.ClientException catch (error) {
      throw CepaApiException('Could not load suggestions: ${error.message}');
    } on SocketException {
      throw const CepaApiException(
        'Could not reach the server while loading suggestions.',
      );
    }
  }

  Future<void> _clearSession() async {
    _accessToken = null;
    _username = null;
    await _sessionStore.clear();
    _authState.value = CepaAuthState.unauthenticated;
  }

  @override
  Future<Inspection> analyzeImage({
    required String imagePath,
    required bool imageIsAsset,
    required String location,
    required CepaCancellationToken cancellationToken,
    required void Function(int completedSteps) onProgress,
  }) async {
    cancellationToken.throwIfCancelled();
    final batchId = _newBatchId();
    await _postJson('/api/batches', {
      'batch_id': batchId,
      'location': location,
    });
    onProgress(1);

    cancellationToken.throwIfCancelled();
    await _uploadImage(batchId, imagePath, imageIsAsset);
    onProgress(2);

    cancellationToken.throwIfCancelled();
    final job = await _postJson('/api/ml/jobs', {'batch_id': batchId});
    final jobId = job['job_id'];
    if (jobId is! String || jobId.isEmpty) {
      throw const CepaApiException('The server returned an invalid ML job.');
    }
    onProgress(3);

    final deadline = DateTime.now().add(jobTimeout);
    while (true) {
      cancellationToken.throwIfCancelled();
      if (DateTime.now().isAfter(deadline)) {
        throw const CepaApiException('Analysis timed out. Please try again.');
      }
      final status = await _getJson('/api/ml/jobs/$jobId');
      final jobStatus = status['status'];
      if (jobStatus is! String || jobStatus.trim().isEmpty) {
        throw const CepaApiException(
          'The server returned a malformed ML job status.',
        );
      }
      switch (jobStatus.trim().toLowerCase()) {
        case 'completed':
          onProgress(6);
          final stored = await _getJson('/api/batches/$batchId/ml-result');
          final rawResult = stored['result'];
          if (rawResult is! Map) {
            throw const CepaApiException(
              'The server returned an invalid ML result.',
            );
          }
          onProgress(7);
          return _inspectionFromResult(
            batchId: batchId,
            imagePath: imagePath,
            imageIsAsset: imageIsAsset,
            location: location,
            raw: Map<String, dynamic>.from(rawResult),
          );
        case 'failed':
          throw CepaApiException(
            (status['error'] as String?) ?? 'Onion analysis failed.',
          );
        case 'not_assessable':
          throw CepaApiException(
            (status['error'] as String?) ??
                'The onion image could not be assessed.',
          );
        case 'processing':
          onProgress(5);
        case 'pending':
          onProgress(4);
        default:
          throw const CepaApiException(
            'The server returned an unknown job status.',
          );
      }
      await Future<void>.delayed(pollInterval);
    }
  }

  Future<void> _uploadImage(
    String batchId,
    String imagePath,
    bool isAsset,
  ) async {
    final bytes = isAsset
        ? (await rootBundle.load(imagePath)).buffer.asUint8List()
        : await File(imagePath).readAsBytes();
    final extension = imagePath.toLowerCase().split('.').last;
    final type = switch (extension) {
      'png' => MediaType('image', 'png'),
      'webp' => MediaType('image', 'webp'),
      _ => MediaType('image', 'jpeg'),
    };
    final request =
        http.MultipartRequest('POST', _uri('/api/batches/$batchId/image'))
          ..headers.addAll(_authHeaders)
          ..files.add(
            http.MultipartFile.fromBytes(
              'file',
              bytes,
              filename: 'capture.$extension',
              contentType: type,
            ),
          );
    final streamed = await _client
        .send(request)
        .timeout(const Duration(seconds: 60));
    await _requireSuccess(await http.Response.fromStream(streamed));
  }

  Future<Map<String, dynamic>> _postJson(
    String path,
    Map<String, dynamic> payload,
  ) async {
    final response = await _client
        .post(_uri(path), headers: _jsonHeaders, body: jsonEncode(payload))
        .timeout(const Duration(seconds: 30));
    await _requireSuccess(response);
    return _decodeObject(response);
  }

  Future<Map<String, dynamic>> _getJson(String path) async {
    try {
      final response = await _client
          .get(_uri(path), headers: _authHeaders)
          .timeout(const Duration(seconds: 30));
      await _requireSuccess(response);
      return _decodeObject(response);
    } on TimeoutException {
      throw const CepaApiException(
        'The server did not respond while checking the ML job.',
      );
    } on http.ClientException catch (error) {
      throw CepaApiException('Could not check the ML job: ${error.message}');
    } on SocketException {
      throw const CepaApiException(
        'Could not reach the server while checking the ML job.',
      );
    }
  }

  Map<String, dynamic> _decodeObject(http.Response response) {
    try {
      final value = jsonDecode(response.body);
      if (value is Map) return Map<String, dynamic>.from(value);
    } on FormatException {
      // Report a stable client-facing error below.
    }
    throw const CepaApiException('The server returned an invalid response.');
  }

  Future<void> _requireSuccess(http.Response response) async {
    if (response.statusCode >= 200 && response.statusCode < 300) return;
    if (response.statusCode == 401 || response.statusCode == 403) {
      await _clearSession();
      throw const CepaAuthenticationException(
        'Your session has expired. Please log in again.',
      );
    }
    Map<String, dynamic> body = const {};
    try {
      body = _decodeObject(response);
    } on CepaApiException {
      // Use the generic HTTP error below.
    }
    throw CepaApiException(
      _errorMessage(body, 'Server request failed (${response.statusCode}).'),
    );
  }

  String _errorMessage(Map<String, dynamic> body, String fallback) {
    final detail = body['detail'] ?? body['error'];
    return detail is String && detail.isNotEmpty ? detail : fallback;
  }

  String _newBatchId() {
    final random = Random.secure()
        .nextInt(0xFFFFFF)
        .toRadixString(16)
        .padLeft(6, '0');
    return 'ON-${DateTime.now().toUtc().microsecondsSinceEpoch}-$random';
  }

  Inspection _inspectionFromResult({
    required String batchId,
    required String imagePath,
    required bool imageIsAsset,
    required String location,
    required Map<String, dynamic> raw,
  }) {
    final status = raw['status']?.toString();
    final isCompletedInspection =
        status == 'success' || status == 'completed_without_size';
    if (raw['success'] != true || !isCompletedInspection) {
      final failure = raw['failure'] is Map
          ? Map<String, dynamic>.from(raw['failure'] as Map)
          : const <String, dynamic>{};
      throw CepaApiException(
        raw['message']?.toString() ??
            failure['message']?.toString() ??
            'The onion image could not be assessed.',
      );
    }

    final rawOnions = raw['onions'] is List ? raw['onions'] as List : const [];
    if (rawOnions.isEmpty) {
      throw const CepaApiException('No onions were detected in this image.');
    }
    if (rawOnions.any((item) => item is! Map)) {
      throw const CepaApiException(
        'The server returned an invalid onion result.',
      );
    }

    final onions = rawOnions
        .map((item) {
          final onionData = Map<String, dynamic>.from(item as Map);
          final rawDefects = onionData['defects'] is List
              ? onionData['defects'] as List
              : const [];
          final defects = rawDefects
              .whereType<Map>()
              .map((defect) => _defectLabel(defect['class']?.toString()))
              .where((name) => name.isNotEmpty)
              .toList(growable: false);
          final rawBox = onionData['box'];
          final boundingBox =
              rawBox is List &&
                  rawBox.length == 4 &&
                  rawBox.every((value) => value is num)
              ? rawBox
                    .map((value) => (value as num).toDouble())
                    .toList(growable: false)
              : null;
          return DetectedOnion(
            id: (onionData['id'] as num?)?.toInt(),
            onionType: onionData['type']?.toString(),
            boundingBox: boundingBox,
            grade: onionData['grade'] == 'Grade A'
                ? 'A'
                : onionData['grade']?.toString() ?? 'Not assessed',
            defects: defects.isEmpty ? 'None detected' : defects.join(', '),
            diameterMm: (onionData['diameter_mm'] as num?)?.toDouble(),
            sizeStatus: onionData['size_status']?.toString(),
            rotten: onionData['rotten'] == true,
            sprout: onionData['sprout'] == true,
            doubleSplit: onionData['double_split'] == true,
            reason: onionData['reason']?.toString(),
          );
        })
        .toList(growable: false);

    final rawSummary = raw['summary'] is Map
        ? Map<String, dynamic>.from(raw['summary'] as Map)
        : const <String, dynamic>{};
    final rawDefectCounts = rawSummary['defect_counts'] is Map
        ? Map<String, dynamic>.from(rawSummary['defect_counts'] as Map)
        : const <String, dynamic>{};
    final defectCounts = <String, int>{
      for (final entry in rawDefectCounts.entries)
        _defectLabel(entry.key): (entry.value as num?)?.toInt() ?? 0,
    }..removeWhere((key, value) => key.isEmpty || value == 0);
    if (defectCounts.isEmpty) {
      for (final onion in onions) {
        for (final defect in onion.defects.split(', ')) {
          if (defect != 'None detected') {
            defectCounts.update(
              defect,
              (count) => count + 1,
              ifAbsent: () => 1,
            );
          }
        }
      }
    }
    final total = (raw['onion_count'] as num?)?.toInt() ?? onions.length;
    final gradeA =
        (rawSummary['grade_a_count'] as num?)?.toInt() ??
        onions.where((onion) => onion.grade == 'A').length;
    final urs =
        (rawSummary['urs_count'] as num?)?.toInt() ??
        onions.where((onion) => onion.grade == 'URS').length;
    return Inspection(
      id: batchId,
      timestamp: DateTime.now(),
      location: location,
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: imagePath,
      imageIsAsset: imageIsAsset,
      batch: BatchStats(
        total: total,
        gradeA: gradeA,
        urs: urs,
        reject: 0,
        defects: defectCounts,
      ),
      detectedOnions: onions,
      analysisStatus: status,
      analysisMessage: raw['message']?.toString(),
    );
  }

  String _defectLabel(String? value) => switch (value) {
    'rotten' => 'Visible rot',
    'sprout' => 'Sprouting',
    'double_split' => 'Damage',
    null => '',
    _ => value.replaceAll('_', ' '),
  };
}
