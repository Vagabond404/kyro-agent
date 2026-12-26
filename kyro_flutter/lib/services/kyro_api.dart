import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:home_widget/home_widget.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ModelInfo {
  final String id;
  final String label;
  final String subtitle;
  const ModelInfo({required this.id, required this.label, required this.subtitle});
}

const List<ModelInfo> kDefaultModels = [
  ModelInfo(id: 'gemini-helium-high', label: 'Gemini Helium', subtitle: 'Rapide & efficace'),
  ModelInfo(id: 'gemini-4-hydrogen-medium', label: 'Gemini 4 Hydrogen', subtitle: 'Équilibré'),
  ModelInfo(id: 'gemini-4-neon-medium', label: 'Gemini 4 Neon', subtitle: 'Raisonnement rapide'),
  ModelInfo(id: 'gemini-4-carbon-medium', label: 'Gemini 4 Carbon', subtitle: 'Analyse profonde'),
  ModelInfo(id: 'gemini-pro-orchestrator', label: 'Orchestrator', subtitle: 'Planificateur + exécuteur'),
  ModelInfo(id: 'claude-sonnet-5-5-medium', label: 'Claude Sonnet 5.5', subtitle: 'Code & précision'),
];

class ChatAttachment {
  final String name;
  final String mimeType;
  final String? base64Data;
  final String? localPath;
  final int sizeBytes;

  const ChatAttachment({
    required this.name,
    required this.mimeType,
    this.base64Data,
    this.localPath,
    this.sizeBytes = 0,
  });

  bool get isImage => mimeType.startsWith('image/');

  Map<String, dynamic> toApiJson() => {
        'name': name,
        'mime_type': mimeType,
        'data_b64': base64Data ?? '',
      };

  Map<String, dynamic> toMetaJson() => {
        'name': name,
        'mime_type': mimeType,
        'size_bytes': sizeBytes,
      };

  factory ChatAttachment.fromMetaJson(Map<String, dynamic> json) => ChatAttachment(
        name: (json['name'] ?? 'file').toString(),
        mimeType: (json['mime_type'] ?? 'application/octet-stream').toString(),
        sizeBytes: (json['size_bytes'] is num) ? (json['size_bytes'] as num).toInt() : 0,
      );
}

class ChatMessage {
  final String id;
  final String text;
  final bool isUser;
  final DateTime createdAt;
  final List<ChatAttachment> attachments;
  final bool isError;

  const ChatMessage({
    required this.id,
    required this.text,
    required this.isUser,
    required this.createdAt,
    this.attachments = const [],
    this.isError = false,
  });

  Map<String, dynamic> toJson() => {
        'id': id,
        'text': text,
        'isUser': isUser,
        'createdAt': createdAt.toIso8601String(),
        'attachments': attachments.map((a) => a.toMetaJson()).toList(),
        'isError': isError,
      };

  factory ChatMessage.fromJson(Map<String, dynamic> json) => ChatMessage(
        id: (json['id'] ?? '').toString(),
        text: (json['text'] ?? '').toString(),
        isUser: json['isUser'] == true,
        createdAt: DateTime.tryParse((json['createdAt'] ?? '').toString()) ?? DateTime.now(),
        attachments: ((json['attachments'] as List?) ?? const [])
            .whereType<Map<String, dynamic>>()
            .map(ChatAttachment.fromMetaJson)
            .toList(),
        isError: json['isError'] == true,
      );
}

class ChatSession {
  final String id;
  String title;
  final DateTime updatedAt;
  final List<ChatMessage> messages;

  ChatSession({
    required this.id,
    required this.title,
    required this.updatedAt,
    List<ChatMessage>? messages,
  }) : messages = messages ?? [];

  Map<String, dynamic> toJson() => {
        'id': id,
        'title': title,
        'updatedAt': updatedAt.toIso8601String(),
        'messages': messages.map((m) => m.toJson()).toList(),
      };

