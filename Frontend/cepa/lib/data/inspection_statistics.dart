import 'mock_data.dart';

int currentWeekInspectionCount(
  Iterable<Inspection> inspections, {
  required Freshness freshness,
  InspectionType? type,
  DateTime? now,
}) {
  final current = now ?? DateTime.now();
  final currentDay = DateTime(current.year, current.month, current.day);
  final weekStart = currentDay.subtract(
    Duration(days: currentDay.weekday - DateTime.monday),
  );
  final nextWeekStart = weekStart.add(const Duration(days: 7));

  return inspections.where((inspection) {
    final timestamp = inspection.timestamp;
    return !timestamp.isBefore(weekStart) &&
        timestamp.isBefore(nextWeekStart) &&
        inspection.freshness == freshness &&
        (type == null || inspection.type == type);
  }).length;
}
