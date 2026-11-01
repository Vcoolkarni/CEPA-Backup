import 'package:cepa/data/inspection_statistics.dart';
import 'package:cepa/data/mock_data.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const imagePath = 'assets/samples/onion.png';
  final now = DateTime(2026, 9, 30, 12);

  Inspection inspection({
    required DateTime timestamp,
    required Freshness freshness,
    InspectionType type = InspectionType.image,
  }) => Inspection(
    id: 'test-${timestamp.microsecondsSinceEpoch}-${freshness.name}-${type.name}',
    timestamp: timestamp,
    location: 'Test',
    type: type,
    freshness: freshness,
    imagePath: imagePath,
  );

  test('new account has zero current-week inspections', () {
    for (final freshness in Freshness.values) {
      expect(
        currentWeekInspectionCount(const [], freshness: freshness, now: now),
        0,
      );
    }
  });

  test('counts only real inspections in the current calendar week', () {
    final inspections = [
      inspection(timestamp: DateTime(2026, 9, 28), freshness: Freshness.fresh),
      inspection(
        timestamp: DateTime(2026, 9, 30),
        freshness: Freshness.borderline,
      ),
      inspection(
        timestamp: DateTime(2026, 10, 4, 23, 59),
        freshness: Freshness.spoiled,
      ),
      inspection(
        timestamp: DateTime(2026, 9, 27, 23, 59),
        freshness: Freshness.fresh,
      ),
      inspection(
        timestamp: DateTime(2026, 10, 5),
        freshness: Freshness.spoiled,
      ),
    ];

    expect(
      currentWeekInspectionCount(
        inspections,
        freshness: Freshness.fresh,
        now: now,
      ),
      1,
    );
    expect(
      currentWeekInspectionCount(
        inspections,
        freshness: Freshness.borderline,
        now: now,
      ),
      1,
    );
    expect(
      currentWeekInspectionCount(
        inspections,
        freshness: Freshness.spoiled,
        now: now,
      ),
      1,
    );
  });

  test('respects the existing image and gas dashboard filter', () {
    final inspections = [
      inspection(timestamp: now, freshness: Freshness.fresh),
      inspection(
        timestamp: now,
        freshness: Freshness.fresh,
        type: InspectionType.gas,
      ),
    ];

    expect(
      currentWeekInspectionCount(
        inspections,
        freshness: Freshness.fresh,
        type: InspectionType.image,
        now: now,
      ),
      1,
    );
    expect(
      currentWeekInspectionCount(
        inspections,
        freshness: Freshness.fresh,
        type: InspectionType.gas,
        now: now,
      ),
      1,
    );
    expect(
      currentWeekInspectionCount(
        inspections,
        freshness: Freshness.fresh,
        now: now,
      ),
      2,
    );
  });
}
