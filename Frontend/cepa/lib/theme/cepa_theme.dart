import 'package:flutter/material.dart';

abstract final class CepaColors {
  static const primary = Color(0xFF1E3A2F);
  static const secondary = Color(0xFF2E7D32);
  static const background = Color(0xFFFAF9F5);
  static const surface = Color(0xFFFFFFFF);
  static const warning = Color(0xFFF59E0B);
  static const reject = Color(0xFFEF4444);
  static const successBackground = Color(0xFFD1E7D6);
  static const errorBackground = Color(0xFFFDE8E8);
  static const warningBackground = Color(0xFFFEF3C7);
  static const infoBackground = Color(0xFFDBEAFE);
  static const border = Color(0xFFE5E7EB);
  static const text = Color(0xFF1F2937);
  static const mutedText = Color(0xFF596779);
}

abstract final class CepaSpacing {
  static const xs = 4.0;
  static const sm = 8.0;
  static const md = 16.0;
  static const lg = 24.0;
  static const xl = 32.0;
}

abstract final class CepaRadii {
  static const card = 20.0;
  static const field = 16.0;
  static const pill = 999.0;
}

abstract final class CepaTheme {
  static ThemeData get light {
    const scheme = ColorScheme.light(
      primary: CepaColors.primary,
      onPrimary: Colors.white,
      secondary: CepaColors.secondary,
      onSecondary: Colors.white,
      surface: CepaColors.surface,
      onSurface: CepaColors.text,
      error: Color(0xFFB42332),
      onError: Colors.white,
      outline: CepaColors.mutedText,
      outlineVariant: CepaColors.border,
    );
    final base = ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      fontFamily: 'Inter',
    );
    TextStyle heading(double size, double height) => TextStyle(
      fontFamily: 'PlayfairDisplay',
      fontSize: size,
      height: height / size,
      fontWeight: FontWeight.w700,
      color: CepaColors.primary,
    );
    final border = OutlineInputBorder(
      borderRadius: BorderRadius.circular(CepaRadii.field),
      borderSide: const BorderSide(color: CepaColors.border),
    );
    return base.copyWith(
      scaffoldBackgroundColor: CepaColors.background,
      textTheme: base.textTheme.copyWith(
        headlineLarge: heading(32, 40),
        headlineMedium: heading(24, 32),
        headlineSmall: heading(20, 28),
        bodyLarge: const TextStyle(
          fontFamily: 'Inter',
          fontSize: 16,
          height: 1.5,
          color: CepaColors.text,
        ),
        bodyMedium: const TextStyle(
          fontFamily: 'Inter',
          fontSize: 14,
          height: 20 / 14,
          color: CepaColors.mutedText,
        ),
        bodySmall: const TextStyle(
          fontFamily: 'Inter',
          fontSize: 12,
          height: 16 / 12,
          color: CepaColors.mutedText,
        ),
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: CepaColors.background,
        foregroundColor: CepaColors.primary,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      cardTheme: CardThemeData(
        color: CepaColors.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(CepaRadii.card),
          side: const BorderSide(color: CepaColors.border),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(48, 52),
          padding: const EdgeInsets.symmetric(
            horizontal: CepaSpacing.lg,
            vertical: CepaSpacing.md,
          ),
          textStyle: const TextStyle(
            fontFamily: 'Inter',
            fontSize: 16,
            fontWeight: FontWeight.w600,
          ),
          shape: const StadiumBorder(),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(48, 52),
          side: const BorderSide(color: CepaColors.secondary),
          shape: const StadiumBorder(),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: CepaColors.background,
        contentPadding: const EdgeInsets.all(CepaSpacing.md),
        border: border,
        enabledBorder: border,
        focusedBorder: border.copyWith(
          borderSide: const BorderSide(color: CepaColors.secondary, width: 2),
        ),
        errorBorder: border.copyWith(
          borderSide: BorderSide(color: scheme.error),
        ),
        focusedErrorBorder: border.copyWith(
          borderSide: BorderSide(color: scheme.error, width: 2),
        ),
      ),
      dividerTheme: const DividerThemeData(
        color: CepaColors.border,
        thickness: 1,
      ),
      iconTheme: const IconThemeData(color: CepaColors.primary, size: 24),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: CepaColors.surface,
        indicatorColor: const Color(0xFFEEF2E6),
        iconTheme: WidgetStateProperty.resolveWith(
          (states) => IconThemeData(
            color: states.contains(WidgetState.selected)
                ? CepaColors.primary
                : CepaColors.mutedText,
            size: 28,
          ),
        ),
        labelTextStyle: WidgetStateProperty.resolveWith(
          (states) => TextStyle(
            fontFamily: 'Inter',
            fontSize: 12,
            color: states.contains(WidgetState.selected)
                ? CepaColors.primary
                : CepaColors.mutedText,
          ),
        ),
      ),
    );
  }
}
