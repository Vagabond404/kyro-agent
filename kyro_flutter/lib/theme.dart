import 'package:flutter/material.dart';

/// Restrained matte Light & Dark themes (Linear / Stripe aesthetic).
/// Three fixed state colors max (primary, sky listening, amber alert).
class KyroTokens {
  static const blue = Color(0xFF2563EB);
  static const blueLight = Color(0xFF38BDF8);
  static const amber = Color(0xFFD97706);

  // Dark palette
  static const darkBg = Color(0xFF0C0E12);
  static const darkSurface = Color(0xFF13161C);
  static const darkElevated = Color(0xFF1A1E26);
  static const darkBorder = Color(0xFF252A34);
  static const darkText = Color(0xFFF3F4F6);
  static const darkMuted = Color(0xFF9CA3AF);

  // Light palette
  static const lightBg = Color(0xFFF6F7F9);
  static const lightSurface = Color(0xFFFFFFFF);
  static const lightElevated = Color(0xFFEEF1F4);
  static const lightBorder = Color(0xFFE2E6EC);
  static const lightText = Color(0xFF111827);
  static const lightMuted = Color(0xFF6B7280);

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
    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      scaffoldBackgroundColor: bg,
      colorScheme: ColorScheme(
        brightness: brightness,
        primary: primary,
        onPrimary: Colors.white,
        secondary: blueLight,
        onSecondary: darkBg,
        error: amber,
        onError: Colors.white,
        surface: surface,
        onSurface: text,
      ),
      dividerColor: border,
      appBarTheme: AppBarTheme(
        backgroundColor: bg,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: text,
          fontSize: 16,
          fontWeight: FontWeight.w600,
          letterSpacing: 0.2,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: primary, width: 1.2),
        ),
        hintStyle: TextStyle(color: muted, fontSize: 14),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: surface,
        indicatorColor: primary.withOpacity(0.14),
        elevation: 0,
        height: 64,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontSize: 12,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
            color: selected ? text : muted,
          );
        }),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return IconThemeData(
            size: 22,
            color: selected ? primary : muted,
          );
        }),
      ),
    );
  }
}