  factory ChatSession.fromJson(Map<String, dynamic> json) => ChatSession(
        id: (json['id'] ?? DateTime.now().millisecondsSinceEpoch.toString()).toString(),
        title: (json['title'] ?? 'Nouvelle discussion').toString(),
        updatedAt: DateTime.tryParse((json['updatedAt'] ?? '').toString()) ?? DateTime.now(),
        messages: ((json['messages'] as List?) ?? const [])
            .whereType<Map<String, dynamic>>()
            .map(ChatMessage.fromJson)
            .toList(),
      );
}

class KyroConfig {
  final String serverUrl;
  final String token;
  final String agentName;
  final String model;
  final String language; // "fr_FR" | "en_US"
  final String voiceId;
  final String voiceRate; // e.g. "+10%"
  final String voiceMode; // "auto" | "ptt"
  final bool wakeWordEnabled;
  final bool ttsEnabled;
class KyroConfig {
  final String serverUrl;
  final String token;
  final String agentName;
  final String model;
  final String language;
  final String voiceId;
  final String voiceRate;
  final double speakerVolume; // 0.5 .. 1.0
  final String voiceMode; // "auto" | "ptt"
  final bool wakeWordEnabled;
  final bool wakeChimeEnabled;
  final bool hapticEnabled;
  final int overlayAutoCloseSec; // 10, 20, 30, 60, 0 (never)
  final double overlayBlurSigma; // 6, 14, 24
  final String mascotSize; // "compact" | "normal" | "large"
  final bool showActivityPill;
  final bool phoneActionToast;
  final bool sendCallSummaryTg;
  final int proTimeoutSec; // 60, 120, 180, 300
  final String laneMode; // "smart" | "fast" | "pro"
  final bool ttsEnabled;
  final bool forwardTelegram;
  final int mascotColorValue;
  final String themeMode; // "light" | "dark" | "system"

  const KyroConfig({
    this.serverUrl = '',
    this.token = '',
    this.agentName = 'Atlas',
    this.model = 'gemini-helium-high',
    this.language = 'fr_FR',
    this.voiceId = 'fr-FR-RemyMultilingualNeural',
    this.voiceRate = '+10%',
    this.speakerVolume = 1.0,
    this.voiceMode = 'ptt',
    this.wakeWordEnabled = false,
    this.wakeChimeEnabled = true,
    this.hapticEnabled = true,
    this.overlayAutoCloseSec = 20,
    this.overlayBlurSigma = 14.0,
    this.mascotSize = 'normal',
    this.showActivityPill = true,
    this.phoneActionToast = true,
    this.sendCallSummaryTg = true,
    this.proTimeoutSec = 180,
    this.laneMode = 'smart',
    this.ttsEnabled = false,
    this.forwardTelegram = false,
    this.mascotColorValue = 0xFF2563EB,
    this.themeMode = 'light',
  });

  ThemeMode get resolvedThemeMode => switch (themeMode) {
        'dark' => ThemeMode.dark,
        'system' => ThemeMode.system,
        _ => ThemeMode.light,
      };

  String get ttsLocale => language.replaceAll('_', '-');

