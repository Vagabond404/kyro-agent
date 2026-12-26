import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/kyro_api.dart';
import '../services/phone_control.dart';
import '../theme.dart';
import '../widgets/losange_mascot.dart';

class SettingsScreen extends StatefulWidget {
  final KyroConfig config;
  final List<ModelInfo> models;
  final List<dynamic> pcs;
  final Future<void> Function(KyroConfig next) onSave;

  const SettingsScreen({
    super.key,
    required this.config,
    required this.models,
    required this.pcs,
    required this.onSave,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  static const _swatches = <String, int>{
    'Cobalt': 0xFF2563EB,
    'Indigo': 0xFF4F46E5,
    'Teal': 0xFF0D9488,
    'Slate': 0xFF475569,
    'Violet': 0xFF7C3AED,
  };

  late final TextEditingController _urlCtrl;
  late final TextEditingController _tokCtrl;
  late final TextEditingController _nameCtrl;
  late String _model;
  late String _lang;
  late String _voiceId;
  late String _voiceRate;
  late String _voiceMode;
  late bool _wakeWord;
  late bool _tts;
  late bool _forwardTg;
  late int _mascotColor;
  late String _themeMode;
  bool _testing = false;
  String? _testStatus;
  bool _testOk = false;
  bool _a11yEnabled = false;
  bool _hasMicPerm = false;
  static const _wakeChannel = MethodChannel('com.kyro.kyro_mobile/wake_word');

  @override
  void initState() {
    super.initState();
    _urlCtrl = TextEditingController(text: widget.config.serverUrl);
    _tokCtrl = TextEditingController(text: widget.config.token);
    _nameCtrl = TextEditingController(text: widget.config.agentName);
    _model = widget.config.model;
    _lang = widget.config.language;
    _voiceId = widget.config.voiceId;
    _voiceRate = widget.config.voiceRate;
    _voiceMode = widget.config.voiceMode;
    _wakeWord = widget.config.wakeWordEnabled;
    _tts = widget.config.ttsEnabled;
    _forwardTg = widget.config.forwardTelegram;
    _mascotColor = widget.config.mascotColorValue;
    _themeMode = widget.config.themeMode;
    _refreshA11y();
  }

  Future<void> _refreshA11y() async {
    final enabled = await PhoneControl.isAccessibilityEnabled();
    bool mic = false;
    try {
      mic = (await _wakeChannel.invokeMethod<bool>('hasMicPermission')) == true;
    } catch (_) {}
    if (mounted) {
      setState(() {
        _a11yEnabled = enabled;
        _hasMicPerm = mic;
      });
    }
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    _tokCtrl.dispose();
    _nameCtrl.dispose();
    super.dispose();
  }

  KyroConfig _current() => KyroConfig(
        serverUrl: _urlCtrl.text.trim(),
        token: _tokCtrl.text.trim(),
        agentName: _nameCtrl.text.trim().isEmpty ? 'Atlas' : _nameCtrl.text.trim(),
        model: _model,
        language: _lang,
        voiceId: _voiceId,
        voiceRate: _voiceRate,
        voiceMode: _voiceMode,
        wakeWordEnabled: _wakeWord,
        ttsEnabled: _tts,
        forwardTelegram: _forwardTg,
        mascotColorValue: _mascotColor,
        themeMode: _themeMode,
      );

  Future<void> _save({bool test = false}) async {
    final next = _current();
    await widget.onSave(next);
    if (!test) return;

    setState(() {
      _testing = true;
      _testStatus = null;
    });
    final res = await KyroApi(next).getOverview();
    if (!mounted) return;
    setState(() {
      _testing = false;
      _testOk = res['ok'] == true;
      _testStatus = _testOk
          ? 'Connecté à ${res['hostname'] ?? 'atlas'} (agy ${res['agy']?['version'] ?? '?'})'
          : (res['error'] ?? 'Échec de connexion').toString();
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final divider = Theme.of(context).dividerColor;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('Connexion serveur', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 10),
        TextField(
          controller: _urlCtrl,
          keyboardType: TextInputType.url,
          decoration: const InputDecoration(
            labelText: 'URL Serveur (Tailscale)',
            hintText: 'https://atlas.tail25b758.ts.net:8766',
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _tokCtrl,
          obscureText: true,
          decoration: const InputDecoration(
            labelText: 'Token Bearer (.kyro_server.json)',
          ),
        ),
        const SizedBox(height: 12),
        SizedBox(
          height: 46,
          child: FilledButton.icon(
            style: FilledButton.styleFrom(
              backgroundColor: Color(_mascotColor),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            ),
            onPressed: _testing ? null : () => _save(test: true),
            icon: _testing
                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.check_circle_outline_rounded, size: 18),
            label: Text(_testing ? 'Test en cours...' : 'Enregistrer et tester'),
          ),
        ),
        if (_testStatus != null) ...[
          const SizedBox(height: 8),
          Text(
            _testStatus!,
            style: TextStyle(
              fontSize: 12.5,
              color: _testOk ? KyroTokens.emerald : KyroTokens.amber,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
        const SizedBox(height: 22),

        const Text('Apparence & mascotte', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 8),
        TextField(
          controller: _nameCtrl,
          decoration: const InputDecoration(
            labelText: 'Nom de l\'agent (aussi mot-clé vocal, ex: Atlas)',
            hintText: 'Atlas',
          ),
          onSubmitted: (_) => _save(),
          onEditingComplete: () => _save(),
        ),
        const SizedBox(height: 10),
        Container(
          decoration: BoxDecoration(
            color: cs.surface,
            border: Border.all(color: divider),
            borderRadius: BorderRadius.circular(16),
          ),
          child: Column(
            children: [
              SwitchListTile(
                title: Text('Écoute « ${_nameCtrl.text.trim().isEmpty ? 'Atlas' : _nameCtrl.text.trim()} » 24/7 (Sherpa-ONNX)', style: const TextStyle(fontSize: 14)),
                subtitle: Text(
                  !_wakeWord
                      ? 'Désactivé · Dis son nom pour ouvrir l\'overlay vocal'
                      : (_hasMicPerm
                          ? '🟢 Micro autorisé · Écoute active en arrière-plan'
                          : '🟡 Permission micro requise — active le bouton pour autoriser'),
                  style: const TextStyle(fontSize: 12),
                ),
                value: _wakeWord,
                onChanged: (v) async {
                  if (v) {
                    bool ok = false;
                    try {
                      ok = (await _wakeChannel.invokeMethod<bool>('requestMicPermission')) == true;
                    } catch (_) {}
                    if (mounted) {
                      setState(() {
                        _hasMicPerm = ok;
                        _wakeWord = ok;
                      });
                    }
                    if (!ok && mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Autorise le micro pour activer la détection vocale.')),
                      );
                    }
                  } else {
                    setState(() => _wakeWord = false);
                  }
                  _save();
                },
              ),
              const Divider(height: 1),
              ListTile(
                leading: Icon(
                  _a11yEnabled ? Icons.verified_user_rounded : Icons.phonelink_setup_rounded,
                  color: _a11yEnabled ? KyroTokens.emerald : Color(_mascotColor),
                ),
                title: const Text('Contrôle des apps (Accessibilité)', style: TextStyle(fontSize: 14)),
                subtitle: Text(
                  _a11yEnabled
                      ? 'Activé · Alarmes, minuteurs, apps, clics et saisie prêts'
                      : 'Alarmes/apps prêts · Active pour cliquer/écrire dans les apps',
                  style: const TextStyle(fontSize: 12),
                ),
                trailing: TextButton(
                  onPressed: () async {
                    await PhoneControl.openAccessibilitySettings();
                    await Future.delayed(const Duration(seconds: 1));
                    await _refreshA11y();
                  },
                  child: Text(_a11yEnabled ? 'Gérer' : 'Activer'),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'dark', label: Text('Sombre')),
            ButtonSegment(value: 'light', label: Text('Clair')),
            ButtonSegment(value: 'system', label: Text('Auto')),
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
            borderRadius: BorderRadius.circular(16),
          ),
          child: Row(
            children: [
              LosangeMascot(state: MascotState.idle, size: 60, primaryColor: Color(_mascotColor)),
              const SizedBox(width: 14),
              Expanded(
                child: Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  children: _swatches.entries.map((e) {
                    final sel = e.value == _mascotColor;
                    return GestureDetector(
                      onTap: () {
                        setState(() => _mascotColor = e.value);
                        _save();
                      },
                      child: Container(
                        width: 32,
                        height: 32,
                        decoration: BoxDecoration(
                          color: Color(e.value),
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(color: sel ? cs.onSurface : Colors.transparent, width: 2.2),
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

        const Text('Voix & préférences', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 8),
        Container(
          decoration: BoxDecoration(
            color: cs.surface,
            border: Border.all(color: divider),
            borderRadius: BorderRadius.circular(16),
          ),
          child: Column(
            children: [
              ListTile(
                title: const Text('Langue vocale', style: TextStyle(fontSize: 14)),
                trailing: DropdownButton<String>(
                  value: _lang,
                  underline: const SizedBox.shrink(),
                  items: const [
                    DropdownMenuItem(value: 'fr_FR', child: Text('Français')),
                    DropdownMenuItem(value: 'en_US', child: Text('English')),
                  ],
                  onChanged: (v) {
                    if (v != null) {
                      setState(() => _lang = v);
                      _save();
                    }
                  },
                ),
              ),
              const Divider(height: 1),
              ListTile(
                title: const Text('Voix serveur (Live & PC)', style: TextStyle(fontSize: 14)),
                trailing: DropdownButton<String>(
                  value: _voiceId,
                  underline: const SizedBox.shrink(),
                  items: const [
                    DropdownMenuItem(value: 'fr-FR-RemyMultilingualNeural', child: Text('Rémy (FR/EN)')),
                    DropdownMenuItem(value: 'fr-FR-HenriNeural', child: Text('Henri (FR)')),
                    DropdownMenuItem(value: 'fr-FR-DeniseNeural', child: Text('Denise (FR)')),
                    DropdownMenuItem(value: 'fr-FR-VivienneMultilingualNeural', child: Text('Vivienne (FR/EN)')),
                    DropdownMenuItem(value: 'fr-FR-EloiseNeural', child: Text('Éloïse (FR)')),
                    DropdownMenuItem(value: 'en-US-AndrewMultilingualNeural', child: Text('Andrew (EN/FR)')),
                    DropdownMenuItem(value: 'en-US-AvaMultilingualNeural', child: Text('Ava (EN/FR)')),
                  ],
                  onChanged: (v) {
                    if (v != null) {
                      setState(() => _voiceId = v);
                      _save();
                    }
                  },
                ),
              ),
              const Divider(height: 1),
              ListTile(
                title: const Text('Mode micro (Live)', style: TextStyle(fontSize: 14)),
                subtitle: Text(_voiceMode == 'ptt' ? 'Maintenir appuyé pour parler' : 'Détection vocale auto', style: const TextStyle(fontSize: 12)),
                trailing: SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(value: 'auto', label: Text('Auto')),
                    ButtonSegment(value: 'ptt', label: Text('PTT')),
                  ],
                  selected: {_voiceMode},
                  onSelectionChanged: (sel) {
                    setState(() => _voiceMode = sel.first);
                    _save();
                  },
                ),
              ),
              const Divider(height: 1),
              ListTile(
                title: Text('Vitesse vocale (${_voiceRate})', style: const TextStyle(fontSize: 14)),
                subtitle: Slider(
                  min: -15,
                  max: 35,
                  divisions: 10,
                  value: (double.tryParse(_voiceRate.replaceAll('%', '').replaceAll('+', '')) ?? 10).clamp(-15, 35),
                  onChanged: (val) {
                    final iv = val.round();
                    setState(() => _voiceRate = iv >= 0 ? '+$iv%' : '$iv%');
                  },
                  onChangeEnd: (_) => _save(),
                ),
              ),
              const Divider(height: 1),
              SwitchListTile(
                title: const Text('Lire les réponses à voix haute', style: TextStyle(fontSize: 14)),
                value: _tts,
                onChanged: (v) {
                  setState(() => _tts = v);
                  _save();
                },
              ),
              const Divider(height: 1),
              SwitchListTile(
                title: const Text('Transférer aussi sur Telegram', style: TextStyle(fontSize: 14)),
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

        const Text('PC appairés', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
        const SizedBox(height: 8),
        Container(
          decoration: BoxDecoration(
            color: cs.surface,
            border: Border.all(color: divider),
            borderRadius: BorderRadius.circular(16),
          ),
          child: widget.pcs.isEmpty
              ? const Padding(
                  padding: EdgeInsets.all(18),
                  child: Text('Aucun PC appairé.', textAlign: TextAlign.center, style: TextStyle(fontSize: 13)),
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
        const SizedBox(height: 24),
      ],
    );
  }
}
