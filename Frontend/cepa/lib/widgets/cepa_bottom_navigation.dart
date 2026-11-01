import 'package:flutter/material.dart';

import '../theme/cepa_theme.dart';
import '../l10n/cepa_localizations.dart';

enum CepaDestination { home, history, camera, gas, profile }

/// Presentation only: the parent owns selection and navigation.
class CepaBottomNavigation extends StatelessWidget {
  const CepaBottomNavigation({
    super.key,
    required this.selectedDestination,
    required this.onSelected,
  });
  final CepaDestination selectedDestination;
  final ValueChanged<CepaDestination> onSelected;

  @override
  Widget build(BuildContext context) => NavigationBar(
    height: 84 + (MediaQuery.textScalerOf(context).scale(12) - 12).clamp(0, 36),
    selectedIndex: selectedDestination.index,
    onDestinationSelected: (index) => onSelected(CepaDestination.values[index]),
    destinations: [
      NavigationDestination(
        icon: const Icon(Icons.home_outlined),
        selectedIcon: const Icon(Icons.home),
        label: tr('Home'),
      ),
      NavigationDestination(
        icon: const Icon(Icons.schedule_outlined),
        selectedIcon: const Icon(Icons.watch_later),
        label: tr('History'),
      ),
      NavigationDestination(
        icon: const CircleAvatar(
          radius: 24,
          backgroundColor: CepaColors.secondary,
          child: Icon(Icons.camera_alt_outlined, color: Colors.white),
        ),
        label: tr('Camera'),
      ),
      NavigationDestination(
        icon: const Icon(Icons.cloud_outlined),
        selectedIcon: const Icon(Icons.cloud),
        label: tr('Gas'),
      ),
      NavigationDestination(
        icon: const Icon(Icons.person_outline),
        selectedIcon: const Icon(Icons.person),
        label: tr('Profile'),
      ),
    ],
  );
}
