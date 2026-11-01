import 'dart:math' as math;
import 'dart:io';

import 'package:flutter/material.dart';

import '../core/cepa_assets.dart';
import '../data/mock_data.dart';
import '../l10n/cepa_localizations.dart';

void showUpcoming(BuildContext context, String feature) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(
      SnackBar(content: Text('$feature will be available in a later update.')),
    );
}

class LanguageSelector extends StatelessWidget {
  const LanguageSelector({super.key, this.expanded = false});
  final bool expanded;
  @override
  Widget build(BuildContext context) => ValueListenableBuilder<CepaLanguage>(
    valueListenable: CepaLanguageStore.current,
    builder: (context, selectedLanguage, _) => Container(
      decoration: BoxDecoration(
        color: const Color(0xFFEEF1E6),
        borderRadius: BorderRadius.circular(28),
      ),
      padding: const EdgeInsets.symmetric(horizontal: 12),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<CepaLanguage>(
          value: selectedLanguage,
          isExpanded: expanded,
          icon: const Icon(Icons.keyboard_arrow_down, size: 20),
          items: [
            for (final language in CepaLanguage.values)
              DropdownMenuItem(
                value: language,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.language, size: 20),
                    const SizedBox(width: 8),
                    Text(language.label, style: const TextStyle(fontSize: 13)),
                  ],
                ),
              ),
          ],
          onChanged: (value) {
            if (value != null) CepaLanguageStore.current.value = value;
          },
        ),
      ),
    ),
  );
}

class CepaSurface extends StatelessWidget {
  const CepaSurface({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
  });
  final Widget child;
  final EdgeInsetsGeometry padding;
  @override
  Widget build(BuildContext context) => Container(
    padding: padding,
    decoration: BoxDecoration(
      color: const Color(0xFFFEFEFC),
      borderRadius: BorderRadius.circular(20),
      boxShadow: const [
        BoxShadow(
          color: Color(0x080F3022),
          blurRadius: 18,
          offset: Offset(0, 5),
        ),
      ],
    ),
    child: child,
  );
}

Color freshnessColor(Freshness status) => switch (status) {
  Freshness.fresh => const Color(0xFF067132),
  Freshness.borderline => const Color(0xFFAA6800),
  Freshness.spoiled => const Color(0xFFBB2142),
};

class FreshnessBadge extends StatelessWidget {
  const FreshnessBadge(this.status, {super.key});
  final Freshness status;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
    decoration: BoxDecoration(
      color: switch (status) {
        Freshness.fresh => const Color(0xFFEAF3E5),
        Freshness.borderline => const Color(0xFFFFF4DD),
        Freshness.spoiled => const Color(0xFFFDE8EC),
      },
      borderRadius: BorderRadius.circular(24),
    ),
    child: Text(
      tr(status.label),
      style: TextStyle(
        color: freshnessColor(status),
        fontWeight: FontWeight.w500,
        fontSize: 13,
      ),
    ),
  );
}

class OnionArt extends StatelessWidget {
  const OnionArt({super.key});
  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: Image.asset(CepaAssets.logo, fit: BoxFit.contain),
  );
}

class InspectionThumbnail extends StatelessWidget {
  const InspectionThumbnail(this.inspection, {super.key});
  final Inspection inspection;
  @override
  Widget build(BuildContext context) => Container(
    width: 48,
    height: 48,
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(9),
      gradient: const LinearGradient(
        colors: [Color(0xFFB8A28B), Color(0xFF80634E)],
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
      ),
    ),
    clipBehavior: Clip.antiAlias,
    child: inspection.imageIsAsset
        ? Image.asset(
            inspection.imagePath,
            fit: BoxFit.cover,
            excludeFromSemantics: true,
          )
        : Image.file(
            File(inspection.imagePath),
            fit: BoxFit.cover,
            excludeFromSemantics: true,
          ),
  );
}

class BotanicalBackground extends StatelessWidget {
  const BotanicalBackground({super.key, required this.child});
  final Widget child;
  @override
  Widget build(BuildContext context) => Stack(
    children: [
      const Positioned.fill(
        child: IgnorePointer(child: CustomPaint(painter: BotanicalPainter())),
      ),
      child,
    ],
  );
}

