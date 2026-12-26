import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:audioplayers/audioplayers.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:image_picker/image_picker.dart';
import 'package:speech_to_text/speech_to_text.dart';
import '../services/kyro_api.dart';
import '../services/phone_control.dart';
import '../theme.dart';
import '../widgets/losange_mascot.dart';
import 'voice_call_screen.dart';

class ChatScreen extends StatefulWidget {
  final KyroApi api;
  final bool connected;
  final String model;
  final ChatSession session;
  final List<dynamic> approvals;
  final VoidCallback onSessionChanged;
  final VoidCallback onRefresh;
  final VoidCallback onOpenSettings;

  const ChatScreen({
    super.key,
    required this.api,
    required this.connected,
    required this.model,
    required this.session,
    required this.approvals,
    required this.onSessionChanged,
    required this.onRefresh,
    required this.onOpenSettings,
  });

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final _inputCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();
  final _speech = SpeechToText();
  final _tts = FlutterTts();
  final _player = AudioPlayer();
  final _imagePicker = ImagePicker();

  final List<ChatAttachment> _pendingAttachments = [];
  bool _sending = false;
  bool _listening = false;
  String? _speakingMsgId;
  bool _hasText = false;
  int _sendElapsed = 0;
  Timer? _sendTimer;

  static const _suggestions = [
    ('🖥️ État Atlas', 'Fais-moi un résumé rapide de l\'état du serveur atlas'),
    ('📋 Tâche en fond', 'Crée une tâche de recherche en arrière-plan et envoie-moi le résultat sur Telegram'),
    ('📤 Envoi Telegram', 'Vérifie mes derniers fichiers et envoie-moi un résumé sur Telegram'),
    ('💡 Brainstorm', 'Propose-moi 3 idées créatives de vidéos courtes'),
  ];

  @override
  void initState() {
    super.initState();
    _inputCtrl.addListener(() {
      final nonEmpty = _inputCtrl.text.trim().isNotEmpty;
      if (nonEmpty != _hasText) {
        setState(() => _hasText = nonEmpty);
      }
    });
    _initTtsSafe();
  }

  Future<void> _initTtsSafe() async {
    _player.onPlayerComplete.listen((_) {
      if (mounted) setState(() => _speakingMsgId = null);
    });
    try {
      await _tts.setLanguage(widget.api.config.ttsLocale);
      _tts.setCompletionHandler(() {
        if (mounted) setState(() => _speakingMsgId = null);
      });
      _tts.setCancelHandler(() {
        if (mounted) setState(() => _speakingMsgId = null);
      });
    } catch (_) {}
  }

  @override
  void dispose() {
    _sendTimer?.cancel();
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    try {
      _speech.stop();
      _player.dispose();
      _tts.stop();
    } catch (_) {}
    super.dispose();
  }

  void _showSnack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  String _guessMime(String name) {
    final lower = name.toLowerCase();
    if (lower.endsWith('.jpg') || lower.endsWith('.jpeg')) return 'image/jpeg';
    if (lower.endsWith('.png')) return 'image/png';
    if (lower.endsWith('.webp')) return 'image/webp';
    if (lower.endsWith('.gif')) return 'image/gif';
    if (lower.endsWith('.pdf')) return 'application/pdf';
    if (lower.endsWith('.mp3')) return 'audio/mpeg';
    if (lower.endsWith('.wav')) return 'audio/wav';
    if (lower.endsWith('.ogg')) return 'audio/ogg';
    if (lower.endsWith('.mp4')) return 'video/mp4';
    if (lower.endsWith('.json')) return 'application/json';
    if (lower.endsWith('.txt') || lower.endsWith('.md')) return 'text/plain';
    return 'application/octet-stream';
  }

  Future<void> _pickImage(ImageSource source) async {
    try {
      final file = await _imagePicker.pickImage(source: source, imageQuality: 85, maxWidth: 1600);
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (bytes.length > 20 * 1024 * 1024) {
        _showSnack('Image trop lourde (max 20 Mo).');
        return;
      }
      setState(() {
        _pendingAttachments.add(ChatAttachment(
          name: file.name,
          mimeType: _guessMime(file.name),
          base64Data: base64Encode(bytes),
          localPath: file.path,
          sizeBytes: bytes.length,
        ));
      });
    } catch (e) {
      _showSnack('Impossible d\'ouvrir l\'image : $e');
    }
  }

