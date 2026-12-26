import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:home_widget/home_widget.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class KyroConfig {
  final String serverUrl;
  final String token;
  final bool ttsEnabled;
  final bool forwardTelegram;
  final int mascotColorValue;
  final String themeMode; // "dark" | "light" | "system"

  const KyroConfig({
    this.serverUrl = '',
    this.token = '',
    this.ttsEnabled = true,
    this.forwardTelegram = false,
    this.mascotColorValue = 0xFF2563EB,
    this.themeMode = 'dark',
  });

  ThemeMode get resolvedThemeMode => switch (themeMode) {
        'light' => ThemeMode.light,
        'system' => ThemeMode.system,
        _ => ThemeMode.dark,
      };

  static Future<KyroConfig> load() async {
    final p = await SharedPreferences.getInstance();
    return KyroConfig(
      serverUrl: p.getString('kyro_server_url') ?? '',
      token: p.getString('kyro_server_token') ?? '',
      ttsEnabled: p.getBool('kyro_tts') ?? true,
      forwardTelegram: p.getBool('kyro_forward_tg') ?? false,
      mascotColorValue: p.getInt('kyro_mascot_color') ?? 0xFF2563EB,
      themeMode: p.getString('kyro_theme_mode') ?? 'dark',
    );
  }

  Future<void> save() async {
    final p = await SharedPreferences.getInstance();
    await p.setString('kyro_server_url', serverUrl.trim());
    await p.setString('kyro_server_token', token.trim());
    await p.setBool('kyro_tts', ttsEnabled);
    await p.setBool('kyro_forward_tg', forwardTelegram);
    await p.setInt('kyro_mascot_color', mascotColorValue);
    await p.setString('kyro_theme_mode', themeMode);
    // Sync appearance settings to Android home-screen widgets
    try {
      await HomeWidget.saveWidgetData('theme_mode', themeMode);
      await HomeWidget.saveWidgetData('mascot_color', mascotColorValue);
      await HomeWidget.updateWidget(name: 'KyroCompactWidgetProvider');
      await HomeWidget.updateWidget(name: 'KyroActionsWidgetProvider');
      await HomeWidget.updateWidget(name: 'KyroStatusWidgetProvider');
      await HomeWidget.updateWidget(name: 'KyroBarWidgetProvider');
    } catch (_) {}
  }
}

class KyroApi {
  final KyroConfig config;

  KyroApi(this.config);

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (config.token.isNotEmpty) 'Authorization': 'Bearer ${config.token}',
      };

  Uri _uri(String path) {
    final base = config.serverUrl.trim().replaceAll(RegExp(r'/$'), '');
    return Uri.parse('$base$path');
  }

  Future<Map<String, dynamic>> getOverview() async {
    if (config.serverUrl.isEmpty) {
      return {'ok': false, 'error': 'Server not configured.'};
    }
    try {
      final res = await http
          .get(_uri('/api/mobile/overview'), headers: _headers)
          .timeout(const Duration(seconds: 10));
      final data = _decode(res);
      if (data['ok'] == true) {
        try {
          await HomeWidget.saveWidgetData('status', 'Online');
          await HomeWidget.saveWidgetData('cpu', '${(data['cpu_percent'] ?? 0).round()}%');
          await HomeWidget.saveWidgetData('ram', '${(data['ram_used_percent'] ?? 0).round()}%');
          await HomeWidget.saveWidgetData('tasks', '${((data['tasks'] as List?) ?? []).length}');
          await HomeWidget.updateWidget(name: 'KyroStatusWidgetProvider');
          await HomeWidget.updateWidget(name: 'KyroActionsWidgetProvider');
        } catch (_) {}
      }
      return data;
    } catch (e) {
      return {'ok': false, 'error': e.toString()};
    }
  }

  Future<Map<String, dynamic>> sendMessage(String message) async {
    try {
      final res = await http
          .post(
            _uri('/api/mobile/chat'),
            headers: _headers,
            body: jsonEncode({
              'message': message,
              'send_telegram': config.forwardTelegram,
            }),
          )
          .timeout(const Duration(seconds: 120));
      return _decode(res);
    } catch (e) {
      return {'ok': false, 'error': e.toString()};
    }
  }

  Future<List<dynamic>> getPendingApprovals() async {
    if (config.serverUrl.isEmpty) return const [];
    try {
      final res = await http
          .get(_uri('/api/mobile/approvals?status=pending'), headers: _headers)
          .timeout(const Duration(seconds: 8));
      final data = _decode(res);
      if (data['ok'] == true && data['approvals'] is List) {
        return data['approvals'] as List;
      }
    } catch (_) {}
    return const [];
  }

  Future<bool> decideApproval(String id, String decision) async {
    try {
      final res = await http
          .post(
            _uri('/api/mobile/approvals/$id/decide'),
            headers: _headers,
            body: jsonEncode({'decision': decision}),
          )
          .timeout(const Duration(seconds: 10));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<Map<String, dynamic>> createTask({
    required String payload,
    required String when,
  }) async {
    try {
      final res = await http
          .post(
            _uri('/api/mobile/tasks'),
            headers: _headers,
            body: jsonEncode({
              'name': payload.length > 32 ? payload.substring(0, 32) : payload,
              'payload': payload,
              'when': when,
            }),
          )
          .timeout(const Duration(seconds: 15));
      return _decode(res);
    } catch (e) {
      return {'ok': false, 'error': e.toString()};
    }
  }

  Future<bool> deleteTask(int id) async {
    try {
      final res = await http
          .delete(_uri('/api/mobile/tasks/$id'), headers: _headers)
          .timeout(const Duration(seconds: 10));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<bool> agentAction(String action) async {
    try {
      final res = await http
          .post(_uri('/api/server/agent/$action'), headers: _headers)
          .timeout(const Duration(seconds: 15));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Map<String, dynamic> _decode(http.Response res) {
    try {
      final body = jsonDecode(utf8.decode(res.bodyBytes));
      if (body is Map<String, dynamic>) {
        if (res.statusCode >= 400) body['ok'] = false;
        return body;
      }
      return {'ok': res.statusCode < 400};
    } catch (_) {
      return {'ok': false, 'error': 'HTTP ${res.statusCode}'};
    }
  }
}
