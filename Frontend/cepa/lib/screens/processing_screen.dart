import 'package:flutter/material.dart';

import '../data/mock_data.dart';
import '../l10n/cepa_localizations.dart';
import '../services/cepa_api_service.dart';
import '../services/multi_image_inspection_service.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class ProcessingScreen extends StatefulWidget {
  const ProcessingScreen({
    super.key,
    required this.process,
    required this.onComplete,
    required this.onError,
  });

  final Future<Inspection> Function(
    CepaCancellationToken cancellationToken,
    ValueChanged<MultiImageProgress> onProgress,
  )
  process;
  final ValueChanged<Inspection> onComplete;
  final ValueChanged<Object> onError;

  @override
  State<ProcessingScreen> createState() => _ProcessingScreenState();
}

class _ProcessingScreenState extends State<ProcessingScreen> {
  final _cancellationToken = CepaCancellationToken();
  int _completedSteps = 0;
  int _totalSteps = 7;
  int _currentStep = 0;
  String? _status;
  static const _steps = [
    'Batch created',
    'Image uploaded',
    'Analysis job created',
    'Waiting for OnionAI worker',
    'OnionAI worker processing',
    'Result stored',
    'Result received',
  ];

  @override
  void initState() {
    super.initState();
    _process();
  }

  Future<void> _process() async {
    try {
      final inspection = await widget.process(_cancellationToken, (progress) {
        if (!mounted) return;
        setState(() {
          _completedSteps = progress.completedSteps.clamp(
            0,
            progress.totalSteps,
          );
          _totalSteps = progress.totalSteps;
          _currentStep = progress.currentStep.clamp(0, _steps.length);
          _status = progress.status;
        });
      });
      if (mounted) widget.onComplete(inspection);
    } catch (error) {
      if (mounted) widget.onError(error);
    }
  }

  void _cancel() {
    _cancellationToken.cancel();
    Navigator.pop(context);
  }

  @override
  void dispose() {
    _cancellationToken.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final progress = _totalSteps == 0 ? 0.0 : _completedSteps / _totalSteps;
    return Scaffold(
      body: BotanicalBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 32),
                child: Column(
                  children: [
                    CepaHeader(
                      leading: IconButton.filledTonal(
                        tooltip: tr('Cancel analysis'),
                        onPressed: _cancel,
                        icon: const Icon(Icons.arrow_back_ios_new),
                      ),
                    ),
                    const SizedBox(height: 28),
                    Text(
                      tr('Processing'),
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      _status ??
                          tr(
                            'Our AI is analyzing the image to assess freshness…',
                          ),
                      textAlign: TextAlign.center,
                      style: TextStyle(color: CepaColors.mutedText),
                    ),
                    const SizedBox(height: 30),
                    SizedBox(
                      width: 210,
                      height: 210,
                      child: Stack(
                        alignment: Alignment.center,
                        children: [
                          SizedBox.expand(
                            child: CircularProgressIndicator(
                              value: progress,
                              strokeWidth: 16,
                              strokeCap: StrokeCap.round,
                              backgroundColor: const Color(0xFFE3ECDD),
                              color: const Color(0xFF68B947),
                            ),
                          ),
                          Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(
                                Icons.eco,
                                color: CepaColors.secondary,
                                size: 38,
                              ),
                              Text(
                                '${(progress * 100).round()}%',
                                style: const TextStyle(
                                  fontSize: 36,
                                  fontWeight: FontWeight.w700,
                                  color: CepaColors.primary,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 26),
                    for (var i = 0; i < _steps.length; i++)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 7),
                        child: Row(
                          children: [
                            AnimatedContainer(
                              duration: const Duration(milliseconds: 180),
                              width: 30,
                              height: 30,
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: i < _currentStep
                                    ? const Color(0xFF63B441)
                                    : const Color(0xFFE6E8E9),
                              ),
                              child: Icon(
                                i < _currentStep ? Icons.check : Icons.circle,
                                color: i < _currentStep
                                    ? Colors.white
                                    : CepaColors.mutedText,
                                size: i < _currentStep ? 20 : 9,
                              ),
                            ),
                            const SizedBox(width: 14),
                            Expanded(
                              child: Text(
                                tr(_steps[i]),
                                style: TextStyle(
                                  color: i <= _currentStep
                                      ? CepaColors.primary
                                      : CepaColors.mutedText,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    const SizedBox(height: 24),
                    CepaSurface(
                      child: Row(
                        children: [
                          const Icon(Icons.lightbulb_outline, size: 36),
                          const SizedBox(width: 14),
                          Expanded(
                            child: Text(
                              tr(
                                'This may take a few seconds.\nPlease don’t close the app.',
                              ),
                            ),
                          ),
                        ],
                      ),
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
