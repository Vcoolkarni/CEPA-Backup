import 'package:flutter/material.dart';

import '../data/mock_data.dart';
import '../l10n/cepa_localizations.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class ReportScreen extends StatelessWidget {
  const ReportScreen({
    super.key,
    required this.inspection,
    required this.onGeneratePdf,
    this.onSuggestions,
  });
  final Inspection inspection;
  final VoidCallback onGeneratePdf;
  final VoidCallback? onSuggestions;

  @override
  Widget build(BuildContext context) {
    final onions = inspection.detectedOnions;
    final batch = inspection.batch;
    final total = batch?.total ?? onions.length;
    final gradeAPercentage = total == 0
        ? 0
        : ((batch?.gradeA ?? 0) * 100 / total);
    final ursPercentage = total == 0 ? 0 : ((batch?.urs ?? 0) * 100 / total);
    return Scaffold(
      body: BotanicalBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 600),
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 30),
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
                      tr('Onion Result Report'),
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 16),
                    CepaSurface(
                      child: Row(
                        children: [
                          Container(
                            width: 68,
                            height: 68,
                            decoration: const BoxDecoration(
                              shape: BoxShape.circle,
                              color: Color(0xFF3D8948),
                            ),
                            child: const Icon(
                              Icons.check,
                              color: Colors.white,
                              size: 40,
                            ),
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  tr('Analysis Complete!'),
                                  style: const TextStyle(
                                    fontSize: 18,
                                    fontWeight: FontWeight.w700,
                                    color: CepaColors.primary,
                                  ),
                                ),
                                const SizedBox(height: 5),
                                Text(
                                  '${tr('Batch ID')}: ${inspection.id}\n${tr('Date')}: ${formatInspectionTime(inspection.timestamp)}\n${tr('Location')}: ${inspection.location}',
                                  style: const TextStyle(
                                    color: CepaColors.mutedText,
                                    height: 1.45,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 18),
                    if (inspection.type == InspectionType.image) ...[
                      Text(
                        tr('Individual Onion Result'),
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      CepaSurface(
                        child: Column(
                          children: [
                            _GasResult(
                              label: tr('Scans completed'),
                              value: '${inspection.successfulImageCount}',
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('Total onions'),
                              value: '$total',
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('Grade A'),
                              value:
                                  '${batch?.gradeA ?? 0} (${gradeAPercentage.toStringAsFixed(0)}%)',
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('URS'),
                              value:
                                  '${batch?.urs ?? 0} (${ursPercentage.toStringAsFixed(0)}%)',
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('Rotten'),
                              value: '${batch?.defects['Visible rot'] ?? 0}',
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('Sprout'),
                              value: '${batch?.defects['Sprouting'] ?? 0}',
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('Double split'),
                              value: '${batch?.defects['Damage'] ?? 0}',
                              unit: '',
                            ),
                            for (final entry in onions.asMap().entries) ...[
                              const Divider(),
                              Align(
                                alignment: Alignment.centerLeft,
                                child: Text(
                                  'Onion #${entry.key + 1}',
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w800,
                                  ),
                                ),
                              ),
                              _GasResult(
                                label: tr('Grade'),
                                value: entry.value.grade,
                                unit: '',
                              ),
                              _GasResult(
                                label: tr('Diameter'),
                                value: entry.value.displaySize,
                                unit: '',
                              ),
                              _GasResult(
                                label: tr('Size status'),
                                value: entry.value.sizeStatus ?? '—',
                                unit: '',
                              ),
                              _GasResult(
                                label: tr('Defects'),
                                value: entry.value.defects,
                                unit: '',
                              ),
                            ],
                          ],
                        ),
                      ),
                    ] else ...[
                      Text(
                        tr('Gas Inspection Summary'),
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      CepaSurface(
                        child: Column(
                          children: [
                            _GasResult(
                              label: tr('MQ-135 Response Index'),
                              value:
                                  inspection.gas?.gasResponse.toStringAsFixed(
                                    1,
                                  ) ??
                                  '-',
                              unit: tr('Relative index'),
                            ),
                            _GasResult(
                              label: tr('VOC-labelled Response Index'),
                              value:
                                  inspection.gas?.vocResponse.toStringAsFixed(
                                    1,
                                  ) ??
                                  '-',
                              unit: tr('Relative index'),
                            ),
                            _GasResult(
                              label: tr('NH3-labelled Response Index'),
                              value:
                                  inspection.gas?.nh3Response.toStringAsFixed(
                                    1,
                                  ) ??
                                  '-',
                              unit: tr('Relative index'),
                            ),
                            _GasResult(
                              label: tr('Gas Profile Assessment'),
                              value: tr('Not assessed — baseline unavailable'),
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('Onion Count'),
                              value: '—',
                              unit: '',
                            ),
                            _GasResult(
                              label: tr('Temperature'),
                              value:
                                  '${inspection.gas?.temperature.toStringAsFixed(1) ?? '-'}°C',
                              unit: '',
                            ),
                          ],
                        ),
                      ),
                    ],
                    const SizedBox(height: 16),
                    if (inspection.type == InspectionType.image &&
                        onSuggestions != null) ...[
                      OutlinedButton.icon(
                        key: const Key('view-ai-suggestions'),
                        onPressed: onSuggestions,
                        icon: const Icon(Icons.auto_awesome_outlined),
                        label: const Text('View AI Suggestions'),
                      ),
                      const SizedBox(height: 10),
                    ],
                    FilledButton.icon(
                      key: const Key('generate-report'),
                      onPressed: onGeneratePdf,
                      icon: const Icon(Icons.ios_share),
                      label: Text(tr('Generate Report')),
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

class _GasResult extends StatelessWidget {
  const _GasResult({
    required this.label,
    required this.value,
    required this.unit,
  });
  final String label, value, unit;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 8),
    child: Row(
      children: [
        Expanded(child: Text(label)),
        Expanded(
          child: Text(
            value,
            textAlign: TextAlign.end,
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
        ),
        if (unit.isNotEmpty) ...[
          const SizedBox(width: 6),
          Text(
            unit,
            style: const TextStyle(fontSize: 10, color: CepaColors.mutedText),
          ),
        ],
      ],
    ),
  );
}
