import 'package:flutter/material.dart';

import '../data/mock_data.dart';
import '../l10n/cepa_localizations.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({
    super.key,
    required this.inspections,
    required this.onOpen,
    required this.onGeneratePdf,
    required this.onDelete,
  });
  final List<Inspection> inspections;
  final ValueChanged<Inspection> onOpen;
  final ValueChanged<Inspection> onGeneratePdf;
  final Future<void> Function(Inspection inspection) onDelete;
  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  InspectionType? _type;
  Freshness? _freshness;
  final _search = TextEditingController();
  final Set<String> _deleting = {};
  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _filter() async {
    final result = await showModalBottomSheet<Freshness?>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                tr('Filter by freshness'),
                style: Theme.of(context).textTheme.headlineSmall,
              ),
              ListTile(
                title: Text(tr('All conditions')),
                trailing: _freshness == null ? const Icon(Icons.check) : null,
                onTap: () => Navigator.pop(context),
              ),
              for (final status in Freshness.values)
                ListTile(
                  title: Text(tr(status.label)),
                  trailing: _freshness == status
                      ? const Icon(Icons.check)
                      : null,
                  onTap: () => Navigator.pop(context, status),
                ),
            ],
          ),
        ),
      ),
    );
    if (mounted) setState(() => _freshness = result);
  }

  Future<void> _delete(Inspection inspection) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(tr('Delete inspection?')),
        content: Text(
          tr(
            'This inspection will be permanently deleted. This action cannot be undone.',
          ),
        ),
        actions: [
          TextButton(
            key: const Key('cancel-delete'),
            onPressed: () => Navigator.pop(context, false),
            child: Text(tr('Cancel')),
          ),
          FilledButton(
            key: const Key('confirm-delete'),
            onPressed: () => Navigator.pop(context, true),
            child: Text(tr('Delete')),
          ),
        ],
      ),
    );
    if (confirmed != true || _deleting.contains(inspection.id)) return;

    setState(() => _deleting.add(inspection.id));
    try {
      await widget.onDelete(inspection);
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(tr('Inspection deleted.'))));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.toString())));
    } finally {
      if (mounted) setState(() => _deleting.remove(inspection.id));
    }
  }

  @override
  Widget build(BuildContext context) {
    final query = _search.text.toLowerCase();
    final results = widget.inspections.where((item) {
      final date = formatInspectionTime(item.timestamp).toLowerCase();
      return (_type == null || item.type == _type) &&
          (_freshness == null || item.freshness == _freshness) &&
          (item.matches(query) || date.contains(query));
    }).toList();
    return CustomScrollView(
      key: const PageStorageKey('history-scroll'),
      slivers: [
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(16, 20, 16, 0),
          sliver: SliverToBoxAdapter(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const CepaHeader(trailing: LanguageSelector()),
                const SizedBox(height: 26),
                Text(
                  tr('Inspection History'),
                  style: Theme.of(context).textTheme.headlineLarge
                      ?.copyWith(fontSize: 28),
                ),
                const SizedBox(height: 6),
                Text(
                  tr('Your past scans and gas analysis reports.'),
                  style: const TextStyle(
                    fontSize: 13,
                    color: CepaColors.mutedText,
                  ),
                ),
                const SizedBox(height: 12),
                Align(
                  alignment: Alignment.centerRight,
                  child: Text(
                    tr('Better insights for a healthier tomorrow.'),
                    style: const TextStyle(
                      fontStyle: FontStyle.italic,
                      color: Color(0xFF557A47),
                      fontSize: 11,
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                SegmentedButton<InspectionType?>(
                  showSelectedIcon: false,
                  style: ButtonStyle(
                    backgroundColor: WidgetStateProperty.resolveWith(
                      (states) => states.contains(WidgetState.selected)
                          ? CepaColors.primary
                          : const Color(0xFFF0F1ED),
                    ),
                    foregroundColor: WidgetStateProperty.resolveWith(
                      (states) => states.contains(WidgetState.selected)
                          ? Colors.white
                          : CepaColors.mutedText,
                    ),
                    side: const WidgetStatePropertyAll(BorderSide.none),
                    visualDensity: VisualDensity.compact,
                    padding: const WidgetStatePropertyAll(
                      EdgeInsets.symmetric(horizontal: 6, vertical: 14),
                    ),
                    textStyle: const WidgetStatePropertyAll(
                      TextStyle(fontFamily: 'Inter', fontSize: 11),
                    ),
                  ),
                  segments: [
                    ButtonSegment<InspectionType?>(
                      value: null,
                      label: Text(tr('All')),
                    ),
                    ButtonSegment(
                      value: InspectionType.image,
                      label: Text(tr('Image Scan')),
                    ),
                    ButtonSegment(
                      value: InspectionType.gas,
                      label: Text(tr('Gas Detection')),
                    ),
                  ],
                  selected: {_type},
                  onSelectionChanged: (value) =>
                      setState(() => _type = value.first),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        key: const Key('history-search'),
                        controller: _search,
                        onChanged: (_) => setState(() {}),
                        style: const TextStyle(fontSize: 13),
                        decoration: InputDecoration(
                          hintText: tr('Search by date or batch ID…'),
                          prefixIcon: const Icon(Icons.search),
                          suffixIcon: _search.text.isEmpty
                              ? null
                              : IconButton(
                                  tooltip: tr('Clear search'),
                                  onPressed: () =>
                                      setState(() => _search.clear()),
                                  icon: const Icon(Icons.close),
                                ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    IconButton.filledTonal(
                      tooltip: tr('Filter inspections'),
                      onPressed: _filter,
                      icon: Icon(
                        _freshness == null
                            ? Icons.filter_alt_outlined
                            : Icons.filter_alt,
                      ),
                    ),
                  ],
                ),
                if (_freshness != null)
                  Align(
                    alignment: Alignment.centerLeft,
                    child: InputChip(
                      label: Text(tr(_freshness!.label)),
                      onDeleted: () => setState(() => _freshness = null),
                    ),
                  ),
                const SizedBox(height: 12),
              ],
            ),
          ),
        ),
        if (results.isEmpty)
          SliverFillRemaining(
            hasScrollBody: false,
            child: Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.search_off, size: 40),
                    const SizedBox(height: 12),
                    Text(
                      tr('No inspections found'),
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      tr('Try another date, batch ID, or filter.'),
                      textAlign: TextAlign.center,
                    ),
                    TextButton(
                      onPressed: () => setState(() {
                        _search.clear();
                        _type = null;
                        _freshness = null;
                      }),
                      child: Text(tr('Clear all filters')),
                    ),
                  ],
                ),
              ),
            ),
          )
        else
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 28),
            sliver: SliverList.separated(
              itemCount: results.length,
              separatorBuilder: (_, index) => const SizedBox(height: 8),
              itemBuilder: (context, index) => CepaSurface(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 2,
                ),
                child: InspectionRow(
                  results[index],
                  detailed: true,
                  onOpen: () => widget.onOpen(results[index]),
                  onPdf: () => widget.onGeneratePdf(results[index]),
                  onDelete: results[index].type == InspectionType.image
                      ? () => _delete(results[index])
                      : null,
                  deleting: _deleting.contains(results[index].id),
                ),
              ),
            ),
          ),
      ],
    );
  }
}