  Future<void> _pickFile() async {
    try {
      final result = await FilePicker.platform.pickFiles(allowMultiple: true, withData: true);
      if (result == null) return;
      for (final f in result.files) {
        final bytes = f.bytes ?? (f.path != null ? await File(f.path!).readAsBytes() : null);
        if (bytes == null) continue;
        if (bytes.length > 20 * 1024 * 1024) {
          _showSnack('${f.name} dépasse 20 Mo.');
          continue;
        }
        setState(() {
          _pendingAttachments.add(ChatAttachment(
            name: f.name,
            mimeType: _guessMime(f.name),
            base64Data: base64Encode(bytes),
            localPath: f.path,
            sizeBytes: bytes.length,
          ));
        });
      }
    } catch (e) {
      _showSnack('Impossible de lire le fichier : $e');
    }
  }

  void _openAttachSheet() {
    showModalBottomSheet(
      context: context,
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 38,
                height: 4,
                margin: const EdgeInsets.only(bottom: 14),
                decoration: BoxDecoration(
                  color: Theme.of(ctx).dividerColor,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              Row(
                children: [
                  _AttachOption(
                    icon: Icons.camera_alt_rounded,
                    label: 'Caméra',
                    onTap: () {
                      Navigator.pop(ctx);
                      _pickImage(ImageSource.camera);
                    },
                  ),
                  const SizedBox(width: 12),
                  _AttachOption(
                    icon: Icons.photo_library_rounded,
                    label: 'Galerie',
                    onTap: () {
                      Navigator.pop(ctx);
                      _pickImage(ImageSource.gallery);
                    },
                  ),
                  const SizedBox(width: 12),
                  _AttachOption(
                    icon: Icons.attach_file_rounded,
                    label: 'Fichier',
                    onTap: () {
                      Navigator.pop(ctx);
                      _pickFile();
                    },
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _toggleMic() async {
    if (_listening) {
      try {
        await _speech.stop();
      } catch (_) {}
      setState(() => _listening = false);
      return;
    }
    try {
      final ready = await _speech.initialize(
        onStatus: (s) {
          if ((s == 'done' || s == 'notListening') && mounted) {
            setState(() => _listening = false);
          }
        },
        onError: (_) {
          if (mounted) {
            setState(() => _listening = false);
            _showSnack('Micro indisponible.');
          }
        },
      );
      if (!ready) {
        _showSnack('Autorise l\'accès au micro dans Android.');
        return;
      }
      setState(() => _listening = true);
      await _speech.listen(
        localeId: widget.api.config.language,
        onResult: (res) {
          if (!mounted) return;
          _inputCtrl.text = res.recognizedWords;
          _inputCtrl.selection = TextSelection.fromPosition(
            TextPosition(offset: _inputCtrl.text.length),
          );
          if (res.finalResult && res.recognizedWords.trim().isNotEmpty) {
            setState(() => _listening = false);
          }
        },
      );
    } catch (e) {
      setState(() => _listening = false);
      _showSnack('Erreur micro : $e');
    }
  }

  Future<void> _speakMessage(ChatMessage m) async {
    try {
      if (_speakingMsgId == m.id) {
        await _player.stop();
        await _tts.stop();
        setState(() => _speakingMsgId = null);
        return;
      }
      await _player.stop();
      await _tts.stop();
      setState(() => _speakingMsgId = m.id);

      // Prefer real neural voice MP3 from Atlas
      final b64 = await widget.api.previewVoice(
        widget.api.config.voiceId,
        text: m.text.length > 750 ? m.text.substring(0, 750) : m.text,
      );
      if (b64.isNotEmpty && mounted && _speakingMsgId == m.id) {
        final bytes = base64Decode(b64);
        final file = File('${Directory.systemTemp.path}/kyro_chat_${DateTime.now().microsecondsSinceEpoch}.mp3');
        await file.writeAsBytes(bytes, flush: true);
        await _player.play(DeviceFileSource(file.path));
        return;
      }

      await _tts.setLanguage(widget.api.config.ttsLocale);
      await _tts.speak(m.text);
    } catch (_) {
      if (mounted) setState(() => _speakingMsgId = null);
    }
  }

  void _openVoiceCall() {
    if (!widget.api.isConfigured) {
      _showSnack('Configure d\'abord ton serveur Tailscale dans Paramètres.');
      widget.onOpenSettings();
      return;
    }
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => VoiceCallScreen(
          api: widget.api,
          model: widget.model,
          onTurnComplete: (userText, assistantText) {
            final now = DateTime.now();
            setState(() {
              if (widget.session.messages.isEmpty) {
                widget.session.title = userText.length > 34 ? '${userText.substring(0, 34)}…' : userText;
              }
              widget.session.messages.add(ChatMessage(
                id: 'u_${now.microsecondsSinceEpoch}',
                text: userText,
                isUser: true,
                createdAt: now,
              ));
              widget.session.messages.add(ChatMessage(
                id: 'a_${now.microsecondsSinceEpoch + 1}',
                text: assistantText,
                isUser: false,
                createdAt: now,
              ));
            });
            widget.onSessionChanged();
          },
        ),
      ),
    );
  }

  Future<void> _send([String? overrideText]) async {
    if (_sending) return;
    final text = (overrideText ?? _inputCtrl.text).trim();
    final atts = List<ChatAttachment>.from(_pendingAttachments);
    if (text.isEmpty && atts.isEmpty) return;

    if (!widget.api.isConfigured) {
      _showSnack('Configure l\'URL Tailscale et le token dans Paramètres.');
      widget.onOpenSettings();
      return;
    }

    _inputCtrl.clear();
    final now = DateTime.now();
    final userMsg = ChatMessage(
      id: 'u_${now.microsecondsSinceEpoch}',
      text: text,
      isUser: true,
      createdAt: now,
      attachments: atts,
    );

    setState(() {
      _pendingAttachments.clear();
      if (widget.session.messages.isEmpty) {
        final seed = text.isNotEmpty ? text : (atts.isNotEmpty ? atts.first.name : 'Discussion');
        widget.session.title = seed.length > 36 ? '${seed.substring(0, 36)}…' : seed;
      }
      widget.session.messages.add(userMsg);
      _sending = true;
      _sendElapsed = 0;
    });
    _sendTimer?.cancel();
    _sendTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted && _sending) setState(() => _sendElapsed++);
    });
    widget.onSessionChanged();
    _scrollToEnd();

    final res = await widget.api.sendMessage(text, attachments: atts, model: widget.model);
    _sendTimer?.cancel();
    if (!mounted) return;

    final ok = res['ok'] == true;
    final replyText = ok
        ? ((res['reply'] ?? '').toString().trim().isEmpty ? 'Terminé.' : (res['reply'] ?? '').toString().trim())
        : (res['error'] ?? res['detail'] ?? 'Erreur réseau').toString();

    final assistantMsg = ChatMessage(
      id: 'a_${DateTime.now().microsecondsSinceEpoch}',
      text: replyText,
      isUser: false,
      createdAt: DateTime.now(),
      isError: !ok,
    );

    setState(() {
      widget.session.messages.add(assistantMsg);
      _sending = false;
    });
    widget.onSessionChanged();
    _scrollToEnd();

    final phoneActions = res['phone_actions'];
    if (ok && phoneActions is List && phoneActions.isNotEmpty) {
      final pr = await PhoneControl.executeActions(phoneActions);
      if (mounted && widget.api.config.phoneActionToast && pr.joinedSummary.isNotEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('📱 ${pr.joinedSummary}'),
            action: pr.needsAccessibility
                ? SnackBarAction(
                    label: 'Activer',
                    onPressed: () => PhoneControl.openAccessibilitySettings(),
                  )
                : null,
          ),
        );
      }
    }

