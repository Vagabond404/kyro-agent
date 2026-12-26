import 'package:flutter/material.dart';

/// Modern matte OLED Dark & crisp Light themes inspired by Gemini & ChatGPT.
class KyroTokens {
  static const blue = Color(0xFF2563EB);
  static const blueLight = Color(0xFF60A5FA);
  static const sky = Color(0xFF38BDF8);
  static const emerald = Color(0xFF10B981);
  static const amber = Color(0xFFF59E0B);
  static const red = Color(0xFFEF4444);

  // OLED Dark palette (Gemini / ChatGPT inspired)
  static const darkBg = Color(0xFF0B0D12);
  static const darkSurface = Color(0xFF131720);
  static const darkElevated = Color(0xFF1B202C);
  static const darkBorder = Color(0xFF242B3A);
  static const darkText = Color(0xFFF3F5F8);
  static const darkMuted = Color(0xFF94A3B8);

  // Light palette
  static const lightBg = Color(0xFFF7F8FA);
  static const lightSurface = Color(0xFFFFFFFF);
  static const lightElevated = Color(0xFFEEF2F6);
  static const lightBorder = Color(0xFFE2E8F0);
  static const lightText = Color(0xFF0F172A);
  static const lightMuted = Color(0xFF64748B);

  static ThemeData darkTheme({Color primary = blue}) => _build(
        brightness: Brightness.dark,
        primary: primary,
        bg: darkBg,
        surface: darkSurface,
        elevated: darkElevated,
        border: darkBorder,
        text: darkText,
        muted: darkMuted,
      );

  static ThemeData lightTheme({Color primary = blue}) => _build(
        brightness: Brightness.light,
        primary: primary,
        bg: lightBg,
        surface: lightSurface,
        elevated: lightElevated,
        border: lightBorder,
        text: lightText,
        muted: lightMuted,
      );

  static ThemeData _build({
    required Brightness brightness,
    required Color primary,
    required Color bg,
    required Color surface,
    required Color elevated,
    required Color border,
    required Color text,
    required Color muted,
  }) {
    final isDark = brightness == Brightness.dark;
    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      scaffoldBackgroundColor: bg,
      colorScheme: ColorScheme(
        brightness: brightness,
        primary: primary,
        onPrimary: Colors.white,
        secondary: sky,
        onSecondary: darkBg,
        error: red,
        onError: Colors.white,
        surface: surface,
        onSurface: text,
        surfaceContainerHighest: elevated,
      ),
      dividerColor: border,
      hintColor: muted,
      appBarTheme: AppBarTheme(
        backgroundColor: bg,
        foregroundColor: text,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: true,
        titleTextStyle: TextStyle(
          color: text,
          fontSize: 16,
          fontWeight: FontWeight.w600,
          letterSpacing: -0.2,
        ),
      ),
      drawerTheme: DrawerThemeData(
        backgroundColor: isDark ? const Color(0xFF0F131B) : lightSurface,
        surfaceTintColor: Colors.transparent,
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: surface,
        surfaceTintColor: Colors.transparent,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: isDark ? elevated : lightText,
        contentTextStyle: const TextStyle(color: Colors.white, fontSize: 13.5),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: elevated,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: primary, width: 1.4),
        ),
        hintStyle: TextStyle(color: muted, fontSize: 14),
      ),
    );
  }
}