  KyroConfig copyWith({
    String? serverUrl,
    String? token,
    String? agentName,
    String? model,
    String? language,
    String? voiceId,
    String? voiceRate,
    double? speakerVolume,
    String? voiceMode,
    bool? wakeWordEnabled,
    bool? wakeChimeEnabled,
    bool? hapticEnabled,
    int? overlayAutoCloseSec,
    double? overlayBlurSigma,
    String? mascotSize,
    bool? showActivityPill,
    bool? phoneActionToast,
    bool? sendCallSummaryTg,
    int? proTimeoutSec,
    String? laneMode,
    bool? ttsEnabled,
    bool? forwardTelegram,
    int? mascotColorValue,
    String? themeMode,
  }) =>
      KyroConfig(
        serverUrl: serverUrl ?? this.serverUrl,
        token: token ?? this.token,
        agentName: agentName ?? this.agentName,
        model: model ?? this.model,
        language: language ?? this.language,
        voiceId: voiceId ?? this.voiceId,
        voiceRate: voiceRate ?? this.voiceRate,
        speakerVolume: speakerVolume ?? this.speakerVolume,
        voiceMode: voiceMode ?? this.voiceMode,
        wakeWordEnabled: wakeWordEnabled ?? this.wakeWordEnabled,
        wakeChimeEnabled: wakeChimeEnabled ?? this.wakeChimeEnabled,
        hapticEnabled: hapticEnabled ?? this.hapticEnabled,
        overlayAutoCloseSec: overlayAutoCloseSec ?? this.overlayAutoCloseSec,
        overlayBlurSigma: overlayBlurSigma ?? this.overlayBlurSigma,
        mascotSize: mascotSize ?? this.mascotSize,
        showActivityPill: showActivityPill ?? this.showActivityPill,
        phoneActionToast: phoneActionToast ?? this.phoneActionToast,
        sendCallSummaryTg: sendCallSummaryTg ?? this.sendCallSummaryTg,
        proTimeoutSec: proTimeoutSec ?? this.proTimeoutSec,
        laneMode: laneMode ?? this.laneMode,
        ttsEnabled: ttsEnabled ?? this.ttsEnabled,
        forwardTelegram: forwardTelegram ?? this.forwardTelegram,
        mascotColorValue: mascotColorValue ?? this.mascotColorValue,
        themeMode: themeMode ?? this.themeMode,
      );

  static Future<KyroConfig> load() async {
    try {
      final p = await SharedPreferences.getInstance();
      return KyroConfig(
        serverUrl: p.getString('kyro_server_url') ?? '',
        token: p.getString('kyro_server_token') ?? '',
        agentName: p.getString('kyro_agent_name') ?? 'Atlas',
        model: p.getString('kyro_model') ?? 'gemini-helium-high',
        language: p.getString('kyro_lang') ?? 'fr_FR',
        voiceId: p.getString('kyro_voice_id') ?? 'fr-FR-RemyMultilingualNeural',
        voiceRate: p.getString('kyro_voice_rate') ?? '+10%',
        speakerVolume: p.getDouble('kyro_speaker_volume') ?? 1.0,
        voiceMode: p.getString('kyro_voice_mode') ?? 'ptt',
        wakeWordEnabled: p.getBool('kyro_wake_word') ?? false,
        wakeChimeEnabled: p.getBool('kyro_wake_chime') ?? true,
        hapticEnabled: p.getBool('kyro_haptic') ?? true,
        overlayAutoCloseSec: p.getInt('kyro_overlay_close_sec') ?? 20,
        overlayBlurSigma: p.getDouble('kyro_overlay_blur') ?? 14.0,
        mascotSize: p.getString('kyro_mascot_size') ?? 'normal',
        showActivityPill: p.getBool('kyro_show_activity') ?? true,
        phoneActionToast: p.getBool('kyro_phone_toast') ?? true,
        sendCallSummaryTg: p.getBool('kyro_call_summary_tg') ?? true,
        proTimeoutSec: p.getInt('kyro_pro_timeout_sec') ?? 180,
        laneMode: p.getString('kyro_lane_mode') ?? 'smart',
        ttsEnabled: p.getBool('kyro_tts') ?? false,
        forwardTelegram: p.getBool('kyro_forward_tg') ?? false,
        mascotColorValue: p.getInt('kyro_mascot_color') ?? 0xFF2563EB,
        themeMode: p.getString('kyro_theme_mode') ?? 'light',
      );
    } catch (_) {
      return const KyroConfig();
    }
  }

