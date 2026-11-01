import 'package:cepa/data/mock_data.dart';
import 'package:cepa/screens/history_screen.dart';
import 'package:cepa/services/cepa_api_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Inspection _imageInspection(String id) => Inspection(
  id: id,
  timestamp: DateTime(2026, 9, 24),
  location: 'Test',
  type: InspectionType.image,
  freshness: Freshness.fresh,
  imagePath: 'assets/samples/onion.png',
);

Future<void> _pumpHistory(
  WidgetTester tester, {
  required List<Inspection> inspections,
  required Future<void> Function(Inspection) onDelete,
}) async {
  await tester.pumpWidget(
    MaterialApp(
      home: Scaffold(
        body: HistoryScreen(
          inspections: inspections,
          onOpen: (_) {},
          onGeneratePdf: (_) {},
          onDelete: onDelete,
        ),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('delete dialog cancel leaves inspection unchanged', (
    tester,
  ) async {
    final inspection = _imageInspection('BATCH-CANCEL');
    final inspections = [inspection];
    var requests = 0;
    await _pumpHistory(
      tester,
      inspections: inspections,
      onDelete: (_) async => requests++,
    );

    await tester.tap(find.byKey(const Key('delete-BATCH-CANCEL')));
    await tester.pumpAndSettle();
    expect(find.text('Delete inspection?'), findsOneWidget);
    await tester.tap(find.byKey(const Key('cancel-delete')));
    await tester.pumpAndSettle();

    expect(requests, 0);
    expect(find.text('BATCH-CANCEL'), findsOneWidget);
  });

  testWidgets(
    'confirmed delete removes inspection and stays removed on refresh',
    (tester) async {
      final inspection = _imageInspection('BATCH-DELETE');
      final inspections = [inspection];
      await _pumpHistory(
        tester,
        inspections: inspections,
        onDelete: (item) async => inspections.remove(item),
      );

      await tester.tap(find.byKey(const Key('delete-BATCH-DELETE')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('confirm-delete')));
      await tester.pumpAndSettle();

      expect(find.text('BATCH-DELETE'), findsNothing);
      await _pumpHistory(
        tester,
        inspections: inspections,
        onDelete: (item) async => inspections.remove(item),
      );
      expect(find.text('BATCH-DELETE'), findsNothing);
    },
  );

  testWidgets('failed delete keeps inspection visible', (tester) async {
    final inspection = _imageInspection('BATCH-FAIL');
    await _pumpHistory(
      tester,
      inspections: [inspection],
      onDelete: (_) async {
        throw const CepaApiException('Could not delete the inspection.');
      },
    );

    await tester.tap(find.byKey(const Key('delete-BATCH-FAIL')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('confirm-delete')));
    await tester.pumpAndSettle();

    expect(find.text('BATCH-FAIL'), findsOneWidget);
    expect(find.text('Could not delete the inspection.'), findsOneWidget);
  });

  testWidgets('gas history does not expose batch deletion', (tester) async {
    final gas = MockData.inspections.firstWhere(
      (inspection) => inspection.type == InspectionType.gas,
    );
    await _pumpHistory(tester, inspections: [gas], onDelete: (_) async {});

    expect(find.byTooltip('Delete inspection'), findsNothing);
  });
}
