import 'package:cepa/config/demo_config.dart';
import 'package:cepa/data/mock_data.dart';
import 'package:cepa/models/inspection_image.dart';
import 'package:cepa/services/multi_image_inspection_service.dart';
import 'package:flutter_test/flutter_test.dart';

DetectedOnion onion({
  bool rotten = false,
  bool sprout = false,
  bool doubleSplit = false,
  double? diameterMm,
  String grade = 'Not assessed',
}) => DetectedOnion(
  grade: grade,
  defects: rotten
      ? 'Visible rot'
      : sprout
      ? 'Sprouting'
      : doubleSplit
      ? 'Damage'
      : 'None detected',
  diameterMm: diameterMm,
  sizeStatus: diameterMm == null ? 'unavailable_unverified' : 'Within range',
  rotten: rotten,
  sprout: sprout,
  doubleSplit: doubleSplit,
  reason: 'Real API result',
);

Inspection inspection(String id, String path, List<DetectedOnion> onions) =>
    Inspection(
      id: id,
      timestamp: DateTime(2026, 9, 29),
      location: 'Nashik',
      type: InspectionType.image,
      freshness: Freshness.fresh,
      imagePath: path,
      imageIsAsset: false,
      detectedOnions: onions,
      analysisStatus: 'completed_without_size',
    );

void main() {
  test('demo diameters stay between 4.0 and 7.0 cm', () {
    expect(DemoConfig.demoDiametersCm, everyElement(inInclusiveRange(4, 7)));
  });

  test('demo grading applies 45-65 mm rule and preserves defects', () {
    final result = MultiImageInspectionService.aggregate([
      inspection('A', 'one.jpg', [
        onion(),
        onion(),
        onion(),
        onion(rotten: true),
        onion(),
        onion(),
        onion(),
      ]),
    ]);

    expect(result.detectedOnions[0].diameterMm, 52);
    expect(result.detectedOnions[0].grade, 'A');
    expect(result.detectedOnions[2].diameterMm, 44);
    expect(result.detectedOnions[2].grade, 'URS');
    expect(result.detectedOnions[3].grade, 'URS');
    expect(result.detectedOnions[3].rotten, isTrue);
    expect(result.detectedOnions[6].diameterMm, 68);
    expect(result.detectedOnions[6].grade, 'URS');
    expect(result.batch?.gradeA, 4);
    expect(result.batch?.urs, 3);
    expect(
      result.batch!.gradeA * 100 / result.batch!.total,
      closeTo(57.14, .01),
    );
    expect(result.analysisMessage, 'OnionAI analysis complete.');
  });

  test(
    'multiple images process sequentially and aggregate all onions',
    () async {
      final order = <String>[];
      final images = [
        const InspectionImage(path: '1.jpg', isAsset: false),
        const InspectionImage(path: '2.jpg', isAsset: false),
      ];
      final result = await MultiImageInspectionService.process(
        images: images,
        analyze: (image, progress) async {
          order.add(image.path);
          progress(7);
          return inspection(image.path, image.path, [onion(), onion()]);
        },
        onProgress: (_) {},
      );

      expect(order, ['1.jpg', '2.jpg']);
      expect(result.successfulImageCount, 2);
      expect(result.detectedOnions, hasLength(4));
      expect(result.detectedOnions.map((item) => item.id), [1, 2, 3, 4]);
      expect(result.detectedOnions.map((item) => item.sourceImageIndex), [
        0,
        0,
        1,
        1,
      ]);
    },
  );

  test('one failed image does not abort successful image results', () async {
    final result = await MultiImageInspectionService.process(
      images: const [
        InspectionImage(path: 'bad.jpg', isAsset: false),
        InspectionImage(path: 'good.jpg', isAsset: false),
      ],
      analyze: (image, progress) async {
        if (image.path == 'bad.jpg') throw StateError('upload failed');
        progress(7);
        return inspection('GOOD', image.path, [onion(sprout: true)]);
      },
      onProgress: (_) {},
    );

    expect(result.failedImageCount, 1);
    expect(result.successfulImageCount, 1);
    expect(result.detectedOnions.single.sprout, isTrue);
    expect(result.detectedOnions.single.grade, 'URS');
  });
}
