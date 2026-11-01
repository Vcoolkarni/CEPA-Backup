import 'dart:io';

import 'package:flutter/material.dart';

import '../data/mock_data.dart';
import '../l10n/cepa_localizations.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class DetectedScreen extends StatelessWidget {
  const DetectedScreen({
    super.key,
    required this.inspection,
    required this.onResults,
  });

  final Inspection inspection;
  final VoidCallback onResults;

  Color _gradeColor(String grade) => grade == 'A'
      ? const Color(0xFF14A15A)
      : grade == 'URS'
      ? const Color(0xFFFFAA17)
      : const Color(0xFFF01E31);

  String _yesNo(bool value) => value ? 'Yes' : 'No';

  @override
  Widget build(BuildContext context) {
    final onions = inspection.detectedOnions;
    final hasGeometry = onions.any((onion) => onion.boundingBox != null);
    final imagePaths = inspection.imagePaths.isEmpty
        ? [inspection.imagePath]
        : inspection.imagePaths;
    final imageAssets = inspection.imageAssets.isEmpty
        ? [inspection.imageIsAsset]
        : inspection.imageAssets;
    return Scaffold(
      body: BotanicalBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 600),
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(14, 12, 14, 30),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    CepaHeader(
                      leading: IconButton.filledTonal(
                        tooltip: tr('Back'),
                        onPressed: () => Navigator.pop(context),
                        icon: const Icon(Icons.arrow_back_ios_new),
                      ),
                    ),
                    const SizedBox(height: 22),
                    Text(
                      tr('Onion Result'),
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 6),
                    Text(
                      inspection.analysisMessage ??
                          tr('OnionAI analysis complete.'),
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: CepaColors.mutedText),
                    ),
                    const SizedBox(height: 18),
                    for (
                      var imageIndex = 0;
                      imageIndex < imagePaths.length;
                      imageIndex++
                    ) ...[
                      if (imagePaths.length > 1)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 6),
                          child: Text(
                            'Image ${imageIndex + 1}',
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                        ),
                      AspectRatio(
                        aspectRatio: 1.05,
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(16),
                          child: _AnnotatedInspectionImage(
                            imagePath: imagePaths[imageIndex],
                            imageIsAsset: imageAssets[imageIndex],
                            onions: onions
                                .where(
                                  (onion) =>
                                      onion.sourceImageIndex == imageIndex,
                                )
                                .toList(growable: false),
                          ),
                        ),
                      ),
                      if (imageIndex != imagePaths.length - 1)
                        const SizedBox(height: 12),
                    ],
                    if (onions.isNotEmpty && !hasGeometry) ...[
                      const SizedBox(height: 8),
                      Text(
                        'Detection overlay unavailable for this result.',
                        key: const Key('geometry-unavailable'),
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          color: CepaColors.mutedText,
                          fontSize: 12,
                        ),
                      ),
                    ],
                    const SizedBox(height: 12),
                    if (onions.isEmpty)
                      const CepaSurface(
                        key: Key('no-onions-result'),
                        child: Text('No onions were detected in this image.'),
                      )
                    else ...[
                      Text(
                        tr('Individual Onion Assessment'),
                        style: Theme.of(context).textTheme.headlineSmall,
                      ),
                      const SizedBox(height: 10),
                      for (final entry in onions.asMap().entries) ...[
                        _OnionResultCard(
                          key: Key('onion-card-${entry.key + 1}'),
                          number: entry.key + 1,
                          item: entry.value,
                          gradeColor: _gradeColor(entry.value.grade),
                          yesNo: _yesNo,
                        ),
                        if (entry.key != onions.length - 1)
                          const SizedBox(height: 10),
                      ],
                    ],
                    const SizedBox(height: 16),
                    FilledButton.icon(
                      key: const Key('view-batch-results'),
                      onPressed: onResults,
                      icon: const Icon(Icons.analytics_outlined),
                      label: Text(tr('View Result Report')),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _OnionResultCard extends StatelessWidget {
  const _OnionResultCard({
    super.key,
    required this.number,
    required this.item,
    required this.gradeColor,
    required this.yesNo,
  });

  final int number;
  final DetectedOnion item;
  final Color gradeColor;
  final String Function(bool value) yesNo;

  @override
  Widget build(BuildContext context) => CepaSurface(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Onion #$number',
          style: Theme.of(context).textTheme.titleMedium
              ?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 8),
        _Detail(label: tr('Type:'), value: item.onionType ?? '—'),
        _Detail(label: tr('Grade:'), value: item.grade, color: gradeColor),
        _Detail(label: tr('Diameter:'), value: item.displaySize),
        _Detail(label: tr('Size status:'), value: item.sizeStatus ?? '—'),
        _Detail(label: tr('Rotten:'), value: yesNo(item.rotten)),
        _Detail(label: tr('Sprout:'), value: yesNo(item.sprout)),
        _Detail(label: tr('Double split:'), value: yesNo(item.doubleSplit)),
        _Detail(label: tr('Defects:'), value: item.defects),
        _Detail(label: tr('Reason:'), value: item.reason ?? '—'),
      ],
    ),
  );
}

class _AnnotatedInspectionImage extends StatefulWidget {
  const _AnnotatedInspectionImage({
    required this.imagePath,
    required this.imageIsAsset,
    required this.onions,
  });