    if (ok && widget.api.config.ttsEnabled && replyText.isNotEmpty) {
      await _speakMessage(assistantMsg);
    }
    widget.onRefresh();
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent + 120,
          duration: const Duration(milliseconds: 240),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final primary = Color(widget.api.config.mascotColorValue);
    final muted = Theme.of(context).hintColor;
    final messages = widget.session.messages;

    return Column(
      children: [
        // Offline banner
        if (!widget.api.isConfigured)
          Container(
            margin: const EdgeInsets.fromLTRB(16, 4, 16, 6),
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: KyroTokens.amber.withOpacity(0.12),
              border: Border.all(color: KyroTokens.amber.withOpacity(0.45)),
              borderRadius: BorderRadius.circular(14),
            ),
            child: Row(
              children: [
                const Icon(Icons.link_off_rounded, size: 18, color: KyroTokens.amber),
                const SizedBox(width: 10),
                const Expanded(
                  child: Text(
                    'Serveur non configuré. Ajoute ton lien Tailscale.',
                    style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w500),
                  ),
                ),
                TextButton(
                  onPressed: widget.onOpenSettings,
                  child: const Text('Configurer'),
                ),
              ],
            ),
          ),

        // Inline real-time approval banner
        if (widget.approvals.isNotEmpty)
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
            child: _ApprovalBanner(
              item: widget.approvals.first as Map<String, dynamic>,
              primary: primary,
              onDecide: (id, dec) async {
                await widget.api.decideApproval(id, dec);
                widget.onRefresh();
              },
            ),
          ),

        // Messages or empty hero
        Expanded(
          child: messages.isEmpty
              ? _EmptyHero(
                  primary: primary,
                  connected: widget.connected,
                  suggestions: _suggestions,
                  onPick: _send,
                )
              : ListView.builder(
                  controller: _scrollCtrl,
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
                  itemCount: messages.length + (_sending ? 1 : 0),
                  itemBuilder: (_, i) {
                    if (i == messages.length && _sending) {
                      final phase = _sendElapsed >= 25
                          ? 'Finalisation'
                          : (_sendElapsed >= 10
                              ? 'Exécution'
                              : (_sendElapsed >= 3 ? 'Recherche' : 'Analyse'));
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 10),
                        child: Row(
                          children: [
                            LosangeMascot(state: MascotState.thinking, size: 32, primaryColor: primary),
                            const SizedBox(width: 10),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 5),
                              decoration: BoxDecoration(
                                color: primary.withOpacity(0.10),
                                borderRadius: BorderRadius.circular(14),
                              ),
                              child: Text(
                                widget.api.config.showActivityPill && _sendElapsed > 0
                                    ? '● $phase · ${_sendElapsed}s'
                                    : '${widget.api.config.agentName} · $phase...',
                                style: TextStyle(color: primary, fontSize: 12.5, fontWeight: FontWeight.w600),
                              ),
                            ),
                          ],
                        ),
                      );
                    }
                    final m = messages[i];
                    return _MessageTile(
                      message: m,
                      primary: primary,
                      isSpeaking: _speakingMsgId == m.id,
                      onCopy: () {
                        Clipboard.setData(ClipboardData(text: m.text));
                        _showSnack('Copié.');
                      },
                      onSpeak: () => _speakMessage(m),
                    );
                  },
                ),
        ),

        // Pending attachments preview
        if (_pendingAttachments.isNotEmpty)
          SizedBox(
            height: 76,
            child: ListView.separated(
              padding: const EdgeInsets.fromLTRB(16, 6, 16, 6),
              scrollDirection: Axis.horizontal,
              itemCount: _pendingAttachments.length,
              separatorBuilder: (_, __) => const SizedBox(width: 8),
              itemBuilder: (_, i) {
                final att = _pendingAttachments[i];
                return Stack(
                  clipBehavior: Clip.none,
                  children: [
                    Container(
                      height: 60,
                      padding: att.isImage && att.localPath != null
                          ? EdgeInsets.zero
                          : const EdgeInsets.symmetric(horizontal: 12),
                      decoration: BoxDecoration(
                        color: cs.surfaceContainerHighest,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: Theme.of(context).dividerColor),
                      ),
                      child: att.isImage && att.localPath != null
                          ? ClipRRect(
                              borderRadius: BorderRadius.circular(13),
                              child: Image.file(
                                File(att.localPath!),
                                width: 60,
                                height: 60,
                                fit: BoxFit.cover,
                                errorBuilder: (_, __, ___) => const SizedBox(
                                  width: 60,
                                  child: Icon(Icons.image_outlined),
                                ),
                              ),
                            )
                          : Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Icon(Icons.insert_drive_file_rounded, size: 18, color: primary),
                                const SizedBox(width: 6),
                                ConstrainedBox(
                                  constraints: const BoxConstraints(maxWidth: 120),
                                  child: Text(
                                    att.name,
                                    overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(fontSize: 12),
                                  ),
                                ),
                              ],
                            ),
                    ),
                    Positioned(
                      right: -6,
                      top: -6,
                      child: GestureDetector(
                        onTap: () => setState(() => _pendingAttachments.removeAt(i)),
                        child: Container(
                          width: 22,
                          height: 22,
                          decoration: BoxDecoration(
                            color: cs.onSurface,
                            shape: BoxShape.circle,
                          ),
                          child: Icon(Icons.close_rounded, size: 14, color: cs.surface),
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ),

        // Floating Gemini/ChatGPT-style composer pill
        SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(12, 6, 12, 12),
            child: Container(
              padding: const EdgeInsets.fromLTRB(6, 6, 6, 6),
              decoration: BoxDecoration(
                color: cs.surface,
                borderRadius: BorderRadius.circular(28),
                border: Border.all(color: Theme.of(context).dividerColor),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withOpacity(0.18),
                    blurRadius: 18,
                    offset: const Offset(0, 6),
                  ),
                ],
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  IconButton(
                    icon: const Icon(Icons.add_rounded, size: 24),
                    tooltip: 'Joindre image ou fichier',
                    onPressed: _openAttachSheet,
                  ),
                  Expanded(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxHeight: 130),
                      child: TextField(
                        controller: _inputCtrl,
                        maxLines: null,
                        minLines: 1,
                        textInputAction: TextInputAction.send,
                        onSubmitted: (_) => _send(),
                        decoration: InputDecoration(
                          hintText: _listening ? 'Écoute en cours...' : 'Demander à KYRO...',
                          border: InputBorder.none,
                          enabledBorder: InputBorder.none,
                          focusedBorder: InputBorder.none,
                          filled: false,
                          contentPadding: const EdgeInsets.symmetric(horizontal: 6, vertical: 11),
                        ),
                      ),
                    ),
                  ),
                  IconButton(
                    icon: Icon(
                      _listening ? Icons.stop_circle_rounded : Icons.mic_none_rounded,
                      color: _listening ? KyroTokens.sky : null,
                      size: 22,
                    ),
                    tooltip: 'Dicter',
                    onPressed: _toggleMic,
                  ),
                  const SizedBox(width: 2),
                  AnimatedSwitcher(
                    duration: const Duration(milliseconds: 160),
                    child: (_hasText || _pendingAttachments.isNotEmpty)
                        ? IconButton(
                            key: const ValueKey('send'),
                            style: IconButton.styleFrom(
                              backgroundColor: primary,
                              foregroundColor: Colors.white,
                              fixedSize: const Size(42, 42),
                            ),
                            icon: _sending
                                ? const SizedBox(
                                    width: 18,
                                    height: 18,
                                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                                  )
                                : const Icon(Icons.arrow_upward_rounded, size: 20),
                            onPressed: _sending ? null : () => _send(),
                          )
                        : IconButton(
                            key: const ValueKey('call'),
                            style: IconButton.styleFrom(
                              backgroundColor: primary,
                              foregroundColor: Colors.white,
                              fixedSize: const Size(42, 42),
                            ),
                            tooltip: 'Appel vocal Live',
                            icon: const Icon(Icons.graphic_eq_rounded, size: 21),
                            onPressed: _openVoiceCall,
                          ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _EmptyHero extends StatelessWidget {
  final Color primary;
  final bool connected;
  final List<(String, String)> suggestions;
  final void Function(String prompt) onPick;

  const _EmptyHero({
    required this.primary,
    required this.connected,
    required this.suggestions,
    required this.onPick,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final muted = Theme.of(context).hintColor;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 28, 20, 16),
      child: Column(
        children: [
          LosangeMascot(
            state: connected ? MascotState.idle : MascotState.working,
            size: 108,
            primaryColor: primary,
          ),
          const SizedBox(height: 14),
          Text(
            'Bonjour !',
            style: TextStyle(
              fontSize: 26,
              fontWeight: FontWeight.w700,
              letterSpacing: -0.5,
              color: cs.onSurface,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            'Envoie un message, une image, un fichier ou lance un appel vocal.',
            textAlign: TextAlign.center,
            style: TextStyle(color: muted, fontSize: 13.5, height: 1.4),
          ),
          const SizedBox(height: 26),
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 2,
              crossAxisSpacing: 10,
              mainAxisSpacing: 10,
              childAspectRatio: 1.55,
            ),
            itemCount: suggestions.length,
            itemBuilder: (_, i) {
              final (title, prompt) = suggestions[i];
              return Material(
                color: cs.surface,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(18),
                  side: BorderSide(color: Theme.of(context).dividerColor),
                ),
                child: InkWell(
                  borderRadius: BorderRadius.circular(18),
                  onTap: () => onPick(prompt),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          title,
                          style: TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w600,
                            color: cs.onSurface,
                          ),
                        ),
                        Text(
                          prompt,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(fontSize: 11.5, color: muted, height: 1.3),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
        ],
      ),
    );
  }
}

class _MessageTile extends StatelessWidget {
  final ChatMessage message;
  final Color primary;
  final bool isSpeaking;
  final VoidCallback onCopy;
  final VoidCallback onSpeak;

  const _MessageTile({
    required this.message,
    required this.primary,
    required this.isSpeaking,
    required this.onCopy,
    required this.onSpeak,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final muted = Theme.of(context).hintColor;

    if (message.isUser) {
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: Align(
          alignment: Alignment.centerRight,
          child: Container(
            constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.80),
            padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 11),
            decoration: BoxDecoration(
              color: cs.surfaceContainerHighest,
              borderRadius: const BorderRadius.only(
                topLeft: Radius.circular(20),
                topRight: Radius.circular(20),
                bottomLeft: Radius.circular(20),
                bottomRight: Radius.circular(6),
              ),
              border: Border.all(color: Theme.of(context).dividerColor),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                if (message.attachments.isNotEmpty) ...[
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: message.attachments.map((att) {
                      if (att.isImage && att.localPath != null) {
                        return ClipRRect(
                          borderRadius: BorderRadius.circular(12),
                          child: Image.file(
                            File(att.localPath!),
                            width: 140,
                            height: 140,
                            fit: BoxFit.cover,
                            errorBuilder: (_, __, ___) => _fileChip(att.name, primary),
                          ),
                        );
                      }
                      return _fileChip(att.name, primary);
                    }).toList(),
                  ),
                  if (message.text.isNotEmpty) const SizedBox(height: 8),
                ],
                if (message.text.isNotEmpty)
                  SelectableText(
                    message.text,
                    style: TextStyle(color: cs.onSurface, fontSize: 14.5, height: 1.42),
                  ),
              ],
            ),
          ),
        ),
      );
    }

    // Assistant message (clean Gemini/ChatGPT flow)
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 2),
            child: LosangeMascot(
              state: isSpeaking ? MascotState.speaking : (message.isError ? MascotState.approval : MascotState.idle),
              size: 28,
              primaryColor: primary,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (message.isError)
                  SelectableText(
                    message.text,
                    style: const TextStyle(color: KyroTokens.amber, fontSize: 14.5, height: 1.5),
                  )
                else
                  MarkdownBody(
                    data: message.text,
                    selectable: true,
                    softLineBreak: true,
                    styleSheet: MarkdownStyleSheet(
                      p: TextStyle(color: cs.onSurface, fontSize: 14.5, height: 1.5),
                      h1: TextStyle(color: cs.onSurface, fontSize: 19, fontWeight: FontWeight.w700, height: 1.35),
                      h2: TextStyle(color: cs.onSurface, fontSize: 16.5, fontWeight: FontWeight.w700, height: 1.35),
                      h3: TextStyle(color: cs.onSurface, fontSize: 15, fontWeight: FontWeight.w600, height: 1.35),
                      strong: TextStyle(color: cs.onSurface, fontWeight: FontWeight.w700),
                      em: TextStyle(color: cs.onSurface, fontStyle: FontStyle.italic),
                      listBullet: TextStyle(color: primary, fontSize: 14.5, fontWeight: FontWeight.w700),
                      code: TextStyle(
                        color: primary,
                        backgroundColor: cs.surfaceContainerHighest,
                        fontFamily: 'monospace',
                        fontSize: 12.8,
                      ),
                      codeblockDecoration: BoxDecoration(
                        color: cs.surfaceContainerHighest,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: Theme.of(context).dividerColor),
                      ),
                      codeblockPadding: const EdgeInsets.all(12),
                      blockquoteDecoration: BoxDecoration(
                        border: Border(left: BorderSide(color: primary, width: 3)),
                      ),
                      blockquotePadding: const EdgeInsets.only(left: 12, top: 2, bottom: 2),
                      a: TextStyle(color: primary, decoration: TextDecoration.underline),
                    ),
                  ),
                const SizedBox(height: 4),
                Row(
                  children: [
                    IconButton(
                      visualDensity: VisualDensity.compact,
                      icon: Icon(Icons.copy_rounded, size: 15, color: muted),
                      tooltip: 'Copier',
                      onPressed: onCopy,
                    ),
                    IconButton(
                      visualDensity: VisualDensity.compact,
                      icon: Icon(
                        isSpeaking ? Icons.stop_rounded : Icons.volume_up_outlined,
                        size: 16,
                        color: isSpeaking ? primary : muted,
                      ),
                      tooltip: isSpeaking ? 'Arrêter' : 'Lire',
                      onPressed: onSpeak,
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _fileChip(String name, Color primary) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: primary.withOpacity(0.12),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(Icons.attach_file_rounded, size: 14, color: primary),
          const SizedBox(width: 4),
          Text(name, style: const TextStyle(fontSize: 12)),
        ],
      ),
    );
  }
}

