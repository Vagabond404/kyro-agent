import 'package:flutter/services.dart';

class PhoneControlResult {
  final bool ok;
  final bool needsAccessibility;
  final List<String> summaries;

  const PhoneControlResult({
    required this.ok,
    required this.needsAccessibility,
    required this.summaries,
  });

  String get joinedSummary => summaries.join(' · ');
}

class PhoneControl {
  static const _channel = MethodChannel('com.kyro.kyro_mobile/phone_control');

  static Future<PhoneControlResult> executeActions(dynamic rawActions) async {
    if (rawActions is! List || rawActions.isEmpty) {
      return const PhoneControlResult(ok: true, needsAccessibility: false, summaries: []);
    }
    final actions = rawActions
        .whereType<Map>()
        .map((m) => m.map((k, v) => MapEntry(k.toString(), v)))
        .toList();
    if (actions.isEmpty) {
      return const PhoneControlResult(ok: true, needsAccessibility: false, summaries: []);
    }
    try {
      final res = await _channel.invokeMapMethod<String, dynamic>('executeActions', {'actions': actions});
      if (res == null) {
        return const PhoneControlResult(ok: false, needsAccessibility: false, summaries: []);
      }
      final rawSummaries = res['summaries'];
      final summaries = rawSummaries is List
          ? rawSummaries.map((e) => e.toString()).where((s) => s.isNotEmpty).toList()
          : <String>[];
      return PhoneControlResult(
        ok: res['ok'] == true,
        needsAccessibility: res['needs_accessibility'] == true,
        summaries: summaries,
      );
    } catch (_) {
      return const PhoneControlResult(ok: false, needsAccessibility: false, summaries: []);
    }
  }

  static Future<bool> isAccessibilityEnabled() async {
    try {
      final v = await _channel.invokeMethod<bool>('isAccessibilityEnabled');
      return v == true;
    } catch (_) {
      return false;
    }
  }

  static Future<void> openAccessibilitySettings() async {
    try {
      await _channel.invokeMethod('openAccessibilitySettings');
    } catch (_) {}
  }
}
