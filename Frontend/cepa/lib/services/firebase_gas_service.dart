import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_database/firebase_database.dart';

import '../data/gas_data.dart';

enum GasSensorPhase { loading, live, offline, error }

class GasSensorState {
  const GasSensorState._({
    required this.phase,
    this.reading,
    this.isOnline,
    this.lastSeen,
    this.errorMessage,
  });

  const GasSensorState.loading() : this._(phase: GasSensorPhase.loading);

  const GasSensorState.live({
    required GasReading reading,
    required DateTime lastSeen,
  }) : this._(
         phase: GasSensorPhase.live,
         reading: reading,
         isOnline: true,
         lastSeen: lastSeen,
       );

  const GasSensorState.offline({required DateTime lastSeen})
    : this._(
        phase: GasSensorPhase.offline,
        isOnline: false,
        lastSeen: lastSeen,
      );

  const GasSensorState.error(String message)
    : this._(phase: GasSensorPhase.error, errorMessage: message);

  final GasSensorPhase phase;
  final GasReading? reading;
  final bool? isOnline;
  final DateTime? lastSeen;
  final String? errorMessage;
}

class FirebaseGasService {
  FirebaseGasService({FirebaseDatabase? database, DateTime Function()? now})
    : _database =
          database ??
          FirebaseDatabase.instanceFor(
            app: Firebase.app(),
            databaseURL: CepaFirebaseContract.databaseUrl,
          ),
      _now = now ?? DateTime.now {
    _listen();
    _freshnessTimer = Timer.periodic(
      CepaFirebaseContract.freshnessCheckInterval,
      (_) => _emit(),
    );
  }

  final FirebaseDatabase _database;
  final DateTime Function() _now;
  final Duration _freshnessTimeout = CepaFirebaseContract.freshnessTimeout;
  late final Timer _freshnessTimer;
  final StreamController<GasSensorState> _stateController =
      StreamController<GasSensorState>.broadcast();

  StreamSubscription<DatabaseEvent>? _readingSubscription;
  StreamSubscription<DatabaseEvent>? _statusSubscription;
  GasReading? _reading;
  bool? _isOnline;
  DateTime? _lastSeen;
  Object? _readingError;
  Object? _statusError;
  bool _disposed = false;

  Stream<GasSensorState> get states async* {
    yield _currentState();
    yield* _stateController.stream;
  }

  void _listen() {
    _readingSubscription = _database
        .ref(CepaFirebaseContract.currentPath)
        .onValue
        .listen(_handleReading, onError: _handleReadingError);
    _statusSubscription = _database
        .ref(CepaFirebaseContract.statusPath)
        .onValue
        .listen(_handleStatus, onError: _handleStatusError);
  }

  void _handleReading(DatabaseEvent event) {
    try {
      _reading = _parseReading(event.snapshot.value);
      _readingError = null;
    } catch (error) {
      _reading = null;
      _readingError = error;
    }
    _emit();
  }

  void _handleStatus(DatabaseEvent event) {
    try {
      final status = _parseStatus(event.snapshot.value);
      _isOnline = status.isOnline;
      _lastSeen = status.lastSeen;
      _statusError = null;
    } catch (error) {
      _isOnline = null;
      _lastSeen = null;
      _statusError = error;
    }
    _emit();
  }

  void _handleReadingError(Object error, StackTrace stackTrace) {
    _reading = null;
    _readingError = error;
    _emit();
  }

  void _handleStatusError(Object error, StackTrace stackTrace) {
    _isOnline = null;
    _lastSeen = null;
    _statusError = error;
    _emit();
  }

  void _emit() {
    if (!_disposed) _stateController.add(_currentState());
  }

  GasSensorState _currentState() {
    final error = _statusError ?? _readingError;
    if (error != null) {
      return GasSensorState.error(_describeError(error));
    }
    final online = _isOnline;
    final lastSeen = _lastSeen;
    if (online == null || lastSeen == null) {
      return const GasSensorState.loading();
    }
    final now = _now();
    if (!online || _isStale(lastSeen, now)) {
      return GasSensorState.offline(lastSeen: lastSeen);
    }
    final reading = _reading;
    if (reading == null) return const GasSensorState.loading();
    if (_isStale(reading.timestamp, now)) {
      return GasSensorState.offline(lastSeen: lastSeen);
    }
    return GasSensorState.live(reading: reading, lastSeen: lastSeen);
  }

  bool _isStale(DateTime timestamp, DateTime now) =>
      !isFreshSensorTimestamp(timestamp, now: now, timeout: _freshnessTimeout);

  GasReading _parseReading(Object? value) {
    final data = _map(value, 'current sensor reading');
    return GasReading(
      gasResponse: _number(data, CepaFirebaseContract.gasResponse),
      vocResponse: _number(data, CepaFirebaseContract.vocResponse),
      nh3Response: _number(data, CepaFirebaseContract.nh3Response),
      temperature: _number(data, CepaFirebaseContract.temperature),
      humidity: _number(data, CepaFirebaseContract.humidity),
      timestamp: _timestamp(data, CepaFirebaseContract.timestamp),
    );
  }

  ({bool isOnline, DateTime lastSeen}) _parseStatus(Object? value) {
    final data = _map(value, 'device status');
    final online = data[CepaFirebaseContract.online];
    if (online is! bool) {
      throw const FormatException('Device status has an invalid online field.');
    }
    return (
      isOnline: online,
      lastSeen: _timestamp(data, CepaFirebaseContract.lastSeen),
    );
  }

  Map<Object?, Object?> _map(Object? value, String label) {
    if (value == null) {
      throw FormatException('Firebase $label is missing.');
    }
    if (value is! Map) {
      throw FormatException('Firebase $label has an invalid data type.');
    }
    return value.cast<Object?, Object?>();
  }

  double _number(Map<Object?, Object?> data, String field) {
    final value = data[field];
    if (value is! num || !value.toDouble().isFinite) {
      throw FormatException('Sensor field "$field" is missing or invalid.');
    }
    return value.toDouble();
  }

  DateTime _timestamp(Map<Object?, Object?> data, String field) {
    final value = data[field];
    if (value is num) {
      final raw = value.toInt();
      final milliseconds = raw.abs() < 100000000000 ? raw * 1000 : raw;
      return DateTime.fromMillisecondsSinceEpoch(milliseconds);
    }
    if (value is String) {
      final parsed = DateTime.tryParse(value);
      if (parsed != null) return parsed;
    }
    throw FormatException('Timestamp field "$field" is missing or malformed.');
  }

  String _describeError(Object error) {
    if (error is FirebaseException) {
      return 'Firebase database error (${error.code}): ${error.message ?? 'Unknown error'}';
    }
    return error.toString().replaceFirst('FormatException: ', '');
  }

  Future<void> dispose() async {
    if (_disposed) return;
    _disposed = true;
    _freshnessTimer.cancel();
    await _readingSubscription?.cancel();
    await _statusSubscription?.cancel();
    await _stateController.close();
  }
}
