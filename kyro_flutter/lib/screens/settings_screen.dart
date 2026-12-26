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
    'Émeraude': 0xFF10B981,
    'Ambre': 0xFFF59E0B,
    'Rose': 0xFFEC4899,
    'Violet': 0xFF7C3AED,
    'Graphite': 0xFF334155,
  };

  static const _voiceOptions = <Map<String, String>>[
    {'id': 'fr-FR-RemyMultilingualNeural', 'label': 'Rémy (FR/EN)'},
    {'id': 'fr-FR-HenriNeural', 'label': 'Henri (FR)'},
    {'id': 'fr-FR-DeniseNeural', 'label': 'Denise (FR)'},
    {'id': 'fr-FR-VivienneMultilingualNeural', 'label': 'Vivienne (FR/EN)'},
    {'id': 'fr-FR-EloiseNeural', 'label': 'Éloïse (FR)'},
    {'id': 'en-US-AndrewMultilingualNeural', 'label': 'Andrew (EN/FR)'},
    {'id': 'en-US-AvaMultilingualNeural', 'label': 'Ava (EN/FR)'},
    {'id': 'en-US-BrianMultilingualNeural', 'label': 'Brian (EN/FR)'},
    {'id': 'en-US-EmmaMultilingualNeural', 'label': 'Emma (EN/FR)'},
    {'id': 'en-GB-RyanNeural', 'label': 'Ryan (EN-GB)'},
  ];

  late final TextEditingController _urlCtrl;
  late final TextEditingController _tokCtrl;
  late final TextEditingController _nameCtrl;
  late String _model;
  late String _lang;
  late String _voiceId;
  late String _voiceRate;
  late double _speakerVolume;
  late String _voiceMode;
  late bool _wakeWord;
  late bool _wakeChime;
  late bool _haptic;
  late int _overlayAutoCloseSec;
  late double _overlayBlurSigma;
  late String _mascotSize;
  late bool _showActivityPill;
  late bool _phoneActionToast;
  late bool _sendCallSummaryTg;
  late int _proTimeoutSec;
  late String _laneMode;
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
    final c = widget.config;
    _urlCtrl = TextEditingController(text: c.serverUrl);
    _tokCtrl = TextEditingController(text: c.token);
    _nameCtrl = TextEditingController(text: c.agentName);
    _model = c.model;
    _lang = c.language;
    _voiceId = _voiceOptions.any((v) => v['id'] == c.voiceId)
        ? c.voiceId
        : 'fr-FR-RemyMultilingualNeural';
    _voiceRate = c.voiceRate;
    _speakerVolume = c.speakerVolume;
    _voiceMode = c.voiceMode;
    _wakeWord = c.wakeWordEnabled;
    _wakeChime = c.wakeChimeEnabled;
    _haptic = c.hapticEnabled;
    _overlayAutoCloseSec = c.overlayAutoCloseSec;
    _overlayBlurSigma = c.overlayBlurSigma;
    _mascotSize = c.mascotSize;
    _showActivityPill = c.showActivityPill;
    _phoneActionToast = c.phoneActionToast;
    _sendCallSummaryTg = c.sendCallSummaryTg;
    _proTimeoutSec = c.proTimeoutSec;
    _laneMode = c.laneMode;
    _tts = c.ttsEnabled;
    _forwardTg = c.forwardTelegram;
    _mascotColor = c.mascotColorValue;
    _themeMode = c.themeMode;
    _refreshSystemStatus();
  }

  Future<void> _refreshSystemStatus() async {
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
        speakerVolume: _speakerVolume,
        voiceMode: _voiceMode,
        wakeWordEnabled: _wakeWord,
        wakeChimeEnabled: _wakeChime,
        hapticEnabled: _haptic,
        overlayAutoCloseSec: _overlayAutoCloseSec,
        overlayBlurSigma: _overlayBlurSigma,
        mascotSize: _mascotSize,
        showActivityPill: _showActivityPill,
        phoneActionToast: _phoneActionToast,
        sendCallSummaryTg: _sendCallSummaryTg,
        proTimeoutSec: _proTimeoutSec,
        laneMode: _laneMode,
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

  Future<void> _resetDefaults() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Réinitialiser ?'),
        content: const Text(
          'Les réglages visuels, vocaux et techniques reviendront par défaut. Ton URL Tailscale et ton token seront conservés.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Annuler')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Réinitialiser')),
        ],
      ),
    );
    if (confirmed != true) return;
    setState(() {
      _nameCtrl.text = 'Atlas';
      _lang = 'fr_FR';
      _voiceId = 'fr-FR-RemyMultilingualNeural';
      _voiceRate = '+10%';
      _speakerVolume = 1.0;
      _voiceMode = 'ptt';
      _wakeChime = true;
      _haptic = true;
      _overlayAutoCloseSec = 20;
      _overlayBlurSigma = 14.0;
      _mascotSize = 'normal';
      _showActivityPill = true;
      _phoneActionToast = true;
      _sendCallSummaryTg = true;
      _proTimeoutSec = 180;
      _laneMode = 'smart';
      _tts = false;
      _forwardTg = false;
      _mascotColor = 0xFF2563EB;
      _themeMode = 'light';
    });
    await _save();
  }

  Widget _sectionHeader(String title) => Padding(
        padding: const EdgeInsets.only(top: 18, bottom: 8, left: 4),
        child: Text(
          title,
          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, letterSpacing: 0.2),
        ),
      );

  Widget _card(BuildContext context, List<Widget> children) {
    final cs = Theme.of(context).colorScheme;
    final divider = Theme.of(context).dividerColor;
    final items = <Widget>[];
    for (var i = 0; i < children.length; i++) {
      if (i > 0) items.add(const Divider(height: 1));
      items.add(children[i]);
    }
    return Container(
      decoration: BoxDecoration(
        color: cs.surface,
        border: Border.all(color: divider),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(children: items),
    );
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final activeColor = Color(_mascotColor);
    final agentDisplay = _nameCtrl.text.trim().isEmpty ? 'Atlas' : _nameCtrl.text.trim();
    final safeModel = widget.models.any((m) => m.id == _model)
        ? _model
        : (widget.models.isNotEmpty ? widget.models.first.id : 'gemini-helium-high');

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 4, 16, 28),
      children: [
        // 1. Server Connection
        _sectionHeader('Connexion serveur'),
        TextField(
          controller: _urlCtrl,
          keyboardType: TextInputType.url,
          decoration: const InputDecoration(
            labelText: 'URL Serveur (Tailscale)',
            hintText: 'https://atlas.tail25b758.ts.net:8766',
          ),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _tokCtrl,
          obscureText: true,
          decoration: const InputDecoration(
            labelText: 'Token Bearer (.kyro_server.json)',
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: 46,
          child: FilledButton.icon(
            style: FilledButton.styleFrom(
              backgroundColor: activeColor,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            ),
            onPressed: _testing ? null : () => _save(test: true),
            icon: _testing
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                  )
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

        // 2. Identity & Appearance
        _sectionHeader('Identité & apparence'),
        TextField(
          controller: _nameCtrl,
          decoration: const InputDecoration(
            labelText: 'Nom de l\'agent (aussi mot-clé vocal)',
            hintText: 'Atlas',
          ),
          onSubmitted: (_) => _save(),
          onEditingComplete: () => _save(),
        ),
        const SizedBox(height: 10),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'light', label: Text('Clair')),
            ButtonSegment(value: 'dark', label: Text('Sombre')),
            ButtonSegment(value: 'system', label: Text('Auto')),
          ],
          selected: {_themeMode},
          onSelectionChanged: (sel) {
            setState(() => _themeMode = sel.first);
            _save();
          },
        ),
        const SizedBox(height: 10),
        _card(context, [
          Padding(
            padding: const EdgeInsets.all(14),
            child: Row(
              children: [
                LosangeMascot(
                  state: MascotState.idle,
                  size: _mascotSize == 'compact' ? 46 : (_mascotSize == 'large' ? 68 : 56),
                  primaryColor: activeColor,
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Wrap(
                    spacing: 9,
                    runSpacing: 9,
                    children: _swatches.entries.map((e) {
                      final sel = e.value == _mascotColor;
                      return GestureDetector(
                        onTap: () {
                          setState(() => _mascotColor = e.value);
                          _save();
                        },
                        child: Container(
                          width: 30,
                          height: 30,
                          decoration: BoxDecoration(
                            color: Color(e.value),
                            borderRadius: BorderRadius.circular(10),
                            border: Border.all(
                              color: sel ? cs.onSurface : Colors.transparent,
                              width: 2.2,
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
          ListTile(
            title: const Text('Taille de la mascotte', style: TextStyle(fontSize: 14)),
            trailing: SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'compact', label: Text('S')),
                ButtonSegment(value: 'normal', label: Text('M')),
                ButtonSegment(value: 'large', label: Text('L')),
              ],
              selected: {_mascotSize},
              onSelectionChanged: (sel) {
                setState(() => _mascotSize = sel.first);
                _save();
              },
            ),
          ),
        ]),

        // 3. Overlay & Wake Word
        _sectionHeader('Overlay & mot-clé vocal'),
        _card(context, [
          SwitchListTile(
            title: Text('Écoute « $agentDisplay » 24/7', style: const TextStyle(fontSize: 14)),
            subtitle: Text(
              !_wakeWord
                  ? 'Désactivé · Hors-ligne (Sherpa-ONNX)'
                  : (_hasMicPerm
                      ? '🟢 Micro autorisé · Écoute active'
                      : '🟡 Permission micro requise'),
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
          SwitchListTile(
            title: const Text('Son de détection (« ding »)', style: TextStyle(fontSize: 14)),
            subtitle: const Text('Joue un bip discret à l\'ouverture de l\'overlay', style: TextStyle(fontSize: 12)),
            value: _wakeChime,
            onChanged: (v) {
              setState(() => _wakeChime = v);
              _save();
            },
          ),
          ListTile(
            title: const Text('Auto-fermeture overlay', style: TextStyle(fontSize: 14)),
            trailing: DropdownButton<int>(
              value: const [10, 20, 30, 60, 0].contains(_overlayAutoCloseSec) ? _overlayAutoCloseSec : 20,
              underline: const SizedBox.shrink(),
              items: const [
                DropdownMenuItem(value: 10, child: Text('10 s')),
                DropdownMenuItem(value: 20, child: Text('20 s')),
                DropdownMenuItem(value: 30, child: Text('30 s')),
                DropdownMenuItem(value: 60, child: Text('60 s')),
                DropdownMenuItem(value: 0, child: Text('Jamais')),
              ],
              onChanged: (v) {
                if (v != null) {
                  setState(() => _overlayAutoCloseSec = v);
                  _save();
                }
              },
            ),
          ),
          ListTile(
            title: Text('Flou de l\'overlay (${_overlayBlurSigma.round()} px)', style: const TextStyle(fontSize: 14)),
            subtitle: Slider(
              min: 4,
              max: 24,
              divisions: 5,
              value: _overlayBlurSigma.clamp(4, 24),
              onChanged: (v) => setState(() => _overlayBlurSigma = v),
              onChangeEnd: (_) => _save(),
            ),
          ),
          SwitchListTile(
            title: const Text('Vibrations haptiques', style: const TextStyle(fontSize: 14)),
            value: _haptic,
            onChanged: (v) {
              setState(() => _haptic = v);
              _save();
            },
          ),
        ]),

        // 4. Voice & Audio
        _sectionHeader('Voix & audio'),
        _card(context, [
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
          ListTile(
            title: const Text('Voix serveur neurale', style: TextStyle(fontSize: 14)),
            trailing: DropdownButton<String>(
              value: _voiceId,
              underline: const SizedBox.shrink(),
              items: _voiceOptions
                  .map((v) => DropdownMenuItem(value: v['id'], child: Text(v['label'] ?? '')))
                  .toList(),
              onChanged: (v) {
                if (v != null) {
                  setState(() => _voiceId = v);
                  _save();
                }
              },
            ),
          ),
          ListTile(
            title: const Text('Mode micro (Live)', style: TextStyle(fontSize: 14)),
            subtitle: Text(
              _voiceMode == 'ptt' ? 'Maintenir appuyé (↑ verrouiller)' : 'Détection vocale auto',
              style: const TextStyle(fontSize: 12),
            ),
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
          ListTile(
            title: Text('Vitesse vocale ($_voiceRate)', style: const TextStyle(fontSize: 14)),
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
          ListTile(
            title: Text('Volume haut-parleur (${(_speakerVolume * 100).round()}%)', style: const TextStyle(fontSize: 14)),
            subtitle: Slider(
              min: 0.5,
              max: 1.0,
              divisions: 5,
              value: _speakerVolume.clamp(0.5, 1.0),
              onChanged: (val) => setState(() => _speakerVolume = val),
              onChangeEnd: (_) => _save(),
            ),
          ),
          SwitchListTile(
            title: const Text('Lire les réponses du Chat à voix haute', style: const TextStyle(fontSize: 14)),
            value: _tts,
            onChanged: (v) {
              setState(() => _tts = v);
              _save();
            },
          ),
        ]),

        // 5. Phone Control
        _sectionHeader('Contrôle du téléphone'),
        _card(context, [
          ListTile(
            leading: Icon(
              _a11yEnabled ? Icons.verified_user_rounded : Icons.phonelink_setup_rounded,
              color: _a11yEnabled ? KyroTokens.emerald : activeColor,
            ),
            title: const Text('Contrôle des apps (Accessibilité)', style: TextStyle(fontSize: 14)),
            subtitle: Text(
              _a11yEnabled
                  ? 'Activé · Clics, saisie, défilement et navigation prêts'
                  : 'Alarmes/apps prêts · Active pour contrôler l\'intérieur des apps',
              style: const TextStyle(fontSize: 12),
            ),
            trailing: TextButton(
              onPressed: () async {
                await PhoneControl.openAccessibilitySettings();
                await Future.delayed(const Duration(seconds: 1));
                await _refreshSystemStatus();
              },
              child: Text(_a11yEnabled ? 'Gérer' : 'Activer'),
            ),
          ),
          SwitchListTile(
            title: const Text('Notification des actions téléphone', style: const TextStyle(fontSize: 14)),
            subtitle: const Text('Affiche une confirmation courte quand une app/alarme s\'ouvre', style: TextStyle(fontSize: 12)),
            value: _phoneActionToast,
            onChanged: (v) {
              setState(() => _phoneActionToast = v);
              _save();
            },
          ),
        ]),

        // 6. Advanced & Technical
        _sectionHeader('Réglages avancés & techniques'),
        _card(context, [
          SwitchListTile(
            title: const Text('Indicateur d\'activité minimaliste', style: const TextStyle(fontSize: 14)),
            subtitle: const Text('Affiche l\'étape en cours + chrono discret (ex : ● Recherche · 6s)', style: TextStyle(fontSize: 12)),
            value: _showActivityPill,
            onChanged: (v) {
              setState(() => _showActivityPill = v);
              _save();
            },
          ),
          ListTile(
            title: const Text('Modèle IA par défaut', style: TextStyle(fontSize: 14)),
            trailing: DropdownButton<String>(
              value: safeModel,
              underline: const SizedBox.shrink(),
              items: widget.models
                  .map((m) => DropdownMenuItem(value: m.id, child: Text(m.label)))
                  .toList(),
              onChanged: (v) {
                if (v != null) {
                  setState(() => _model = v);
                  _save();
                }
              },
            ),
          ),
          ListTile(
            title: const Text('Routage vocal', style: TextStyle(fontSize: 14)),
            subtitle: Text(
              _laneMode == 'smart'
                  ? 'Auto (Rapide pour discuter, Pro pour agir)'
                  : (_laneMode == 'fast' ? 'Toujours Rapide' : 'Toujours Pro (outils complets)'),
              style: const TextStyle(fontSize: 12),
            ),
            trailing: DropdownButton<String>(
              value: const ['smart', 'fast', 'pro'].contains(_laneMode) ? _laneMode : 'smart',
              underline: const SizedBox.shrink(),
              items: const [
                DropdownMenuItem(value: 'smart', child: Text('Smart')),
                DropdownMenuItem(value: 'fast', child: Text('Rapide')),
                DropdownMenuItem(value: 'pro', child: Text('Pro')),
              ],
              onChanged: (v) {
                if (v != null) {
                  setState(() => _laneMode = v);
                  _save();
                }
              },
            ),
          ),
          ListTile(
            title: const Text('Timeout tâches Pro', style: TextStyle(fontSize: 14)),
            trailing: DropdownButton<int>(
              value: const [60, 120, 180, 300].contains(_proTimeoutSec) ? _proTimeoutSec : 180,
              underline: const SizedBox.shrink(),
              items: const [
                DropdownMenuItem(value: 60, child: Text('60 s')),
                DropdownMenuItem(value: 120, child: Text('120 s')),
                DropdownMenuItem(value: 180, child: Text('180 s')),
                DropdownMenuItem(value: 300, child: Text('300 s')),
              ],
              onChanged: (v) {
                if (v != null) {
                  setState(() => _proTimeoutSec = v);
                  _save();
                }
              },
            ),
          ),
          SwitchListTile(
            title: const Text('Envoyer le bilan d\'appel sur Telegram', style: const TextStyle(fontSize: 14)),
            value: _sendCallSummaryTg,
            onChanged: (v) {
              setState(() => _sendCallSummaryTg = v);
              _save();
            },
          ),
          SwitchListTile(
            title: const Text('Transférer aussi le Chat sur Telegram', style: const TextStyle(fontSize: 14)),
            value: _forwardTg,
            onChanged: (v) {
              setState(() => _forwardTg = v);
              _save();
            },
          ),
        ]),

        // 7. Paired PCs
        _sectionHeader('PC appairés'),
        _card(context, widget.pcs.isEmpty
            ? [
                const Padding(
                  padding: EdgeInsets.all(18),
                  child: Text('Aucun PC appairé.', textAlign: TextAlign.center, style: TextStyle(fontSize: 13)),
                ),
              ]
            : [
                for (final pc in widget.pcs)
                  ListTile(
                    dense: true,
                    leading: const Icon(Icons.computer_rounded, size: 20),
                    title: Text((pc['alias'] ?? '').toString()),
                    subtitle: Text((pc['url'] ?? '').toString(), style: const TextStyle(fontSize: 12)),
                  ),
              ]),

        const SizedBox(height: 18),
        OutlinedButton.icon(
          icon: const Icon(Icons.restore_rounded, size: 18),
          label: const Text('Réinitialiser les réglages'),
          onPressed: _resetDefaults,
        ),
        const SizedBox(height: 10),
        Center(
          child: Text(
            'KYRO Android v2.2.1',
            style: TextStyle(fontSize: 11.5, color: Theme.of(context).hintColor),
          ),
        ),
      ],
    );
  }
}
