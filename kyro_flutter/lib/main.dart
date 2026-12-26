import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'screens/activity_screen.dart';
import 'screens/chat_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/voice_call_screen.dart';
import 'services/kyro_api.dart';
import 'theme.dart';
import 'widgets/losange_mascot.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  FlutterError.onError = (details) {
    FlutterError.presentError(details);
  };
  runZonedGuarded(
    () => runApp(const KyroApp()),
    (error, stack) {
      debugPrint('KYRO Uncaught error: $error\n$stack');
    },
  );
}

enum _AppPage { chat, activity, settings }

class KyroApp extends StatefulWidget {
  const KyroApp({super.key});

  @override
  State<KyroApp> createState() => _KyroAppState();
}

class _KyroAppState extends State<KyroApp> {
  static const _wakeChannel = MethodChannel('com.kyro.kyro_mobile/wake_word');
  final _scaffoldKey = GlobalKey<ScaffoldState>();
  final _navKey = GlobalKey<NavigatorState>();
  bool _voiceScreenOpen = false;

  _AppPage _page = _AppPage.chat;
  KyroConfig _config = const KyroConfig();
  List<ModelInfo> _models = kDefaultModels;
  Map<String, dynamic>? _overview;
  List<dynamic> _approvals = const [];
  bool _connected = false;

  List<ChatSession> _sessions = [];
  late ChatSession _activeSession;

  KyroApi get _api => KyroApi(_config);

  @override
  void initState() {
    super.initState();
    _activeSession = _makeNewSession();
    _sessions = [_activeSession];
    _wakeChannel.setMethodCallHandler((call) async {
      if (call.method == 'onWakeWordDetected') {
        _openVoiceCallFromWake();
      }
    });
    _boot();
  }

  Future<void> _syncWakeWordService(KyroConfig cfg) async {
    try {
      if (cfg.wakeWordEnabled) {
        await _wakeChannel.invokeMethod('start', {'keyword': cfg.agentName});
      } else {
        await _wakeChannel.invokeMethod('stop');
      }
    } catch (_) {}
  }

  void _openVoiceCallFromWake() {
    if (_voiceScreenOpen || !_api.isConfigured) return;
    final nav = _navKey.currentState;
    if (nav == null) return;
    _voiceScreenOpen = true;
    nav
        .push(PageRouteBuilder(
          opaque: false,
          barrierColor: Colors.transparent,
          transitionDuration: const Duration(milliseconds: 220),
          pageBuilder: (_, __, ___) => VoiceCallScreen(
            api: _api,
            model: _config.model,
            overlayMode: true,
            onTurnComplete: (userText, assistantText) {
              final now = DateTime.now();
              setState(() {
                _activeSession.messages.add(ChatMessage(
                  id: 'u_${now.microsecondsSinceEpoch}',
                  text: userText,
                  isUser: true,
                  createdAt: now,
                ));
                _activeSession.messages.add(ChatMessage(
                  id: 'a_${now.microsecondsSinceEpoch + 1}',
                  text: assistantText,
                  isUser: false,
                  createdAt: now,
                ));
              });
              _persistSessions();
            },
          ),
          transitionsBuilder: (_, anim, __, child) => FadeTransition(opacity: anim, child: child),
        ))
        .whenComplete(() => _voiceScreenOpen = false);
  }

  ChatSession _makeNewSession() => ChatSession(
        id: 's_${DateTime.now().millisecondsSinceEpoch}',
        title: 'Nouvelle discussion',
        updatedAt: DateTime.now(),
      );

  Future<void> _boot() async {
    final cfg = await KyroConfig.load();
    final savedSessions = await KyroConfig.loadSessions();
    if (!mounted) return;
    setState(() {
      _config = cfg;
      if (savedSessions.isNotEmpty) {
        _sessions = savedSessions;
        _activeSession = savedSessions.first;
      }
    });
    await _syncWakeWordService(cfg);
    await _refresh();
    try {
      final pending = await _wakeChannel.invokeMethod<bool>('consumePendingWake');
      if (pending == true && mounted) {
        _openVoiceCallFromWake();
      }
    } catch (_) {}
  }

