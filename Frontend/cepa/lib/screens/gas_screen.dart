import 'dart:async';

import 'package:flutter/material.dart';

import '../data/gas_data.dart';
import '../l10n/cepa_localizations.dart';
import '../services/firebase_gas_service.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class GasScreen extends StatefulWidget {
  const GasScreen({super.key, required this.onStopped});
  final Future<void> Function(GasReading) onStopped;
  @override
  State<GasScreen> createState() => _GasScreenState();
}

class _GasScreenState extends State<GasScreen> {
  FirebaseGasService? _gasService;
  StreamSubscription<GasSensorState>? _gasSubscription;
  GasSensorState _sensorState = const GasSensorState.loading();
  bool _monitoring = false;

  GasReading? get _reading =>
      _monitoring && _sensorState.phase == GasSensorPhase.live
      ? _sensorState.reading
      : null;

  @override
  void initState() {
    super.initState();
    try {
      final service = FirebaseGasService();
      _gasService = service;
      _gasSubscription = service.states.listen((state) {
        if (mounted) setState(() => _sensorState = state);
      });
    } catch (error) {
      _sensorState = GasSensorState.error(error.toString());
    }
  }

  Future<void> _toggle() async {
    if (_monitoring) {
      final reading = _reading;
      setState(() => _monitoring = false);
      if (reading == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(tr('Sensor data is unavailable.'))),
        );
        return;
      }
      await widget.onStopped(reading);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('Gas inspection saved to History.'))),
      );
    } else {
      setState(() => _monitoring = true);
    }
  }

  String get _statusLabel => switch (_sensorState.phase) {
    GasSensorPhase.loading => 'Connecting',
    GasSensorPhase.live => 'Online',
    GasSensorPhase.offline => 'Offline',
    GasSensorPhase.error => 'Unavailable',
  };

  String get _statusDetail => switch (_sensorState.phase) {
    GasSensorPhase.loading => 'Waiting for sensor data.',
    GasSensorPhase.live => 'Physical sensor heartbeat and reading are fresh.',
    GasSensorPhase.offline => 'Sensor is offline.',
    GasSensorPhase.error =>
      _sensorState.errorMessage ?? 'Sensor data is unavailable.',
  };

  bool get _isLive => _monitoring && _sensorState.phase == GasSensorPhase.live;

  @override
  void dispose() {
    _gasSubscription?.cancel();
    final service = _gasService;
    if (service != null) unawaited(service.dispose());
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    key: const PageStorageKey('gas-scroll'),
    padding: const EdgeInsets.fromLTRB(16, 20, 16, 28),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const CepaHeader(trailing: LanguageSelector()),
        const SizedBox(height: 24),
        Row(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    tr('Gas Sensor'),
                    style: Theme.of(context).textTheme.headlineLarge,
                  ),
                  const SizedBox(height: 6),
                  Text(
                    tr(
                      'Monitor the onion environment using real-time relative sensor responses.',
                    ),
                    style: TextStyle(color: CepaColors.mutedText, height: 1.45),
                  ),
                ],
              ),
            ),
            const LeafAccent(),
          ],
        ),
        const SizedBox(height: 12),
        CepaSurface(
          child: Row(
            children: [
              Container(
                width: 68,
                height: 68,
                decoration: BoxDecoration(
                  color: const Color(0xFFE9F4E5),
                  borderRadius: BorderRadius.circular(18),
                ),
                child: const Icon(Icons.sensors, size: 38),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      tr('Sensor Status'),
                      style: TextStyle(color: CepaColors.mutedText),
                    ),
                    Text(
                      '● ${tr(_statusLabel)}',
                      style: TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.w700,
                        color: _sensorState.phase == GasSensorPhase.live
                            ? Colors.green
                            : CepaColors.primary,
                      ),
                    ),
                    Text(
                      tr(_statusDetail),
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
        ),
        const SizedBox(height: 20),
        Row(
          children: [
            Expanded(
              child: Text(
                tr('Live Gas Readings'),
                style: Theme.of(context).textTheme.headlineMedium,
              ),
            ),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(
                color: const Color(0xFFE8F3E4),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Text(
                tr(_isLive ? '● Live' : '● Paused'),
                style: const TextStyle(
                  color: Color(0xFF08722A),
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (_isLive && _reading != null) ...[
          Align(
            alignment: Alignment.centerLeft,
            child: Container(
              key: const Key('gas-profile-status'),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
              decoration: BoxDecoration(
                color: const Color(0xFFFFF4D8),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Text(
                tr('Baseline not configured — anomaly not assessed'),
                style: const TextStyle(
                  color: Color(0xFF8A6100),
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ),
          const SizedBox(height: 8),
        ],
        GridView.count(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisCount: 2,
          crossAxisSpacing: 10,
          mainAxisSpacing: 10,
          childAspectRatio: 1.02,
          children: [
            _SensorCard(
              title: tr('MQ-135 Response Index'),
              subtitle: tr('Relative index'),
              value: _reading?.gasResponse.toStringAsFixed(1) ?? '—',
              icon: Icons.hub_outlined,
              color: const Color(0xFF2E8A35),
              background: const Color(0xFFEAF4E7),
            ),
            _SensorCard(
              title: tr('VOC-labelled Response Index'),
              subtitle: tr('Relative index'),
              value: _reading?.vocResponse.toStringAsFixed(1) ?? '—',
              icon: Icons.air,
              color: const Color(0xFFE69B00),
              background: const Color(0xFFFFF4D8),
            ),
            _SensorCard(
              title: tr('NH3-labelled Response Index'),
              subtitle: tr('Relative index'),
              value: _reading?.nh3Response.toStringAsFixed(1) ?? '—',
              icon: Icons.science_outlined,
              color: const Color(0xFFC53B56),
              background: const Color(0xFFFCE8EC),
            ),
            _SensorCard(
              title: tr('Temperature'),
              subtitle: tr('Ambient'),
              value: _reading == null
                  ? '—'
                  : '${_reading!.temperature.toStringAsFixed(1)}°C',
              icon: Icons.thermostat,
              color: const Color(0xFF3475D4),
              background: const Color(0xFFE7F0FC),
            ),
          ],
        ),
        const SizedBox(height: 14),
        FilledButton.icon(
          key: const Key('toggle-monitoring'),
          onPressed: _toggle,
          style: FilledButton.styleFrom(
            backgroundColor: _monitoring
                ? const Color(0xFFB42332)
                : const Color(0xFF3F7337),
          ),
          icon: Icon(
            _monitoring
                ? Icons.stop_circle_outlined
                : Icons.play_circle_outline,
          ),
          label: Text(tr(_monitoring ? 'Stop Monitoring' : 'Start Monitoring')),
        ),
        const SizedBox(height: 12),
        CepaSurface(
          child: Row(
            children: [
              const Icon(Icons.info_outline),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  tr(
                    'Displayed gas values are uncalibrated relative indices from the Firebase feed, not ppm or gas-specific concentrations. Humidity is retained as an environmental reading.',
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    ),
  );
}

class _SensorCard extends StatelessWidget {
  const _SensorCard({
    required this.title,
    required this.subtitle,
    required this.value,
    required this.icon,
    required this.color,
    required this.background,
  });
  final String title, subtitle, value;
  final IconData icon;
  final Color color, background;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(10),
    decoration: BoxDecoration(
      color: background,
      borderRadius: BorderRadius.circular(18),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(icon, color: color, size: 24),
            const SizedBox(width: 7),
            Expanded(
              child: Text(
                title,
                style: const TextStyle(
                  fontSize: 11,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
        ),
        Text(
          subtitle,
          style: const TextStyle(fontSize: 10, color: CepaColors.mutedText),
        ),
        const Spacer(),
        Text(
          value,
          style: TextStyle(
            fontSize: 22,
            fontWeight: FontWeight.w700,
            color: color,
          ),
        ),
      ],
    ),
  );
}