class _AttachOption extends StatelessWidget {
  final IconData icon;
  final String label;
  final VoidCallback onTap;

  const _AttachOption({required this.icon, required this.label, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Expanded(
      child: Material(
        color: cs.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 16),
            child: Column(
              children: [
                Icon(icon, size: 24, color: cs.primary),
                const SizedBox(height: 6),
                Text(label, style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w500)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ApprovalBanner extends StatelessWidget {
  final Map<String, dynamic> item;
  final Color primary;
  final Future<void> Function(String id, String decision) onDecide;

  const _ApprovalBanner({required this.item, required this.primary, required this.onDecide});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final id = (item['id'] ?? '').toString();
    final source = (item['source'] ?? 'PC').toString();
    final action = (item['action'] ?? '').toString();

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: cs.surface,
        border: Border.all(color: KyroTokens.amber.withOpacity(0.55)),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.shield_outlined, size: 16, color: KyroTokens.amber),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  'Approbation requise · $source',
                  style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: KyroTokens.amber),
                ),
              ),
            ],
          ),
          const SizedBox(height: 5),
          Text(action, style: TextStyle(fontSize: 13, color: cs.onSurface)),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: primary, padding: const EdgeInsets.symmetric(vertical: 8)),
                  onPressed: () => onDecide(id, 'allow'),
                  child: const Text('Autoriser'),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton(
                  style: OutlinedButton.styleFrom(foregroundColor: KyroTokens.amber, padding: const EdgeInsets.symmetric(vertical: 8)),
                  onPressed: () => onDecide(id, 'deny'),
                  child: const Text('Refuser'),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
