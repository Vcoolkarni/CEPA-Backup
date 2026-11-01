class GasReading {
  const GasReading({
    required this.gasResponse,
    required this.vocResponse,
    required this.nh3Response,
    required this.temperature,
    required this.humidity,
    required this.timestamp,
  });
  final double gasResponse;
  final double vocResponse;
  final double nh3Response;
  final double temperature;
  final double humidity;
  final DateTime timestamp;
  GasReading copyWith({
    double? gasResponse,
    double? vocResponse,
    double? nh3Response,
    double? temperature,
    double? humidity,
    DateTime? timestamp,
  }) => GasReading(
    gasResponse: gasResponse ?? this.gasResponse,
    vocResponse: vocResponse ?? this.vocResponse,
    nh3Response: nh3Response ?? this.nh3Response,
    temperature: temperature ?? this.temperature,
    humidity: humidity ?? this.humidity,
    timestamp: timestamp ?? this.timestamp,
  );
}

enum GasProfileAssessment { notAssessed, normal, potentialAnomaly }

bool isFreshSensorTimestamp(
  DateTime timestamp, {
  required DateTime now,
  Duration timeout = CepaFirebaseContract.freshnessTimeout,
}) => now.difference(timestamp).abs() <= timeout;

/// Frozen contract for the tested hardware feed. Firebase is intentionally not
/// initialized in this frontend phase.
abstract final class CepaFirebaseContract {
  /// Both the device heartbeat and reading timestamp must be this recent.
  static const freshnessTimeout = Duration(seconds: 30);
  static const freshnessCheckInterval = Duration(seconds: 5);
  static const databaseUrl =
      'https://cepa-66061-default-rtdb.asia-southeast1.firebasedatabase.app';
  static const currentPath = '/devices/cepa_01/current';
  static const statusPath = '/devices/cepa_01/status';
  static const gasResponse = 'gas_response';
  static const vocResponse = 'voc_response';
  static const nh3Response = 'nh3_response';
  static const temperature = 'temperature';
  static const humidity = 'humidity';
  static const timestamp = 'timestamp';
  static const online = 'online';
  static const lastSeen = 'last_seen';
}
