import 'dart:io';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../l10n/cepa_localizations.dart';
import '../models/inspection_image.dart';
import '../theme/cepa_theme.dart';
import '../widgets/cepa_header.dart';
import '../widgets/cepa_ui.dart';

class CameraScreen extends StatefulWidget {
  const CameraScreen({super.key, required this.onAnalyze});
  final ValueChanged<List<InspectionImage>> onAnalyze;

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen>
    with WidgetsBindingObserver {
  final _picker = ImagePicker();
  CameraController? _camera;
  List<InspectionImage> _selectedImages = const [];
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _initializeCamera();
  }

  Future<void> _initializeCamera() async {
    try {
      final cameras = await availableCameras();
      if (cameras.isEmpty) throw CameraException('none', 'No camera');
      final back = cameras.firstWhere(
        (camera) => camera.lensDirection == CameraLensDirection.back,
        orElse: () => cameras.first,
      );
      final controller = CameraController(
        back,
        ResolutionPreset.high,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );
      await controller.initialize();
      if (!mounted) {
        await controller.dispose();
        return;
      }
      await _camera?.dispose();
      setState(() {
        _camera = controller;
        _selectedImages = const [];
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {});
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final controller = _camera;
    if (controller == null || !controller.value.isInitialized) return;
    if (state == AppLifecycleState.inactive) {
      controller.dispose();
      _camera = null;
    } else if (state == AppLifecycleState.resumed) {
      _initializeCamera();
    }
  }

  Future<void> _capture() async {
    final controller = _camera;
    if (controller == null || !controller.value.isInitialized) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            tr('Camera is unavailable. Select an image from the gallery.'),
          ),
        ),
      );
      return;
    }
    setState(() => _busy = true);
    try {
      final shot = await controller.takePicture();
      if (!mounted) return;
      setState(() {
        _selectedImages = [InspectionImage(path: shot.path, isAsset: false)];
      });
    } on CameraException {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('Could not capture the image.'))),
      );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _pickGallery() async {
    try {
      final images = await _picker.pickMultiImage();
      if (!mounted || images.isEmpty) return;
      setState(() {
        _selectedImages = images
            .map((image) => InspectionImage(path: image.path, isAsset: false))
            .toList(growable: false);
      });
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(tr('Gallery is unavailable.'))));
    }
  }

  void _scan() {
    if (_selectedImages.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('Capture or select an image first.'))),
      );
      return;
    }
    widget.onAnalyze(List.unmodifiable(_selectedImages));
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _camera?.dispose();
    super.dispose();
  }

  Widget _preview() {
    final selected = _selectedImages.lastOrNull;
    if (selected != null) {
      return selected.isAsset
          ? Image.asset(selected.path, fit: BoxFit.cover)
          : Image.file(File(selected.path), fit: BoxFit.cover);
    }
    final controller = _camera;
    if (controller != null && controller.value.isInitialized) {
      return _CoveredCameraPreview(controller: controller);
    }
    return const ColoredBox(color: Colors.black);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: BotanicalBackground(
      child: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 600),
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 28),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  CepaHeader(
                    leading: IconButton.filledTonal(
                      tooltip: tr('Back'),
                      onPressed: () => Navigator.pop(context),
                      icon: const Icon(Icons.arrow_back_ios_new),
                    ),
                    trailing: IconButton.filledTonal(
                      tooltip: tr('Capture guidance'),
                      onPressed: () => showDialog<void>(
                        context: context,
                        builder: (context) => AlertDialog(
                          title: Text(tr('Capture guidance')),
                          content: Text(
                            tr(
                              'Capture or upload clear onion batch images using even lighting.',
                            ),
                          ),
                          actions: [
                            TextButton(
                              onPressed: () => Navigator.pop(context),
                              child: Text(tr('Done')),
                            ),
                          ],
                        ),
                      ),
                      icon: const Icon(Icons.help_outline),
                    ),
                  ),
                  const SizedBox(height: 22),
                  Text(
                    tr('Capture Inspection'),
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.headlineLarge,
                  ),
                  const SizedBox(height: 6),
                  Text(
                    tr('Capture or upload onion images for inspection.'),
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: CepaColors.mutedText),
                  ),
                  const SizedBox(height: 18),
                  AspectRatio(
                    aspectRatio: .82,
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(18),
                      child: Stack(
                        fit: StackFit.expand,
                        children: [
                          _preview(),
                          Positioned(
                            left: 30,
                            right: 30,
                            bottom: 18,
                            child: Container(
                              padding: const EdgeInsets.all(12),
                              decoration: BoxDecoration(
                                color: const Color(0xD91A2024),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: Text(
                                tr(
                                  'Keep the onion batch clearly in view\nMake sure the image is well lit',
                                ),
                                textAlign: TextAlign.center,
                                style: const TextStyle(
                                  color: Colors.white,
                                  height: 1.4,
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  if (_selectedImages.length > 1) ...[
                    const SizedBox(height: 10),
                    SizedBox(
                      height: 64,
                      child: ListView.separated(
                        key: const Key('selected-image-previews'),
                        scrollDirection: Axis.horizontal,
                        itemCount: _selectedImages.length,
                        separatorBuilder: (_, _) => const SizedBox(width: 8),
                        itemBuilder: (context, index) {
                          final image = _selectedImages[index];
                          return ClipRRect(
                            borderRadius: BorderRadius.circular(8),
                            child: image.isAsset
                                ? Image.asset(
                                    image.path,
                                    width: 64,
                                    fit: BoxFit.cover,
                                  )
                                : Image.file(
                                    File(image.path),
                                    width: 64,
                                    fit: BoxFit.cover,
                                  ),
                          );
                        },
                      ),
                    ),
                  ],
                  const SizedBox(height: 10),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                    children: [
                      _CaptureAction(
                        label: tr('Gallery'),
                        icon: Icons.photo_outlined,
                        onPressed: _busy ? null : _pickGallery,
                      ),
                      Semantics(
                        button: true,
                        label: tr('Capture photo'),
                        child: InkWell(
                          customBorder: const CircleBorder(),
                          onTap: _busy ? null : _capture,
                          child: Container(
                            width: 76,
                            height: 76,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              color: CepaColors.secondary,
                              border: Border.all(color: Colors.white, width: 5),
                              boxShadow: const [
                                BoxShadow(
                                  color: Color(0x22000000),
                                  blurRadius: 10,
                                ),
                              ],
                            ),
                            child: _busy
                                ? const Padding(
                                    padding: EdgeInsets.all(22),
                                    child: CircularProgressIndicator(
                                      color: Colors.white,
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Icon(
                                    Icons.camera_alt_outlined,
                                    color: Colors.white,
                                    size: 30,
                                  ),
                          ),
                        ),
                      ),
                      _CaptureAction(
                        key: const Key('scan-image'),
                        label: tr('Scan'),
                        icon: Icons.search,
                        onPressed: _busy ? null : _scan,
                      ),
                    ],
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

class _CoveredCameraPreview extends StatelessWidget {
  const _CoveredCameraPreview({required this.controller});

  final CameraController controller;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final cameraRatio = controller.value.aspectRatio;
      final previewRatio =
          MediaQuery.orientationOf(context) == Orientation.portrait
          ? 1 / cameraRatio
          : cameraRatio;
      final frameRatio = constraints.maxWidth / constraints.maxHeight;
      final width = previewRatio > frameRatio
          ? constraints.maxHeight * previewRatio
          : constraints.maxWidth;
      final height = previewRatio > frameRatio
          ? constraints.maxHeight
          : constraints.maxWidth / previewRatio;
      return ClipRect(
        child: OverflowBox(
          minWidth: width,
          maxWidth: width,
          minHeight: height,
          maxHeight: height,
          child: SizedBox(
            width: width,
            height: height,
            child: CameraPreview(controller),
          ),
        ),
      );
    },
  );
}

class _CaptureAction extends StatelessWidget {
  const _CaptureAction({
    super.key,
    required this.label,
    required this.icon,
    required this.onPressed,
  });
  final String label;
  final IconData icon;
  final VoidCallback? onPressed;
  @override
  Widget build(BuildContext context) => TextButton(
    onPressed: onPressed,
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [Icon(icon, size: 30), const SizedBox(height: 4), Text(label)],
    ),
  );
}
