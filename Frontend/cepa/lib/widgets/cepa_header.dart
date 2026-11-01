import 'package:flutter/material.dart';

import '../core/cepa_assets.dart';
import '../theme/cepa_theme.dart';

class CepaHeader extends StatelessWidget {
  const CepaHeader({super.key, this.leading, this.trailing});
  final Widget? leading;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      ?leading,
      Expanded(
        child: Semantics(
          label: 'Cepa. From field to fair grade.',
          excludeSemantics: true,
          child: Row(
            children: [
              Image.asset(
                CepaAssets.logo,
                width: 44,
                height: 68,
                fit: BoxFit.contain,
              ),
              const SizedBox(width: 5),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Cepa',
                      style: Theme.of(context).textTheme.headlineLarge
                          ?.copyWith(fontSize: 38, height: 1.15),
                    ),
                    const Text(
                      'FROM FIELD TO FAIR GRADE',
                      style: TextStyle(
                        fontSize: 7,
                        letterSpacing: 1.2,
                        color: CepaColors.primary,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
      if (trailing != null) ...[const SizedBox(width: 8), trailing!],
    ],
  );
}
