import 'package:flutter/material.dart';

import '../config/pricing_config.dart';
import '../models/suggestion_report.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class SuggestionReportScreen extends StatefulWidget {
  const SuggestionReportScreen({super.key, required this.loadSuggestion});

  final Future<SuggestionReport> Function() loadSuggestion;

  @override
  State<SuggestionReportScreen> createState() => _SuggestionReportScreenState();
}

class _SuggestionReportScreenState extends State<SuggestionReportScreen> {
  SuggestionReport? _report;
  Object? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final report = await widget.loadSuggestion();
      if (mounted) setState(() => _report = report);
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: BotanicalBackground(
      child: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 600),
            child: Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                  child: CepaHeader(
                    leading: IconButton.filledTonal(
                      tooltip: 'Back',
                      onPressed: () => Navigator.pop(context),
                      icon: const Icon(Icons.arrow_back_ios_new),
                    ),
                  ),
                ),
                Expanded(child: _body(context)),
              ],
            ),
          ),
        ),
      ),
    ),
  );

  Widget _body(BuildContext context) {
    if (_loading) {
      return const Center(
        child: CircularProgressIndicator(key: Key('suggestion-loading')),
      );
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.error_outline, size: 42),
              const SizedBox(height: 12),
              Text(
                _error.toString(),
                key: const Key('suggestion-error'),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 16),
              FilledButton.icon(
                key: const Key('retry-suggestion'),
                onPressed: _load,
                icon: const Icon(Icons.refresh),
                label: const Text('Retry'),
              ),
            ],
          ),
        ),
      );
    }

    final report = _report!;
    final priorityColor = switch (report.priority) {
      'high' => const Color(0xFFB42332),
      'medium' => const Color(0xFF9A6700),
      _ => CepaColors.primary,
    };
    final priorityBackground = switch (report.priority) {
      'high' => CepaColors.errorBackground,
      'medium' => const Color(0xFFFFF3CD),
      _ => const Color(0xFFE3EDDA),
    };

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(16, 22, 16, 30),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'AI Suggestion Report',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.headlineLarge,
          ),
          const SizedBox(height: 16),
          CepaSurface(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: 10,
                  runSpacing: 8,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      'Priority',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    Container(
                      key: Key('priority-${report.priority}'),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 6,
                      ),
                      decoration: BoxDecoration(
                        color: priorityBackground,
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Text(
                        report.priority.toUpperCase(),
                        style: TextStyle(
                          color: priorityColor,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                _Section(title: 'Summary', body: report.summary),
                _Section(
                  title: 'Recommended Action',
                  body: report.recommendedAction,
                ),
                _Section(title: 'Reason', body: report.reason),
              ],
            ),
          ),
          const SizedBox(height: 14),
          CepaSurface(
            key: const Key('indicative-price-estimate'),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Indicative price estimate',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                Text(
                  'Grade A: ₹${CepaPricingConfig.gradeAPricePerKg.toStringAsFixed(0)}/kg',
                ),
                Text(
                  'URS: ₹${CepaPricingConfig.ursPricePerKg.toStringAsFixed(0)}/kg',
                ),
                const SizedBox(height: 5),
                const Text(
                  'Configured indicative rates; actual market prices may vary.',
                  style: TextStyle(color: CepaColors.mutedText, fontSize: 12),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          _ListSection(title: 'Handling Advice', items: report.handlingAdvice),
          if (report.limitations.isNotEmpty) ...[
            const SizedBox(height: 14),
            _ListSection(
              key: const Key('suggestion-limitations'),
              title: 'Limitations',
              items: report.limitations,
            ),
          ],
        ],
      ),
    );
  }
}

class _Section extends StatelessWidget {
  const _Section({required this.title, required this.body});
  final String title;
  final String body;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 5),
        Text(body),
      ],
    ),
  );
}

class _ListSection extends StatelessWidget {
  const _ListSection({super.key, required this.title, required this.items});
  final String title;
  final List<String> items;

  @override
  Widget build(BuildContext context) => CepaSurface(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        for (final item in items)
          Padding(
            padding: const EdgeInsets.only(bottom: 7),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Padding(
                  padding: EdgeInsets.only(top: 7),
                  child: Icon(Icons.circle, size: 6),
                ),
                const SizedBox(width: 9),
                Expanded(child: Text(item)),
              ],
            ),
          ),
      ],
    ),
  );
}
