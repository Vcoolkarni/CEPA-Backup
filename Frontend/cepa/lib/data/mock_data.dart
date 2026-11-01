import 'gas_data.dart';

enum InspectionType {
  image('Image Scan'),
  gas('Gas Detection');

  const InspectionType(this.label);
  final String label;
}

enum Freshness {
  fresh('Fresh'),
  borderline('Borderline'),
  spoiled('Spoiled');

  const Freshness(this.label);
  final String label;
}

class BatchStats {
  const BatchStats({
    required this.total,
    required this.gradeA,
    required this.urs,
    required this.reject,
    required this.defects,
    this.freshness = Freshness.fresh,
    this.confidence = 92,
  });
  final int total, gradeA, urs, reject, confidence;
  final Freshness freshness;
  final Map<String, int> defects;
}

class DetectedOnion {
  const DetectedOnion({
    this.id,
    this.onionType,
    this.boundingBox,
    required this.grade,
    required this.defects,
    required this.diameterMm,
    required this.sizeStatus,
    required this.rotten,
    required this.sprout,
    required this.doubleSplit,
    required this.reason,
    this.sourceImageIndex = 0,
  });
  final int? id;
  final String? onionType;
  final List<double>? boundingBox;
  final String grade;
  final String defects;
  final double? diameterMm;
  final String? sizeStatus;
  final bool rotten, sprout, doubleSplit;
  final String? reason;
  final int sourceImageIndex;
  String get displaySize =>
      diameterMm == null ? '—' : '${(diameterMm! / 10).toStringAsFixed(1)} cm';
}

class Inspection {
  const Inspection({
    required this.id,
    required this.timestamp,
    required this.location,
    required this.type,
    required this.freshness,
    required this.imagePath,
    this.imageIsAsset = true,
    this.batch,
    this.gas,
    this.gasAssessment = GasProfileAssessment.notAssessed,
    this.detectedOnions = const [],
    this.analysisStatus,
    this.analysisMessage,
    this.imagePaths = const [],
    this.imageAssets = const [],
    this.failedImageCount = 0,
    this.batchIds = const [],
  });
  final String id;
  final DateTime timestamp;
  final String location;
  final InspectionType type;
  final Freshness freshness;
  final String imagePath;
  final bool imageIsAsset;
  final BatchStats? batch;
  final GasReading? gas;
  final GasProfileAssessment gasAssessment;
  final List<DetectedOnion> detectedOnions;
  final String? analysisStatus;
  final String? analysisMessage;
  final List<String> imagePaths;
  final List<bool> imageAssets;
  final int failedImageCount;
  final List<String> batchIds;

  int get successfulImageCount => imagePaths.isEmpty ? 1 : imagePaths.length;

  bool matches(String query) =>
      '$id ${type.label} ${freshness.label} ${timestamp.day} ${timestamp.month} ${timestamp.year}'
          .toLowerCase()
          .contains(query.trim().toLowerCase());
}

abstract final class MockData {
  static const username = 'demo';
  static const password = 'cepa123';
  static const inspectionLocation = 'Nashik, Maharashtra';
  static bool accepts(String name, String secret) =>
      name.trim() == username && secret == password;

  static const batch = BatchStats(
    total: 120,
    gradeA: 62,
    urs: 38,
    reject: 20,
    defects: {
      'Discoloration': 28,
      'Skin loss': 18,
      'Sprouting': 12,
      'Damage': 10,
      'Visible rot': 8,
      'Sunburn': 5,
      'Misshapen': 4,
    },
  );

  static final inspections = <Inspection>[
    Inspection(
      id: 'ON-2026-0012',
      timestamp: DateTime(2026, 9, 2, 10, 24),
      location: inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
      batch: batch,
    ),
    Inspection(
      id: 'ON-2026-0011',
      timestamp: DateTime(2026, 9, 1, 16, 18),
      location: inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.borderline,
      imagePath: 'assets/samples/onion.png',
      batch: batch,
    ),
    Inspection(
      id: 'ON-2026-0010',
      timestamp: DateTime(2026, 8, 31, 9, 3),
      location: inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.spoiled,
      imagePath: 'assets/samples/onion.png',
      batch: batch,
    ),
    Inspection(
      id: 'ON-2026-0009',
      timestamp: DateTime(2026, 8, 28, 11, 21),
      location: inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
      batch: batch,
    ),
    Inspection(
      id: 'ON-2026-0008',
      timestamp: DateTime(2026, 8, 26, 15, 47),
      location: inspectionLocation,
      type: InspectionType.image,
      freshness: Freshness.borderline,
      imagePath: 'assets/samples/onion.png',
      batch: batch,
    ),
    Inspection(
      id: 'GAS-2026-0007',
      timestamp: DateTime(2026, 8, 25, 8, 30),
      location: inspectionLocation,
      type: InspectionType.gas,
      freshness: Freshness.fresh,
      imagePath: 'assets/samples/onion.png',
      gas: GasReading(
        gasResponse: 12,
        vocResponse: 34,
        nh3Response: 8,
        temperature: 24.6,
        humidity: 82,
        timestamp: DateTime(2026, 8, 25, 8, 30),
      ),
    ),
    Inspection(
      id: 'GAS-2026-0006',
      timestamp: DateTime(2026, 8, 24, 14, 15),
      location: inspectionLocation,
      type: InspectionType.gas,
      freshness: Freshness.borderline,
      imagePath: 'assets/samples/onion.png',
      gas: GasReading(
        gasResponse: 18,
        vocResponse: 61,
        nh3Response: 14,
        temperature: 28.2,
        humidity: 86,
        timestamp: DateTime(2026, 8, 24, 14, 15),
      ),
    ),
  ];
}

abstract final class InspectionFactory {
  static int _sequence = 0;

  static Inspection image({
    required String imagePath,
    required bool imageIsAsset,
    required String location,
  }) {
    final completedAt = DateTime.now();
    _sequence++;
    final stamp =
        '${completedAt.year}${completedAt.month.toString().padLeft(2, '0')}'
        '${completedAt.day.toString().padLeft(2, '0')}-'
        '${completedAt.hour.toString().padLeft(2, '0')}'
        '${completedAt.minute.toString().padLeft(2, '0')}'
        '${completedAt.second.toString().padLeft(2, '0')}-'
        '${_sequence.toString().padLeft(2, '0')}';
    return Inspection(
      id: 'ON-$stamp',
      timestamp: completedAt,
      location: location,
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: imagePath,
      imageIsAsset: imageIsAsset,
      batch: MockData.batch,
    );
  }

  static Inspection gas({
    required GasReading reading,
    required String location,
    GasProfileAssessment assessment = GasProfileAssessment.notAssessed,
  }) {
    final completedAt = DateTime.now();
    _sequence++;
    final stamp =
        '${completedAt.year}${completedAt.month.toString().padLeft(2, '0')}'
        '${completedAt.day.toString().padLeft(2, '0')}-'
        '${completedAt.hour.toString().padLeft(2, '0')}'
        '${completedAt.minute.toString().padLeft(2, '0')}'
        '${completedAt.second.toString().padLeft(2, '0')}-'
        '${_sequence.toString().padLeft(2, '0')}';
    return Inspection(
      id: 'GAS-$stamp',
      timestamp: completedAt,
      location: location,
      type: InspectionType.gas,
      freshness: Freshness.borderline,
      imagePath: 'assets/samples/onion.png',
      gas: reading.copyWith(timestamp: completedAt),
      gasAssessment: assessment,
    );
  }
}