  Future<void> save() async {
    try {
      final p = await SharedPreferences.getInstance();
      await p.setString('kyro_server_url', serverUrl.trim());
      await p.setString('kyro_server_token', token.trim());
      await p.setString('kyro_agent_name', agentName.trim().isEmpty ? 'Atlas' : agentName.trim());
      await p.setString('kyro_model', model);
      await p.setString('kyro_lang', language);
      await p.setString('kyro_voice_id', voiceId);
      await p.setString('kyro_voice_rate', voiceRate);
      await p.setDouble('kyro_speaker_volume', speakerVolume);
      await p.setString('kyro_voice_mode', voiceMode);
      await p.setBool('kyro_wake_word', wakeWordEnabled);
      await p.setBool('kyro_wake_chime', wakeChimeEnabled);
      await p.setBool('kyro_haptic', hapticEnabled);
      await p.setInt('kyro_overlay_close_sec', overlayAutoCloseSec);
      await p.setDouble('kyro_overlay_blur', overlayBlurSigma);
      await p.setString('kyro_mascot_size', mascotSize);
      await p.setBool('kyro_show_activity', showActivityPill);
      await p.setBool('kyro_phone_toast', phoneActionToast);
      await p.setBool('kyro_call_summary_tg', sendCallSummaryTg);
      await p.setInt('kyro_pro_timeout_sec', proTimeoutSec);
      await p.setString('kyro_lane_mode', laneMode);
      await p.setBool('kyro_tts', ttsEnabled);
      await p.setBool('kyro_forward_tg', forwardTelegram);
      await p.setInt('kyro_mascot_color', mascotColorValue);
      await p.setString('kyro_theme_mode', themeMode);
    } catch (_) {}

    // Safe non-fatal sync to Android home screen widgets
    try {
      await HomeWidget.saveWidgetData('agent_name', agentName.trim().isEmpty ? 'Atlas' : agentName.trim());
      await HomeWidget.saveWidgetData('theme_mode', themeMode);
      await HomeWidget.saveWidgetData('mascot_color', mascotColorValue);
      for (final name in [
        'AtlasCompactWidgetProvider',
        'AtlasBarWidgetProvider',
        'AtlasActionsWidgetProvider',
        'AtlasStatusWidgetProvider',
      ]) {
        await HomeWidget.updateWidget(androidName: name);
      }
    } catch (_) {}
  }

  static Future<List<ChatSession>> loadSessions() async {
    try {
      final p = await SharedPreferences.getInstance();
      final raw = p.getString('kyro_sessions_v2');
      if (raw == null || raw.isEmpty) return [];
      final decoded = jsonDecode(raw);
      if (decoded is List) {
        return decoded
            .whereType<Map<String, dynamic>>()
            .map(ChatSession.fromJson)
            .toList();
      }
    } catch (_) {}
    return [];
  }

  static Future<void> saveSessions(List<ChatSession> sessions) async {
    try {
      final p = await SharedPreferences.getInstance();
      final capped = sessions.take(30).map((s) => s.toJson()).toList();
      await p.setString('kyro_sessions_v2', jsonEncode(capped));
    } catch (_) {}
  }
}

class KyroApi {
  final KyroConfig config;

  KyroApi(this.config);

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (config.token.trim().isNotEmpty) 'Authorization': 'Bearer ${config.token.trim()}',
      };

  Uri _uri(String path) {
    final base = config.serverUrl.trim().replaceAll(RegExp(r'/$'), '');
    return Uri.parse('$base$path');
  }

  bool get isConfigured => config.serverUrl.trim().isNotEmpty;

  Future<Map<String, dynamic>> getOverview() async {
    if (!isConfigured) {
      return {'ok': false, 'error': 'Serveur non configuré.'};
    }
    try {
      final res = await http
          .get(_uri('/api/mobile/overview'), headers: _headers)
          .timeout(const Duration(seconds: 10));
      final data = _decode(res);
      if (data['ok'] == true) {
        try {
          final cpuPct = (data['cpu_percent'] is num) ? (data['cpu_percent'] as num).round() : 0;
          final ramPct = (data['ram_used_percent'] is num) ? (data['ram_used_percent'] as num).round() : 0;
          final tasksLen = (data['tasks'] is List) ? (data['tasks'] as List).length : 0;
          final host = (data['hostname'] ?? 'atlas').toString();
          await HomeWidget.saveWidgetData('agent_name', config.agentName);
          await HomeWidget.saveWidgetData('server_status', 'En ligne');
          await HomeWidget.saveWidgetData('server_sub', '$host · CPU $cpuPct% · RAM $ramPct%');
          await HomeWidget.saveWidgetData('cpu', 'CPU $cpuPct%');
          await HomeWidget.saveWidgetData('ram', 'RAM $ramPct%');
          await HomeWidget.saveWidgetData('tasks_count', '$tasksLen tâches');
          for (final w in [
            'AtlasCompactWidgetProvider',
            'AtlasBarWidgetProvider',
            'AtlasActionsWidgetProvider',
            'AtlasStatusWidgetProvider',
          ]) {
            await HomeWidget.updateWidget(androidName: w);
          }
        } catch (_) {}
      }
      return data;
    } catch (e) {
      return {'ok': false, 'error': e.toString()};
    }
  }

