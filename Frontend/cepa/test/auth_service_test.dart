import 'dart:convert';

import 'package:cepa/services/auth_session_store.dart';
import 'package:cepa/services/cepa_api_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class _MemorySessionStore implements AuthSessionStore {
  String? token;
  String? storedUsername;

  @override
  Future<void> clear() async {
    token = null;
    storedUsername = null;
  }

  @override
  Future<String?> readToken() async => token;

  @override
  Future<String?> readUsername() async => storedUsername;

  @override
  Future<void> save({required String token, required String username}) async {
    this.token = token;
    storedUsername = username;
  }
}

void main() {
  test('missing backend configuration fails before an HTTP request', () async {
    final api = CepaApiService(
      baseUri: Uri(),
      sessionStore: _MemorySessionStore(),
      client: MockClient((_) async => throw StateError('HTTP must not run')),
    );
    await expectLater(
      api.login('farmer', 'password'),
      throwsA(isA<CepaApiException>()),
    );
  });

  test('login stores JWT securely and logout clears it', () async {
    final store = _MemorySessionStore();
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: store,
      client: MockClient((request) async {
        expect(request.url.path, '/api/auth/login');
        expect(jsonDecode(request.body), {
          'username': 'farmer',
          'password': 'strong-pass',
        });
        return http.Response(
          jsonEncode({
            'access_token': 'jwt-value',
            'token_type': 'bearer',
            'username': 'farmer',
          }),
          200,
        );
      }),
    );

    await api.login('farmer', 'strong-pass');
    expect(store.token, 'jwt-value');
    expect(store.storedUsername, 'farmer');
    expect(api.authState.value, CepaAuthState.authenticated);

    await api.logout();
    expect(store.token, isNull);
    expect(api.authState.value, CepaAuthState.unauthenticated);
  });

  test('valid stored JWT restores through protected API', () async {
    final store = _MemorySessionStore()
      ..token = 'stored-jwt'
      ..storedUsername = 'farmer';
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: store,
      client: MockClient((request) async {
        expect(request.url.path, '/api/batches');
        expect(request.headers['authorization'], 'Bearer stored-jwt');
        return http.Response('[]', 200);
      }),
    );

    await api.restoreSession();

    expect(api.authState.value, CepaAuthState.authenticated);
    expect(api.username, 'farmer');
  });

  test('rejected stored JWT is removed', () async {
    final store = _MemorySessionStore()
      ..token = 'expired-jwt'
      ..storedUsername = 'farmer';
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: store,
      client: MockClient(
        (_) async => http.Response('{"detail":"Not authenticated"}', 401),
      ),
    );

    await api.restoreSession();

    expect(store.token, isNull);
    expect(api.authState.value, CepaAuthState.unauthenticated);
  });

  test('registration uses backend and then authenticates naturally', () async {
    final store = _MemorySessionStore();
    var calls = 0;
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: store,
      client: MockClient((request) async {
        calls++;
        if (request.url.path == '/api/auth/register') {
          return http.Response('{"id":7,"username":"new-user"}', 200);
        }
        if (request.url.path == '/api/auth/login') {
          return http.Response(
            '{"access_token":"new-jwt","username":"new-user"}',
            200,
          );
        }
        return http.Response('{}', 404);
      }),
    );

    await api.register('new-user', 'strong-pass');

    expect(calls, 2);
    expect(store.token, 'new-jwt');
    expect(api.authState.value, CepaAuthState.authenticated);
  });

  test('duplicate registration error is surfaced', () async {
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: _MemorySessionStore(),
      client: MockClient(
        (_) async => http.Response('{"error":"Username already exists"}', 200),
      ),
    );

    expect(
      () => api.register('existing', 'strong-pass'),
      throwsA(
        isA<CepaApiException>().having(
          (error) => error.message,
          'message',
          'Username already exists',
        ),
      ),
    );
  });
  test('batch deletion uses the current JWT', () async {
    final store = _MemorySessionStore();
    var calls = 0;
    final api = CepaApiService(
      baseUri: Uri.parse('https://api.test'),
      sessionStore: store,
      client: MockClient((request) async {
        calls++;
        if (request.url.path == '/api/auth/login') {
          return http.Response(
            '{"access_token":"delete-jwt","username":"farmer"}',
            200,
          );
        }
        expect(request.method, 'DELETE');
        expect(request.url.path, '/api/batches/BATCH-1');
        expect(request.headers['authorization'], 'Bearer delete-jwt');
        return http.Response('{"batch_id":"BATCH-1","status":"deleted"}', 200);
      }),
    );

    await api.login('farmer', 'strong-pass');
    await api.deleteBatch('BATCH-1');

    expect(calls, 2);
  });
}