  final String imagePath;
  final bool imageIsAsset;
  final List<DetectedOnion> onions;

  @override
  State<_AnnotatedInspectionImage> createState() =>
      _AnnotatedInspectionImageState();
}

class _AnnotatedInspectionImageState extends State<_AnnotatedInspectionImage> {
  ImageStream? _imageStream;
  ImageStreamListener? _imageListener;
  Size? _sourceSize;

  ImageProvider get _provider => widget.imageIsAsset
      ? AssetImage(widget.imagePath)
      : FileImage(File(widget.imagePath));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _resolveImage();
  }

  @override
  void didUpdateWidget(covariant _AnnotatedInspectionImage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.imagePath != widget.imagePath ||
        oldWidget.imageIsAsset != widget.imageIsAsset) {
      _resolveImage();
    }
  }

  void _resolveImage() {
    if (_imageStream != null && _imageListener != null) {
      _imageStream!.removeListener(_imageListener!);
    }
    final stream = _provider.resolve(createLocalImageConfiguration(context));
    final listener = ImageStreamListener((info, _) {
      final nextSize = Size(
        info.image.width.toDouble(),
        info.image.height.toDouble(),
      );
      if (mounted && nextSize != _sourceSize) {
        setState(() => _sourceSize = nextSize);
      }
    });
    _imageStream = stream;
    _imageListener = listener;
    stream.addListener(listener);
  }

  @override
  void dispose() {
    if (_imageStream != null && _imageListener != null) {
      _imageStream!.removeListener(_imageListener!);
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final onions = widget.onions;
    final drawable = onions.any((onion) => onion.boundingBox != null);
    return Stack(
      fit: StackFit.expand,
      children: [
        Image(image: _provider, fit: BoxFit.cover),
        if (_sourceSize != null && drawable)
          CustomPaint(
            key: const Key('onion-overlay'),
            painter: _OnionOverlayPainter(
              onions: onions,
              sourceSize: _sourceSize!,
            ),
          ),
      ],
    );
  }
}

class _OnionOverlayPainter extends CustomPainter {
  const _OnionOverlayPainter({required this.onions, required this.sourceSize});

  final List<DetectedOnion> onions;
  final Size sourceSize;

  static const _colors = <Color>[
    Color(0xFF00C853),
    Color(0xFFFFAB00),
    Color(0xFF2979FF),
    Color(0xFFD500F9),
    Color(0xFFFF3D00),
    Color(0xFF00B8D4),
  ];

  @override
  void paint(Canvas canvas, Size size) {
    if (sourceSize.isEmpty || size.isEmpty) return;
    final scale = (size.width / sourceSize.width).clamp(
      size.height / sourceSize.height,
      double.infinity,
    );
    final offset = Offset(
      (size.width - sourceSize.width * scale) / 2,
      (size.height - sourceSize.height * scale) / 2,
    );
    canvas.save();
    canvas.clipRect(Offset.zero & size);
    for (final entry in onions.asMap().entries) {
      final box = _validBox(entry.value.boundingBox);
      if (box == null) continue;
      final color = _colors[entry.key % _colors.length];
      final rect = Rect.fromLTRB(
        offset.dx + box[0] * scale,
        offset.dy + box[1] * scale,
        offset.dx + box[2] * scale,
        offset.dy + box[3] * scale,
      );
      canvas.drawRect(
        rect,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 3,
      );
      final textPainter = TextPainter(
        text: TextSpan(
          text: 'Onion #${entry.value.id ?? entry.key + 1}',
          style: const TextStyle(
            color: Colors.white,
            fontSize: 12,
            fontWeight: FontWeight.w800,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      final labelWidth = textPainter.width + 10;
      final labelHeight = textPainter.height + 6;
      final labelLeft = rect.left
          .clamp(0.0, (size.width - labelWidth).clamp(0.0, size.width))
          .toDouble();
      final labelTop = (rect.top - labelHeight)
          .clamp(0.0, (size.height - labelHeight).clamp(0.0, size.height))
          .toDouble();
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          Rect.fromLTWH(labelLeft, labelTop, labelWidth, labelHeight),
          const Radius.circular(4),
        ),
        Paint()..color = color.withValues(alpha: 0.9),
      );
      textPainter.paint(canvas, Offset(labelLeft + 5, labelTop + 3));
    }
    canvas.restore();
  }

  List<double>? _validBox(List<double>? box) {
    if (box == null ||
        box.length != 4 ||
        box.any((value) => !value.isFinite) ||
        box[2] <= box[0] ||
        box[3] <= box[1]) {
      return null;
    }
    return box;
  }

  @override
  bool shouldRepaint(covariant _OnionOverlayPainter oldDelegate) =>
      oldDelegate.onions != onions || oldDelegate.sourceSize != sourceSize;
}

class _Detail extends StatelessWidget {
  const _Detail({required this.label, required this.value, this.color});
  final String label;
  final String value;
  final Color? color;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 5),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 105,
          child: Text(
            label,
            style: const TextStyle(color: CepaColors.mutedText),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: TextStyle(fontWeight: FontWeight.w700, color: color),
          ),
        ),
      ],
    ),
  );
}