  Future<List<ModelInfo>> getModels() async {
    if (!isConfigured) return kDefaultModels;
    try {
      final res = await http
          .get(_uri('/api/mobile/models'), headers: _headers)
          .timeout(const Duration(seconds: 6));
      final data = _decode(res);
      if (data['ok'] == true && data['models'] is List) {
        final list = (data['models'] as List)
            .whereType<Map<String, dynamic>>()
            .map((m) => ModelInfo(
                  id: (m['id'] ?? '').toString(),
                  label: (m['label'] ?? m['id'] ?? '').toString(),
                  subtitle: (m['subtitle'] ?? '').toString(),
                ))
            .where((m) => m.id.isNotEmpty)
            .toList();
        if (list.isNotEmpty) return list;
      }
    } catch (_) {}
    return kDefaultModels;
  }

  Future<Map<String, dynamic>> sendMessage(
    String message, {
    List<ChatAttachment> attachments = const [],
    String? model,
  }) async {
    if (!isConfigured) {
      return {
        'ok': false,
        'error': 'Configure l\'URL Tailscale et le token dans Paramètres.',
      };
    }
    try {
      final payload = <String, dynamic>{
        'message': message,
        'model': model ?? config.model,
        'send_telegram': config.forwardTelegram,
        'timeout': 180,
        if (attachments.isNotEmpty)
          'attachments': attachments.map((a) => a.toApiJson()).toList(),
      };
      final res = await http
          .post(
            _uri('/api/mobile/chat'),
            headers: _headers,
            body: jsonEncode(payload),
          )
          .timeout(const Duration(seconds: 190));
      return _decode(res);
    } catch (e) {
      return {'ok': false, 'error': 'Connexion impossible : $e'};
    }
  }

