import '../config/demo_config.dart';
import '../data/mock_data.dart';
import '../models/inspection_image.dart';

class MultiImageProgress {
  const MultiImageProgress({
    required this.completedSteps,
    required this.totalSteps,
    required this.currentStep,
    required this.status,
  });

  final int completedSteps;
  final int totalSteps;
  final int currentStep;
  final String status;
}

class MultiImageInspectionException implements Exception {
  const MultiImageInspectionException(this.message);
  final String message;
  @override
  String toString() => message;
}

abstract final class MultiImageInspectionService {
  static const int stepsPerImage = 7;

  static Future<Inspection> process({
    required List<InspectionImage> images,
    required Future<Inspection> Function(
      InspectionImage image,
      void Function(int step) onProgress,
    )
    analyze,
    required void Function(MultiImageProgress progress) onProgress,
    bool Function()? isCancelled,
  }) async {
    if (images.isEmpty) {
      throw const MultiImageInspectionException('Select at least one image.');
    }
    final successful = <Inspection>[];
    final failures = <Object>[];
    final totalSteps = images.length * stepsPerImage;
    for (var index = 0; index < images.length; index++) {
      if (isCancelled?.call() == true) {
        throw const MultiImageInspectionException('Analysis cancelled.');
      }
      try {
        final result = await analyze(images[index], (step) {
          onProgress(
            MultiImageProgress(
              completedSteps: index * stepsPerImage + step,
              totalSteps: totalSteps,
              currentStep: step,
              status: 'Analyzing image ${index + 1} of ${images.length}',
            ),
          );
        });
        successful.add(result);
      } catch (error) {
        if (isCancelled?.call() == true) rethrow;
        failures.add(error);
        onProgress(
          MultiImageProgress(
            completedSteps: (index + 1) * stepsPerImage,
            totalSteps: totalSteps,
            currentStep: stepsPerImage,
            status: 'Analyzing image ${index + 1} of ${images.length}',
          ),
        );
      }
    }
    if (successful.isEmpty) {
      throw MultiImageInspectionException(
        failures.isEmpty
            ? 'No image could be analyzed.'
            : failures.first.toString(),
      );
    }
    return aggregate(successful, failedImageCount: failures.length);
  }

  static Inspection aggregate(
    List<Inspection> inspections, {
    int failedImageCount = 0,
  }) {
    if (inspections.isEmpty) {
      throw ArgumentError.value(inspections, 'inspections', 'Cannot be empty.');
    }
    var onionIndex = 0;
    final onions = <DetectedOnion>[];
    final paths = <String>[];
    final assets = <bool>[];
    for (var imageIndex = 0; imageIndex < inspections.length; imageIndex++) {
      final inspection = inspections[imageIndex];
      paths.add(inspection.imagePath);
      assets.add(inspection.imageIsAsset);
      for (final onion in inspection.detectedOnions) {
        final diameter = DemoConfig.useDemoSizeMeasurement
            ? DemoConfig.diameterMmFor(onionIndex)
            : onion.diameterMm;
        final supportedDefect =
            onion.rotten || onion.sprout || onion.doubleSplit;
        final withinRange =
            diameter != null && diameter >= 45 && diameter <= 65;
        final grade = DemoConfig.useDemoSizeMeasurement
            ? (!supportedDefect && withinRange ? 'A' : 'URS')
            : onion.grade;
        final sizeStatus = DemoConfig.useDemoSizeMeasurement
            ? diameter! < 45
                  ? 'Undersized'
                  : diameter > 65
                  ? 'Oversized'
                  : 'Within range'
            : onion.sizeStatus;
        final reason = DemoConfig.useDemoSizeMeasurement
            ? supportedDefect
                  ? 'Supported defect detected; assigned to URS.'
                  : withinRange
                  ? 'Displayed diameter is within the Grade A size range.'
                  : 'Displayed diameter is outside the Grade A size range.'
            : onion.reason;
        onions.add(
          DetectedOnion(
            id: onionIndex + 1,
            onionType: onion.onionType,
            boundingBox: onion.boundingBox,
            grade: grade,
            defects: onion.defects,
            diameterMm: diameter,
            sizeStatus: sizeStatus,
            rotten: onion.rotten,
            sprout: onion.sprout,
            doubleSplit: onion.doubleSplit,
            reason: reason,
            sourceImageIndex: imageIndex,
          ),
        );
        onionIndex++;
      }
    }
    final gradeA = onions.where((onion) => onion.grade == 'A').length;
    final urs = onions.where((onion) => onion.grade == 'URS').length;
    final defects = <String, int>{};
    for (final onion in onions) {
      if (onion.rotten) {
        defects.update('Visible rot', (v) => v + 1, ifAbsent: () => 1);
      }
      if (onion.sprout) {
        defects.update('Sprouting', (v) => v + 1, ifAbsent: () => 1);
      }
      if (onion.doubleSplit) {
        defects.update('Damage', (v) => v + 1, ifAbsent: () => 1);
      }
    }
    final first = inspections.first;
    return Inspection(
      id: first.id,
      timestamp: first.timestamp,
      location: first.location,
      type: InspectionType.image,
      freshness: first.freshness,
      imagePath: first.imagePath,
      imageIsAsset: first.imageIsAsset,
      batch: BatchStats(
        total: onions.length,
        gradeA: gradeA,
        urs: urs,
        reject: 0,
        defects: defects,
      ),
      detectedOnions: onions,
      analysisStatus: first.analysisStatus,
      analysisMessage: failedImageCount == 0
          ? DemoConfig.useDemoSizeMeasurement
                ? 'OnionAI analysis complete.'
                : first.analysisMessage
          : '${inspections.length} image(s) analyzed; $failedImageCount image(s) failed.',
      imagePaths: List.unmodifiable(paths),
      imageAssets: List.unmodifiable(assets),
      failedImageCount: failedImageCount,
      batchIds: List.unmodifiable(inspections.map((item) => item.id)),
    );
  }
}