/// Decorative vectors only. Screen content remains native Flutter widgets.
class BotanicalPainter extends CustomPainter {
  const BotanicalPainter();
  @override
  void paint(Canvas canvas, Size size) {
    final wave = Path()
      ..moveTo(0, size.height - 70)
      ..cubicTo(
        size.width * .25,
        size.height - 115,
        size.width * .65,
        size.height + 10,
        size.width,
        size.height - 95,
      )
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();
    canvas.drawPath(wave, Paint()..color = const Color(0xFFE8EFDF));
    final second = Path()
      ..moveTo(0, size.height - 30)
      ..cubicTo(
        size.width * .3,
        size.height - 75,
        size.width * .55,
        size.height + 30,
        size.width,
        size.height - 45,
      )
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();
    canvas.drawPath(second, Paint()..color = const Color(0xFFDDE8D0));
    branch(canvas, Offset(0, size.height), -0.3);
    branch(canvas, Offset(size.width, size.height + 8), 0.9);
  }

  static void branch(Canvas canvas, Offset origin, double rotation) {
    canvas.save();
    canvas.translate(origin.dx, origin.dy);
    canvas.rotate(rotation);
    canvas.drawPath(
      Path()
        ..moveTo(0, 0)
        ..quadraticBezierTo(8, -55, 32, -116),
      Paint()
        ..color = const Color(0xFF6D925B)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.8,
    );
    for (var i = 0; i < 4; i++) {
      canvas.save();
      canvas.translate(7 + i * 6, -18.0 - i * 22);
      canvas.rotate(i.isEven ? -.8 : .6);
      final leaf = Path()
        ..moveTo(0, 0)
        ..quadraticBezierTo(-25, -15, 0, -47)
        ..quadraticBezierTo(22, -16, 0, 0);
      canvas.drawPath(
        leaf,
        Paint()
          ..shader = const LinearGradient(
            colors: [Color(0xFFADC895), Color(0xFF5D8E50)],
          ).createShader(const Rect.fromLTWH(-25, -47, 50, 47)),
      );
      canvas.drawLine(
        Offset.zero,
        const Offset(0, -44),
        Paint()
          ..color = const Color(0x88729660)
          ..strokeWidth = .8,
      );
      canvas.restore();
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant BotanicalPainter oldDelegate) => false;
}

class LeafAccent extends StatelessWidget {
  const LeafAccent({super.key});
  @override
  Widget build(BuildContext context) => const ExcludeSemantics(
    child: SizedBox(
      width: 90,
      height: 120,
      child: CustomPaint(painter: _LeafPainter()),
    ),
  );
}

class _LeafPainter extends CustomPainter {
  const _LeafPainter();
  @override
  void paint(Canvas canvas, Size size) => BotanicalPainter.branch(
    canvas,
    Offset(size.width, size.height),
    math.pi / 5,
  );
  @override
  bool shouldRepaint(covariant _LeafPainter oldDelegate) => false;
}

class InspectionRow extends StatelessWidget {
  const InspectionRow(
    this.inspection, {
    super.key,
    this.detailed = false,
    this.onOpen,
    this.onPdf,
    this.onDelete,
    this.deleting = false,
  });
  final Inspection inspection;
  final bool detailed;
  final VoidCallback? onOpen;
  final VoidCallback? onPdf;
  final VoidCallback? onDelete;
  final bool deleting;
  @override
  Widget build(BuildContext context) => InkWell(
    borderRadius: BorderRadius.circular(16),
    onTap: onOpen,
    child: Padding(
      padding: EdgeInsets.symmetric(vertical: detailed ? 4 : 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          InspectionThumbnail(inspection),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (detailed) ...[
                  Text(
                    inspection.id,
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF0C2238),
                    ),
                  ),
                  const SizedBox(height: 3),
                ],
                if (!detailed) FreshnessBadge(inspection.freshness),
                const SizedBox(height: 3),
                Text(
                  formatInspectionTime(inspection.timestamp),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                if (detailed) ...[
                  const SizedBox(height: 4),
                  FreshnessBadge(inspection.freshness),
                ],
              ],
            ),
          ),
          if (detailed && onDelete != null)
            IconButton(
              key: Key('delete-${inspection.id}'),
              tooltip: tr('Delete inspection'),
              onPressed: deleting ? null : onDelete,
              icon: deleting
                  ? const SizedBox.square(
                      dimension: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.delete_outline, size: 21),
            ),
          if (detailed)
            Semantics(
              label: 'PDF report for ${inspection.id}',
              child: IconButton(
                tooltip: tr('Generate Report'),
                onPressed: onPdf,
                icon: const Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.picture_as_pdf_outlined, size: 22),
                    Text('PDF', style: TextStyle(fontSize: 10)),
                  ],
                ),
              ),
            ),
          IconButton(
            tooltip: tr('Generate Report'),
            onPressed: onPdf,
            icon: const Icon(Icons.chevron_right, size: 20),
          ),
        ],
      ),
    ),
  );
}