  Future<List<dynamic>> getPendingApprovals() async {
    if (!isConfigured) return const [];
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
              'name': payload.length > 36 ? payload.substring(0, 36) : payload,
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

  Uri wsVoiceUri() {
    var base = config.serverUrl.trim();
    while (base.endsWith('/')) {
      base = base.substring(0, base.length - 1);
    }
    if (base.startsWith('https://')) {
      base = 'wss://${base.substring(8)}';
    } else if (base.startsWith('http://')) {
      base = 'ws://${base.substring(7)}';
    } else if (!base.startsWith('ws://') && !base.startsWith('wss://')) {
      base = 'wss://$base';
    }
    final tok = Uri.encodeQueryComponent(config.token.trim());
    return Uri.parse('$base/ws/voice?token=$tok');
  }

  Future<String?> startVoiceCall({required String model}) async {
    try {
      final res = await http
          .post(
            _uri('/api/voice/call/start'),
            headers: _headers,
            body: jsonEncode({
              'agent_name': config.agentName,
              'model': model,
              'voice': config.voiceId,
              'rate': config.voiceRate,
              'source': 'android_mobile',
            }),
          )
          .timeout(const Duration(seconds: 12));
      final data = _decode(res);
      return data['ok'] == true ? data['call_id']?.toString() : null;
    } catch (_) {
      return null;
    }
  }

  Future<Map<String, dynamic>> sendVoiceTurn({
    required String? callId,
    required String text,
    required String model,
  }) async {
    try {
      final res = await http
          .post(
            _uri('/api/voice/turn'),
            headers: _headers,
            body: jsonEncode({
              'call_id': callId,
              'text': text,
              'model': model,
              'voice': config.voiceId,
              'rate': config.voiceRate,
              'language': config.language,
              'return_audio': true,
              'source': 'android_mobile',
            }),
          )
          .timeout(const Duration(seconds: 120));
      return _decode(res);
    } catch (e) {
      return {'ok': false, 'error': e.toString()};
    }
  }

  Future<List<Map<String, String>>> fetchVoices() async {
    try {
      final res = await http
          .get(_uri('/api/voice/voices'), headers: _headers)
          .timeout(const Duration(seconds: 10));
      final data = _decode(res);
      final raw = data['voices'];
      if (raw is List) {
        return raw
            .whereType<Map>()
            .map((m) => {
                  'id': (m['id'] ?? '').toString(),
                  'label': (m['label'] ?? m['id'] ?? '').toString(),
                  'desc': (m['desc'] ?? '').toString(),
                })
            .where((m) => m['id']!.isNotEmpty)
            .toList();
      }
    } catch (_) {}
    return const [
      {'id': 'fr-FR-RemyMultilingualNeural', 'label': 'Rémy (FR/EN)', 'desc': 'Multilingue très naturel'},
      {'id': 'fr-FR-VivienneMultilingualNeural', 'label': 'Vivienne (FR/EN)', 'desc': 'Multilingue expressive'},
      {'id': 'fr-FR-HenriNeural', 'label': 'Henri (FR)', 'desc': 'Naturel, clair et posé'},
      {'id': 'fr-FR-DeniseNeural', 'label': 'Denise (FR)', 'desc': 'Chaleureuse et fluide'},
      {'id': 'fr-FR-EloiseNeural', 'label': 'Éloïse (FR)', 'desc': 'Jeune et dynamique'},
      {'id': 'en-US-AndrewMultilingualNeural', 'label': 'Andrew (EN/FR)', 'desc': 'Warm multilingual'},
      {'id': 'en-US-AvaMultilingualNeural', 'label': 'Ava (EN/FR)', 'desc': 'Crisp multilingual'},
      {'id': 'en-US-BrianMultilingualNeural', 'label': 'Brian (EN/FR)', 'desc': 'Natural conversational'},
      {'id': 'en-US-EmmaMultilingualNeural', 'label': 'Emma (EN/FR)', 'desc': 'Expressive & smooth'},
    ];
  }

  Future<String> previewVoice(String voiceId, {String text = 'Salut ! Je suis prêt, tu peux me parler.'}) async {
    try {
      final res = await http
          .post(
            _uri('/api/voice/preview'),
            headers: _headers,
            body: jsonEncode({'voice': voiceId, 'rate': config.voiceRate, 'text': text}),
          )
          .timeout(const Duration(seconds: 15));
      final data = _decode(res);
      return data['ok'] == true ? (data['audio_b64'] ?? '').toString() : '';
    } catch (_) {
      return '';
    }
  }

  Future<Map<String, dynamic>> endVoiceCall(String? callId, {bool sendTelegram = true}) async {
    if (callId == null || callId.isEmpty) {
      return {'ok': true, 'turns_count': 0};
    }
    try {
      final res = await http
          .post(
            _uri('/api/voice/call/end'),
            headers: _headers,
            body: jsonEncode({
              'call_id': callId,
              'send_telegram': sendTelegram,
            }),
          )
          .timeout(const Duration(seconds: 75));
      return _decode(res);
    } catch (e) {
      return {'ok': false, 'error': e.toString()};
    }
  }

  Map<String, dynamic> _decode(http.Response res) {
    try {
      final body = jsonDecode(utf8.decode(res.bodyBytes));
      if (body is Map<String, dynamic>) {
        if (res.statusCode >= 400) {
          body['ok'] = false;
          body['error'] ??= body['detail'] ?? 'HTTP ${res.statusCode}';
        }
        return body;
      }
      return {'ok': res.statusCode < 400};
    } catch (_) {
      return {'ok': false, 'error': 'HTTP ${res.statusCode}'};
    }
  }
}