  Future<void> _refresh() async {
    if (!_api.isConfigured) {
      if (mounted) setState(() => _connected = false);
      return;
    }
    final res = await _api.getOverview();
    final apps = await _api.getPendingApprovals();
    final models = await _api.getModels();
    if (!mounted) return;
    setState(() {
      _connected = res['ok'] == true;
      _overview = _connected ? res : null;
      _approvals = apps;
      _models = models;
    });
  }

  Future<void> _saveConfig(KyroConfig next) async {
    await next.save();
    if (!mounted) return;
    setState(() => _config = next);
    await _syncWakeWordService(next);
    await _refresh();
  }

  void _newChat() {
    setState(() {
      final fresh = _makeNewSession();
      _sessions.insert(0, fresh);
      _activeSession = fresh;
      _page = _AppPage.chat;
    });
    _persistSessions();
  }

  void _persistSessions() {
    final nonEmpty = _sessions.where((s) => s.messages.isNotEmpty || s.id == _activeSession.id).toList();
    KyroConfig.saveSessions(nonEmpty);
  }

  String get _currentModelLabel {
    final match = _models.where((m) => m.id == _config.model);
    return match.isNotEmpty ? match.first.label : 'Gemini Helium';
  }

  void _pickModel(BuildContext ctx) {
    showModalBottomSheet(
      context: ctx,
      builder: (sheetCtx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 38,
                  height: 4,
                  margin: const EdgeInsets.only(bottom: 14),
                  decoration: BoxDecoration(
                    color: Theme.of(sheetCtx).dividerColor,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const Padding(
                padding: EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                child: Text('Choisir un modèle', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
              ),
              const SizedBox(height: 4),
              ..._models.map((m) {
                final selected = m.id == _config.model;
                return ListTile(
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                  title: Text(m.label, style: TextStyle(fontWeight: selected ? FontWeight.w700 : FontWeight.w500)),
                  subtitle: Text(m.subtitle, style: const TextStyle(fontSize: 12)),
                  trailing: selected ? Icon(Icons.check_circle_rounded, color: Color(_config.mascotColorValue)) : null,
                  onTap: () {
                    Navigator.pop(sheetCtx);
                    _saveConfig(_config.copyWith(model: m.id));
                  },
                );
              }),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final primary = Color(_config.mascotColorValue);
    final pcs = (_overview?['pcs'] as List?) ?? const [];

    return MaterialApp(
      title: 'KYRO',
      debugShowCheckedModeBanner: false,
      theme: KyroTokens.lightTheme(primary: primary),
      darkTheme: KyroTokens.darkTheme(primary: primary),
      navigatorKey: _navKey,
      themeMode: _config.resolvedThemeMode,
      home: Builder(
        builder: (ctx) {
          final cs = Theme.of(ctx).colorScheme;
          return Scaffold(
            key: _scaffoldKey,
            appBar: AppBar(
              leading: IconButton(
                icon: const Icon(Icons.menu_rounded),
                onPressed: () => _scaffoldKey.currentState?.openDrawer(),
              ),
              title: _page == _AppPage.chat
                  ? InkWell(
                      borderRadius: BorderRadius.circular(20),
                      onTap: () => _pickModel(ctx),
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                        decoration: BoxDecoration(
                          color: cs.surface,
                          borderRadius: BorderRadius.circular(20),
                          border: Border.all(color: Theme.of(ctx).dividerColor),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Container(
                              width: 7,
                              height: 7,
                              decoration: BoxDecoration(
                                color: _connected ? KyroTokens.emerald : KyroTokens.amber,
                                shape: BoxShape.circle,
                              ),
                            ),
                            const SizedBox(width: 7),
                            Text(
                              _currentModelLabel,
                              style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: cs.onSurface),
                            ),
                            const SizedBox(width: 2),
                            Icon(Icons.keyboard_arrow_down_rounded, size: 18, color: Theme.of(ctx).hintColor),
                          ],
                        ),
                      ),
                    )
                  : Text(_page == _AppPage.activity ? 'Serveur & tâches' : 'Paramètres'),
              actions: [
                if (_page == _AppPage.chat)
                  IconButton(
                    icon: const Icon(Icons.edit_square, size: 20),
                    tooltip: 'Nouvelle discussion',
                    onPressed: _newChat,
                  )
                else
                  IconButton(
                    icon: const Icon(Icons.refresh_rounded, size: 20),
                    onPressed: _refresh,
                  ),
              ],
            ),
            drawer: Drawer(
              child: SafeArea(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Padding(
                      padding: const EdgeInsets.fromLTRB(18, 16, 18, 12),
                      child: Row(
                        children: [
                          LosangeMascot(state: MascotState.idle, size: 38, primaryColor: primary),
                          const SizedBox(width: 10),
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text('KYRO', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700, letterSpacing: 0.4)),
                              Text(
                                _connected ? 'atlas · en ligne' : 'hors ligne',
                                style: TextStyle(
                                  fontSize: 12,
                                  color: _connected ? KyroTokens.emerald : Theme.of(ctx).hintColor,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                      child: FilledButton.icon(
                        style: FilledButton.styleFrom(
                          backgroundColor: primary,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                          padding: const EdgeInsets.symmetric(vertical: 12),
                        ),
                        onPressed: () {
                          Navigator.pop(ctx);
                          _newChat();
                        },
                        icon: const Icon(Icons.add_rounded, size: 18),
                        label: const Text('Nouvelle discussion'),
                      ),
                    ),
                    const SizedBox(height: 8),
                    ListTile(
                      leading: const Icon(Icons.chat_bubble_outline_rounded, size: 20),
                      title: const Text('Chat', style: TextStyle(fontSize: 14)),
                      selected: _page == _AppPage.chat,
                      onTap: () {
                        Navigator.pop(ctx);
                        setState(() => _page = _AppPage.chat);
                      },
                    ),
                    ListTile(
                      leading: Badge(
                        isLabelVisible: _approvals.isNotEmpty,
                        label: Text('${_approvals.length}'),
                        child: const Icon(Icons.dns_outlined, size: 20),
                      ),
                      title: const Text('Serveur & tâches', style: TextStyle(fontSize: 14)),
                      selected: _page == _AppPage.activity,
                      onTap: () {
                        Navigator.pop(ctx);
                        setState(() => _page = _AppPage.activity);
                        _refresh();
                      },
                    ),
                    ListTile(
                      leading: const Icon(Icons.settings_outlined, size: 20),
                      title: const Text('Paramètres', style: TextStyle(fontSize: 14)),
                      selected: _page == _AppPage.settings,
                      onTap: () {
                        Navigator.pop(ctx);
                        setState(() => _page = _AppPage.settings);
                      },
                    ),
                    const Divider(height: 20),
                    Padding(
                      padding: const EdgeInsets.fromLTRB(18, 0, 18, 6),
                      child: Text(
                        'Historique',
                        style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Theme.of(ctx).hintColor),
                      ),
                    ),
                    Expanded(
                      child: ListView.builder(
                        padding: const EdgeInsets.symmetric(horizontal: 8),
                        itemCount: _sessions.length,
                        itemBuilder: (_, i) {
                          final s = _sessions[i];
                          final active = s.id == _activeSession.id && _page == _AppPage.chat;
                          return ListTile(
                            dense: true,
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                            selected: active,
                            title: Text(
                              s.title,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 13.5),
                            ),
                            onTap: () {
                              Navigator.pop(ctx);
                              setState(() {
                                _activeSession = s;
                                _page = _AppPage.chat;
                              });
                            },
                            trailing: _sessions.length > 1
                                ? IconButton(
                                    icon: const Icon(Icons.delete_outline_rounded, size: 17),
                                    onPressed: () {
                                      setState(() {
                                        _sessions.removeAt(i);
                                        if (_activeSession.id == s.id) {
                                          _activeSession = _sessions.first;
                                        }
                                      });
                                      _persistSessions();
                                    },
                                  )
                                : null,
                          );
                        },
                      ),
                    ),
                  ],
                ),
              ),
            ),
            body: switch (_page) {
              _AppPage.chat => ChatScreen(
                  api: _api,
                  connected: _connected,
                  model: _config.model,
                  session: _activeSession,
                  approvals: _approvals,
                  onSessionChanged: _persistSessions,
                  onRefresh: _refresh,
                  onOpenSettings: () => setState(() => _page = _AppPage.settings),
                ),
              _AppPage.activity => ActivityScreen(
                  api: _api,
                  overview: _overview,
                  approvals: _approvals,
                  onRefresh: _refresh,
                ),
              _AppPage.settings => SettingsScreen(
                  config: _config,
                  models: _models,
                  pcs: pcs,
                  onSave: _saveConfig,
                ),
            },
          );
        },
      ),
    );
  }
}
