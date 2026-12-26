import 'package:flutter/material.dart';
import '../services/kyro_api.dart';
import '../widgets/losange_mascot.dart';

class SettingsScreen extends StatefulWidget {
  final KyroConfig config;
  final List<dynamic> pcs;
  final ValueChanged<KyroConfig> onSave;

  const SettingsScreen({
    super.key,
    required this.config,
    required this.pcs,
    required this.onSave,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  static const _swatches = <String, int>{
    'Cobalt': 0xFF2563EB,
    'Slate': 0xFF475569,
    'Teal': 0xFF0D9488,
    'Indigo': 0xFF4F46E5,
    'Graphite': 0xFF374151,
  };

  late final TextEditingController _urlCtrl;
  late final TextEditingController _tokCtrl;
  late bool _tts;
  late bool _forwardTg;
  late int _mascotColor;
  late String _themeMode;

  @override
  void initState() {
    super.initState();
    _urlCtrl = TextEditingController(text: widget.config.serverUrl);
    _tokCtrl = TextEditingController(text: widget.config.token);
    _tts = widget.config.ttsEnabled;
    _forwardTg = widget.config.forwardTelegram;
    _mascotColor = widget.config.mascotColorValue;
    _themeMode = widget.config.themeMode;
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    _tokCtrl.dispose();
    super.dispose();
  }

  void _save({bool toast = false}) {
    final next = KyroConfig(
      serverUrl: _urlCtrl.text.trim(),
      token: _tokCtrl.text.trim(),
      ttsEnabled: _tts,
      forwardTelegram: _forwardTg,
      mascotColorValue: _mascotColor,
      themeMode: _themeMode,
    );
    widget.onSave(next);
    if (toast) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Settings saved.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final divider = Theme.of(context).dividerColor;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('Server connection', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 10),
        TextField(
          controller: _urlCtrl,
          keyboardType: TextInputType.url,
          decoration: const InputDecoration(
            labelText: 'Server URL (Tailscale / LAN)',
            hintText: 'http://100.x.y.z:8766',
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _tokCtrl,
          obscureText: true,
          decoration: const InputDecoration(
            labelText: 'Bearer Token (kyro_server_api.py)',
          ),
        ),
        const SizedBox(height: 14),
        SizedBox(
          height: 44,
          child: FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: Color(_mascotColor),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            ),
            onPressed: () => _save(toast: true),
            child: const Text('Save & test'),
          ),
        ),
        const SizedBox(height: 22),

        const Text('Appearance', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 8),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'dark', label: Text('Dark')),
            ButtonSegment(value: 'light', label: Text('Light')),
            ButtonSegment(value: 'system', label: Text('System')),
          ],
          selected: {_themeMode},
          onSelectionChanged: (sel) {
            setState(() => _themeMode = sel.first);
            _save();
          },
        ),
        const SizedBox(height: 12),

        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: cs.surface,
            border: Border.all(color: divider),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Row(
            children: [
              LosangeMascot(
                state: MascotState.idle,
                size: 56,
                primaryColor: Color(_mascotColor),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: _swatches.entries.map((entry) {
                    final selected = entry.value == _mascotColor;
                    return GestureDetector(
                      onTap: () {
                        setState(() => _mascotColor = entry.value);
                        _save();
                      },
                      child: Container(
                        width: 30,
                        height: 30,
                        decoration: BoxDecoration(
                          color: Color(entry.value),
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(
                            color: selected ? cs.onSurface : Colors.transparent,
                            width: 2,
                          ),
                        ),
                      ),
                    );
                  }).toList(),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 22),

        const Text('Preferences', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 8),
        Container(
          decoration: BoxDecoration(
            color: cs.surface,
            border: Border.all(color: divider),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Column(
            children: [
              SwitchListTile(
                title: const Text('Read replies aloud', style: TextStyle(fontSize: 14)),
                value: _tts,
                onChanged: (v) {
                  setState(() => _tts = v);
                  _save();
                },
              ),
              const Divider(height: 1),
              SwitchListTile(
                title: const Text('Forward replies to Telegram', style: TextStyle(fontSize: 14)),
                value: _forwardTg,
                onChanged: (v) {
                  setState(() => _forwardTg = v);
                  _save();
                },
              ),
            ],
          ),
        ),
        const SizedBox(height: 22),

        const Text('Paired PCs', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 8),
        Container(
          decoration: BoxDecoration(
            color: cs.surface,
            border: Border.all(color: divider),
            borderRadius: BorderRadius.circular(12),
          ),
          child: widget.pcs.isEmpty
              ? const Padding(
                  padding: EdgeInsets.all(18),
                  child: Text('No paired PCs.', textAlign: TextAlign.center, style: TextStyle(fontSize: 13)),
                )
              : Column(
                  children: [
                    for (var i = 0; i < widget.pcs.length; i++) ...[
                      if (i > 0) const Divider(height: 1),
                      ListTile(
                        dense: true,
                        leading: const Icon(Icons.computer_rounded, size: 20),
                        title: Text((widget.pcs[i]['alias'] ?? '').toString()),
                        subtitle: Text((widget.pcs[i]['url'] ?? '').toString(), style: const TextStyle(fontSize: 12)),
                      ),
                    ],
                  ],
                ),
        ),
      ],
    );
  }
}
