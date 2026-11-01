import 'package:flutter/material.dart';

import '../data/inspection_statistics.dart';
import '../data/mock_data.dart';
import '../l10n/cepa_localizations.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({
    super.key,
    required this.onHistory,
    required this.onScan,
    required this.inspections,
    required this.onGeneratePdf,
  });
  final VoidCallback onHistory;
  final VoidCallback onScan;
  final List<Inspection> inspections;
  final ValueChanged<Inspection> onGeneratePdf;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  InspectionType? _weeklyType;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    key: const PageStorageKey('home-scroll'),
    padding: const EdgeInsets.fromLTRB(16, 20, 16, 28),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const CepaHeader(trailing: LanguageSelector()),
        const SizedBox(height: 12),
        Container(
          clipBehavior: Clip.antiAlias,
          decoration: BoxDecoration(
            color: const Color(0xFFEEF1E3),
            borderRadius: BorderRadius.circular(20),
          ),
          child: Stack(
            children: [
              const Positioned(
                right: -28,
                bottom: -8,
                width: 146,
                height: 215,
                child: OnionArt(),
              ),
              const Positioned(right: -6, top: -10, child: LeafAccent()),
              Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      tr('HEALTHY ONIONS\nBRIGHTER FUTURES'),
                      style: const TextStyle(
                        fontSize: 9,
                        letterSpacing: 2.3,
                        height: 1.5,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF507346),
                      ),
                    ),
                    const SizedBox(height: 8),
                    Padding(
                      padding: const EdgeInsets.only(right: 48),
                      child: Text(
                        tr('Check Your\nOnions with AI.'),
                        style: Theme.of(context).textTheme.headlineLarge
                            ?.copyWith(fontSize: 29, height: 1.12),
                      ),
                    ),
                    const SizedBox(height: 8),
                    Padding(
                      padding: const EdgeInsets.only(right: 90),
                      child: Text(
                        tr('Scan and detect freshness\nin seconds.'),
                        style: const TextStyle(
                          fontSize: 13,
                          height: 1.45,
                          color: Color(0xFF53675E),
                        ),
                      ),
                    ),
                    const SizedBox(height: 8),
                    FilledButton(
                      onPressed: widget.onScan,
                      style: FilledButton.styleFrom(
                        backgroundColor: const Color(0xFF476B3A),
                        minimumSize: const Size(170, 48),
                        padding: const EdgeInsets.symmetric(
                          horizontal: 20,
                          vertical: 12,
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Flexible(child: Text(tr('Scan Onion'))),
                          const SizedBox(width: 18),
                          const Icon(Icons.arrow_forward),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),
        CepaSurface(
          padding: const EdgeInsets.all(12),
          child: Column(
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      tr('This Week'),
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                  ),
                  Flexible(
                    child: PopupMenuButton<int>(
                      key: const Key('weekly-filter'),
                      tooltip: tr('Weekly inspection type'),
                      initialValue: _weeklyType == null
                          ? 0
                          : _weeklyType!.index + 1,
                      itemBuilder: (_) => [
                        PopupMenuItem(value: 0, child: Text(tr('All'))),
                        PopupMenuItem(value: 1, child: Text(tr('Image Scan'))),
                        PopupMenuItem(
                          value: 2,
                          child: Text(tr('Gas Detection')),
                        ),
                      ],
                      onSelected: (value) => setState(
                        () => _weeklyType = value == 0
                            ? null
                            : InspectionType.values[value - 1],
                      ),
                      child: Container(
                        constraints: const BoxConstraints(minHeight: 48),
                        padding: const EdgeInsets.symmetric(horizontal: 10),
                        decoration: BoxDecoration(
                          color: const Color(0xFFF0F2E8),
                          borderRadius: BorderRadius.circular(24),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Flexible(
                              child: Text(
                                tr(_weeklyType?.label ?? 'All'),
                                style: const TextStyle(fontSize: 12),
                              ),
                            ),
                            const Icon(Icons.keyboard_arrow_down, size: 20),
                          ],
                        ),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  for (final status in Freshness.values)
                    Expanded(
                      child: Column(
                        children: [
                          Text(
                            '${currentWeekInspectionCount(widget.inspections, freshness: status, type: _weeklyType)}',
                            key: Key('weekly-count-${status.name}'),
                            style: TextStyle(
                              fontSize: 30,
                              fontWeight: FontWeight.w700,
                              color: freshnessColor(status),
                            ),
                          ),
                          Text(
                            tr(status.label),
                            textAlign: TextAlign.center,
                            style: const TextStyle(
                              fontSize: 11,
                              color: CepaColors.mutedText,
                            ),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            Expanded(
              child: Text(
                tr('Recent Inspections'),
                style: Theme.of(context).textTheme.headlineSmall,
              ),
            ),
            TextButton(
              onPressed: widget.onHistory,
              child: Text(
                tr('View all →'),
                style: const TextStyle(fontSize: 12),
              ),
            ),
          ],
        ),
        const SizedBox(height: 2),
        CepaSurface(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 2),
          child: Column(
            children: [
              for (var i = 0; i < widget.inspections.take(3).length; i++) ...[
                InspectionRow(
                  widget.inspections[i],
                  onOpen: () => widget.onGeneratePdf(widget.inspections[i]),
                  onPdf: () => widget.onGeneratePdf(widget.inspections[i]),
                ),
                if (i < widget.inspections.take(3).length - 1)
                  const Padding(
                    padding: EdgeInsets.only(left: 68),
                    child: Divider(height: 1),
                  ),
              ],
            ],
          ),
        ),
      ],
    ),
  );
}
