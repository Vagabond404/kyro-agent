import 'package:flutter/material.dart';
import 'screens/activity_screen.dart';
import 'screens/assistant_screen.dart';
import 'screens/settings_screen.dart';
import 'services/kyro_api.dart';
import 'theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const KyroApp());
}

class KyroApp extends StatefulWidget {
  const KyroApp({super.key});

  @override
  State<KyroApp> createState() => _KyroAppState();
}

class _KyroAppState extends State<KyroApp> {
  int _tab = 0;
  KyroConfig _config = const KyroConfig();
  Map<String, dynamic>? _overview;
  List<dynamic> _approvals = const [];
  bool _connected = false;

  KyroApi get _api => KyroApi(_config);

  @override
  void initState() {
    super.initState();
    _init();
  }

  Future<void> _init() async {
    final cfg = await KyroConfig.load();
    if (!mounted) return;
    setState(() => _config = cfg);
    await _refresh();
  }

  Future<void> _refresh() async {
    final res = await _api.getOverview();
    final apps = await _api.getPendingApprovals();
    if (!mounted) return;
    setState(() {
      _connected = res['ok'] == true;
      _overview = _connected ? res : null;
      _approvals = apps;
    });
  }

  Future<void> _saveConfig(KyroConfig next) async {
    await next.save();
    if (!mounted) return;
    setState(() => _config = next);
    await _refresh();
  }

  @override
  Widget build(BuildContext context) {
    final primary = Color(_config.mascotColorValue);
    final agyVer = (_overview?['agy']?['version'] ?? '—').toString();
    final pcs = (_overview?['pcs'] as List?) ?? const [];

    return MaterialApp(
      title: 'KYRO',
      debugShowCheckedModeBanner: false,
      theme: KyroTokens.lightTheme(primary: primary),
      darkTheme: KyroTokens.darkTheme(primary: primary),
      themeMode: _config.resolvedThemeMode,
      home: Builder(
        builder: (ctx) => Scaffold(
          appBar: AppBar(
            title: Row(
              children: [
                Container(
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(
                    color: _connected ? KyroTokens.blueLight : KyroTokens.amber,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 10),
                const Text('KYRO'),
              ],
            ),
            actions: [
              Padding(
                padding: const EdgeInsets.only(right: 16),
                child: Center(
                  child: Text(
                    _connected ? 'agy $agyVer' : 'Offline',
                    style: TextStyle(color: Theme.of(ctx).hintColor, fontSize: 12),
                  ),
                ),
              ),
            ],
            bottom: const PreferredSize(
              preferredSize: Size.fromHeight(1),
              child: Divider(height: 1),
            ),
          ),
          body: IndexedStack(
            index: _tab,
            children: [
              AssistantScreen(
                api: _api,
                connected: _connected,
                agyVersion: agyVer,
                approvals: _approvals,
                onRefresh: _refresh,
              ),
              ActivityScreen(
                api: _api,
                overview: _overview,
                approvals: _approvals,
                onRefresh: _refresh,
              ),
              SettingsScreen(
                config: _config,
                pcs: pcs,
                onSave: _saveConfig,
              ),
            ],
          ),
          bottomNavigationBar: Container(
            decoration: BoxDecoration(
              border: Border(top: BorderSide(color: Theme.of(ctx).dividerColor)),
            ),
            child: NavigationBar(
              selectedIndex: _tab,
              onDestinationSelected: (i) {
                setState(() => _tab = i);
                _refresh();
              },
              destinations: [
                const NavigationDestination(icon: Icon(Icons.chat_bubble_outline_rounded), label: 'Assistant'),
                NavigationDestination(
                  icon: Badge(
                    isLabelVisible: _approvals.isNotEmpty,
                    label: Text('${_approvals.length}'),
                    child: const Icon(Icons.layers_outlined),
                  ),
                  label: 'Activity',
                ),
                const NavigationDestination(icon: Icon(Icons.tune_rounded), label: 'Devices'),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
