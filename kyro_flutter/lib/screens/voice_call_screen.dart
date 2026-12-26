import 'dart:convert';
import 'dart:io';
import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart';
import '../services/kyro_api.dart';
import '../theme.dart';
import '../widgets/losange_mascot.dart';

/// Écran d'appel vocal plein écran inspiré de Gemini Live / ChatGPT Voice.
class VoiceCallScreen extends StatefulWidget {
  final KyroApi api;
  final String model;
  final void Function(String userText, String assistantText)? onTurnComplete;

  const VoiceCallScreen({
    super.key,
    required this.api,
    required this.model,
    this.onTurnComplete,
  });

  @override
  State<VoiceCallScreen> createState() => _VoiceCallScreenState();
}

class _VoiceCallScreenState extends State<VoiceCallScreen> {
  final _speech = SpeechToText();
  final _tts = FlutterTts();
  final _player = AudioPlayer();
  File? _tempAudio;
  late String _selectedVoice;
  late String _voiceMode; // 'auto' | 'ptt'
  bool _pttHolding = false;
  List<Map<String, String>> _voices = const [];

  MascotState _state = MascotState.idle;
  bool _muted = false;
  bool _closed = false;
  bool _sending = false;
  bool _speechReady = false;
  bool _ending = false;
  String? _callId;
  String _statusText = 'Initialisation...';
  String _liveTranscript = '';
  String _lastReply = '';

  @override
  void initState() {
    super.initState();
    _selectedVoice = widget.api.config.voiceId;
    _voiceMode = widget.api.config.voiceMode;
    _player.onPlayerComplete.listen((_) {
      if (!_closed && mounted && !_muted && _state == MascotState.speaking) {
        if (_voiceMode == 'auto') {
          _startListening();
        } else {
          setState(() {
            _state = MascotState.idle;
            _statusText = 'Maintiens appuyé pour parler';
          });
        }
      }
    });
    _boot();
  }

  Future<void> _boot() async {
    _callId = await widget.api.startVoiceCall(model: widget.model);
    _voices = await widget.api.fetchVoices();
    if (mounted) setState(() {});
    try {
      await _tts.setLanguage(widget.api.config.ttsLocale);
      await _tts.setSpeechRate(0.5);
      _tts.setStartHandler(() {
        if (!_closed && mounted) {
          setState(() {
            _state = MascotState.speaking;
            _statusText = 'KYRO parle...';
          });
        }
      });
      _tts.setCompletionHandler(() {
        if (!_closed && mounted && !_muted) {
          _startListening();
        }
      });
      _tts.setCancelHandler(() {
        if (!_closed && mounted) {
          setState(() => _state = MascotState.idle);
        }
      });
    } catch (_) {}

    try {
      _speechReady = await _speech.initialize(
        onStatus: (s) {
          if (_closed || !mounted) return;
          if ((s == 'done' || s == 'notListening') && _state == MascotState.listening) {
            if (_voiceMode == 'ptt' && _pttHolding) return;
            if (_liveTranscript.trim().isNotEmpty) {
              _sendTurn(_liveTranscript.trim());
            } else if (_voiceMode == 'auto' && !_muted && !_sending) {
              Future.delayed(const Duration(milliseconds: 250), () {
                if (!_closed && mounted && _voiceMode == 'auto' && !_muted && _state == MascotState.listening) {
                  _startListening();
                }
              });
            } else {
              setState(() {
                _state = MascotState.idle;
                _statusText = _voiceMode == 'ptt'
                    ? 'Maintiens appuyé pour parler'
                    : 'Appuie sur le losange pour parler';
              });
            }
          }
        },
        onError: (err) {
          if (_closed || !mounted) return;
          final msg = err.errorMsg.toLowerCase();
          final transient = msg.contains('no_match') || msg.contains('timeout') || msg.contains('busy');
          if (transient && _voiceMode == 'auto' && !_muted && !_sending) {
            Future.delayed(const Duration(milliseconds: 350), () {
              if (!_closed && mounted && _voiceMode == 'auto' && !_muted && !_sending) {
                _startListening();
              }
            });
            return;
          }
          setState(() {
            _state = MascotState.idle;
            _statusText = _voiceMode == 'ptt'
                ? 'Maintiens appuyé pour parler'
                : 'Micro indisponible — appuie pour réessayer';
          });
        },
      );
    } catch (_) {
      _speechReady = false;
    }

    if (!mounted || _closed) return;
    if (_speechReady && !_muted) {
      if (_voiceMode == 'auto') {
        await _startListening();
      } else {
        setState(() {
          _state = MascotState.idle;
          _statusText = 'Maintiens appuyé pour parler';
        });
      }
    } else {
      setState(() {
        _state = MascotState.idle;
        _statusText = _speechReady ? 'Micro coupé' : 'Autorise le micro dans Android';
      });
    }
  }

  Future<void> _startListening() async {
    if (_closed || _muted || !_speechReady) return;
    try {
      await _tts.stop();
    } catch (_) {}
    if (!mounted) return;
    setState(() {
      _state = MascotState.listening;
      _statusText = 'Je t\'écoute...';
      _liveTranscript = '';
    });
    try {
      await _speech.listen(
        localeId: widget.api.config.language,
        listenFor: Duration(seconds: _voiceMode == 'ptt' ? 60 : 35),
        pauseFor: Duration(milliseconds: _voiceMode == 'ptt' ? 4000 : 1400),
        partialResults: true,
        cancelOnError: false,
        onResult: (res) {
          if (_closed || !mounted) return;
          setState(() => _liveTranscript = res.recognizedWords);
          if (_voiceMode == 'auto' && res.finalResult && res.recognizedWords.trim().isNotEmpty) {
            _sendTurn(res.recognizedWords.trim());
          }
        },
      );
    } catch (_) {
      if (mounted) {
        setState(() {
          _state = MascotState.idle;
          _statusText = _voiceMode == 'ptt' ? 'Maintiens appuyé pour parler' : 'Appuie pour parler';
        });
      }
    }
  }

  Future<void> _onPttDown() async {
    if (_closed || _sending || _muted || !_speechReady) return;
    _pttHolding = true;
    await _stopAllAudio();
    await _startListening();
  }

  Future<void> _onPttUp() async {
    if (!_pttHolding) return;
    _pttHolding = false;
    try {
      await _speech.stop();
    } catch (_) {}
    final txt = _liveTranscript.trim();
    if (txt.isNotEmpty) {
      await _sendTurn(txt);
    } else if (mounted) {
      setState(() {
        _state = MascotState.idle;
        _statusText = 'Maintiens appuyé pour parler';
      });
    }
  }

  Future<void> _toggleVoiceMode() async {
    final next = _voiceMode == 'auto' ? 'ptt' : 'auto';
    setState(() => _voiceMode = next);
    await widget.api.config.copyWith(voiceMode: next).save();
    await _stopAllAudio();
    try {
      await _speech.stop();
    } catch (_) {}
    if (next == 'auto' && !_muted) {
      await _startListening();
    } else if (mounted) {
      setState(() {
        _state = MascotState.idle;
        _statusText = 'Maintiens appuyé pour parler';
      });
    }
  }

  Future<void> _sendTurn(String text) async {
    if (_closed || _sending || _state == MascotState.thinking) return;
    _sending = true;
    try {
      await _speech.stop();
    } catch (_) {}
    if (!mounted) {
      _sending = false;
      return;
    }
    setState(() {
      _state = MascotState.thinking;
      _statusText = 'Réflexion...';
      _liveTranscript = text;
    });

    final res = await KyroApi(widget.api.config.copyWith(voiceId: _selectedVoice)).sendVoiceTurn(
      callId: _callId,
      text: text,
      model: widget.model,
    );
    _sending = false;
    if (_closed || !mounted) return;
    if (res['duplicate'] == true) {
      if (!_muted) _startListening();
      return;
    }
    if (res['call_id'] != null) {
      _callId = res['call_id'].toString();
    }

    final reply = res['ok'] == true
        ? ((res['reply'] ?? '').toString().trim().isEmpty ? 'C\'est fait.' : (res['reply'] ?? '').toString().trim())
        : (res['error'] ?? 'Erreur réseau').toString();

    setState(() {
      _lastReply = reply;
    });
    widget.onTurnComplete?.call(text, reply);

    final audioB64 = (res['audio_b64'] ?? '').toString().trim();
    if (audioB64.isNotEmpty) {
      await _playServerMp3(audioB64);
    } else {
      try {
        final spoken = reply.length > 600 ? '${reply.substring(0, 600)}...' : reply;
        await _tts.speak(spoken);
      } catch (_) {
        if (mounted && !_muted) _startListening();
      }
    }
  }

  Future<void> _playServerMp3(String b64) async {
    try {
      await _tts.stop();
      await _player.stop();
      if (_tempAudio != null && await _tempAudio!.exists()) {
        try {
          await _tempAudio!.delete();
        } catch (_) {}
      }
      final bytes = base64Decode(b64);
      final file = File('${Directory.systemTemp.path}/kyro_live_${DateTime.now().millisecondsSinceEpoch}.mp3');
      await file.writeAsBytes(bytes, flush: true);
      _tempAudio = file;
      if (!_closed && mounted) {
        setState(() {
          _state = MascotState.speaking;
          _statusText = 'KYRO parle...';
        });
      }
      await _player.play(DeviceFileSource(file.path));
    } catch (_) {
      if (mounted && !_muted) _startListening();
    }
  }

  Future<void> _stopAllAudio() async {
    try {
      await _player.stop();
    } catch (_) {}
    try {
      await _tts.stop();
    } catch (_) {}
  }

  Future<void> _pickVoice() async {
    if (_voices.isEmpty) {
      _voices = await widget.api.fetchVoices();
    }
    if (!mounted) return;
    final picked = await showModalBottomSheet<String>(
      context: context,
      builder: (ctx) => ListView(
        shrinkWrap: true,
        padding: const EdgeInsets.symmetric(vertical: 12),
        children: [
          const Padding(
            padding: EdgeInsets.symmetric(horizontal: 20, vertical: 8),
            child: Text('Choisir une voix neurale', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
          ),
          for (final v in _voices)
            ListTile(
              leading: Icon(
                v['id'] == _selectedVoice ? Icons.check_circle_rounded : Icons.record_voice_over_rounded,
                color: v['id'] == _selectedVoice ? Color(widget.api.config.mascotColorValue) : null,
              ),
              title: Text(v['label'] ?? v['id'] ?? ''),
              subtitle: Text(v['desc'] ?? ''),
              trailing: IconButton(
                icon: const Icon(Icons.play_arrow_rounded),
                onPressed: () async {
                  final b64 = await widget.api.previewVoice(v['id'] ?? '');
                  if (b64.isNotEmpty) await _playServerMp3(b64);
                },
              ),
              onTap: () => Navigator.pop(ctx, v['id']),
            ),
        ],
      ),
    );
    if (picked != null && picked.isNotEmpty) {
      setState(() => _selectedVoice = picked);
      await widget.api.config.copyWith(voiceId: picked).save();
    }
  }

  Future<void> _toggleMute() async {
    setState(() => _muted = !_muted);
    if (_muted) {
      try {
        await _speech.stop();
        await _stopAllAudio();
      } catch (_) {}
      setState(() {
        _state = MascotState.idle;
        _statusText = 'Micro coupé';
      });
    } else {
      await _startListening();
    }
  }

  Future<void> _interrupt() async {
    try {
      await _stopAllAudio();
      await _speech.stop();
    } catch (_) {}
    if (!_muted) {
      await _startListening();
    }
  }

  Future<void> _hangupAndSummarize() async {
    if (_ending) return;
    _ending = true;
    try {
      await _speech.stop();
      await _stopAllAudio();
    } catch (_) {}
    if (mounted) {
      setState(() {
        _state = MascotState.thinking;
        _statusText = 'Bilan & transcription en cours...';
      });
    }
    final cid = _callId;
    _callId = null;
    if (cid != null && cid.isNotEmpty) {
      final rep = await widget.api.endVoiceCall(cid, sendTelegram: true);
      final bilan = (rep['bilan_text'] ?? '').toString().trim();
      if (bilan.isNotEmpty) {
        widget.onTurnComplete?.call('Fin d\'appel', '📋 Bilan envoyé sur Telegram :\n\n$bilan');
      }
    }
    if (mounted) Navigator.pop(context);
  }

  @override
  void dispose() {
    _closed = true;
    try {
      _speech.stop();
      _player.dispose();
      _tts.stop();
    } catch (_) {}
    if (_callId != null && _callId!.isNotEmpty) {
      widget.api.endVoiceCall(_callId, sendTelegram: true);
      _callId = null;
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final primary = Color(widget.api.config.mascotColorValue);
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final bg = isDark ? const Color(0xFF07090D) : const Color(0xFFF3F6FC);
    final textColor = isDark ? Colors.white : KyroTokens.lightText;
    final muted = isDark ? KyroTokens.darkMuted : KyroTokens.lightMuted;

    return Scaffold(
      backgroundColor: bg,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
          child: Column(
            children: [
              // Top bar
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    decoration: BoxDecoration(
                      color: primary.withOpacity(0.14),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Container(
                          width: 7,
                          height: 7,
                          decoration: const BoxDecoration(
                            color: KyroTokens.emerald,
                            shape: BoxShape.circle,
                          ),
                        ),
                        const SizedBox(width: 7),
                        Text(
                          'KYRO Live',
                          style: TextStyle(
                            color: textColor,
                            fontSize: 12.5,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const Spacer(),
                  ActionChip(
                    label: Text(
                      _voiceMode == 'ptt' ? 'PTT' : 'Auto',
                      style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: textColor),
                    ),
                    avatar: Icon(
                      _voiceMode == 'ptt' ? Icons.touch_app_rounded : Icons.hearing_rounded,
                      size: 16,
                      color: primary,
                    ),
                    onPressed: _toggleVoiceMode,
                  ),
                  IconButton(
                    icon: Icon(Icons.record_voice_over_rounded, color: textColor),
                    tooltip: 'Choisir la voix',
                    onPressed: _pickVoice,
                  ),
                  IconButton(
                    icon: Icon(Icons.close_rounded, color: muted),
                    onPressed: () => Navigator.pop(context),
                  ),
                ],
              ),

              const Spacer(),

              // Giant reactive mascot
              LosangeMascot(
                state: _state,
                size: 196,
                primaryColor: primary,
                onTap: _interrupt,
              ),
              const SizedBox(height: 20),
              Text(
                _statusText,
                style: TextStyle(
                  color: textColor,
                  fontSize: 18,
                  fontWeight: FontWeight.w600,
                  letterSpacing: -0.2,
                ),
              ),
              const SizedBox(height: 16),

              // Live transcript / last reply subtitle
              ConstrainedBox(
                constraints: const BoxConstraints(maxHeight: 150),
                child: SingleChildScrollView(
                  child: Column(
                    children: [
                      if (_liveTranscript.isNotEmpty)
                        Text(
                          '« $_liveTranscript »',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: muted, fontSize: 14.5, fontStyle: FontStyle.italic),
                        ),
                      if (_lastReply.isNotEmpty) ...[
                        const SizedBox(height: 10),
                        Text(
                          _lastReply,
                          textAlign: TextAlign.center,
                          style: TextStyle(color: textColor.withOpacity(0.9), fontSize: 14, height: 1.4),
                        ),
                      ],
                    ],
                  ),
                ),
              ),

              const Spacer(),

              // Bottom call controls
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                children: [
                  _CallBtn(
                    icon: _muted ? Icons.mic_off_rounded : Icons.mic_rounded,
                    label: _muted ? 'Muet' : 'Micro',
                    bg: _muted ? KyroTokens.amber.withOpacity(0.2) : (isDark ? KyroTokens.darkElevated : Colors.white),
                    fg: _muted ? KyroTokens.amber : textColor,
                    onTap: _toggleMute,
                  ),
                  GestureDetector(
                    onTapDown: _voiceMode == 'ptt' ? (_) => _onPttDown() : null,
                    onTapUp: _voiceMode == 'ptt' ? (_) => _onPttUp() : null,
                    onTapCancel: _voiceMode == 'ptt' ? _onPttUp : null,
                    onTap: _voiceMode == 'auto' ? _interrupt : null,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        AnimatedContainer(
                          duration: const Duration(milliseconds: 120),
                          width: _pttHolding ? 76 : 68,
                          height: _pttHolding ? 76 : 68,
                          decoration: BoxDecoration(
                            color: _pttHolding ? KyroTokens.emerald : primary,
                            shape: BoxShape.circle,
                            boxShadow: _pttHolding
                                ? [BoxShadow(color: KyroTokens.emerald.withOpacity(0.45), blurRadius: 18, spreadRadius: 2)]
                                : null,
                          ),
                          child: Icon(
                            _voiceMode == 'ptt' ? Icons.touch_app_rounded : Icons.graphic_eq_rounded,
                            color: Colors.white,
                            size: 28,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          _voiceMode == 'ptt' ? (_pttHolding ? 'Parle...' : 'Maintenir') : 'Parler',
                          style: TextStyle(color: muted, fontSize: 12.5, fontWeight: FontWeight.w500),
                        ),
                      ],
                    ),
                  ),
                  _CallBtn(
                    icon: Icons.call_end_rounded,
                    label: 'Raccrocher',
                    bg: KyroTokens.red,
                    fg: Colors.white,
                    onTap: _hangupAndSummarize,
                  ),
                ],
              ),
              const SizedBox(height: 18),
            ],
          ),
        ),
      ),
    );
  }
}

class _CallBtn extends StatelessWidget {
  final IconData icon;
  final String label;
  final Color bg;
  final Color fg;
  final VoidCallback onTap;
  final double size;

  const _CallBtn({
    required this.icon,
    required this.label,
    required this.bg,
    required this.fg,
    required this.onTap,
    this.size = 58,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Material(
          color: bg,
          shape: const CircleBorder(),
          child: InkWell(
            customBorder: const CircleBorder(),
            onTap: onTap,
            child: SizedBox(
              width: size,
              height: size,
              child: Icon(icon, color: fg, size: size * 0.44),
            ),
          ),
        ),
        const SizedBox(height: 8),
        Text(label, style: TextStyle(color: Theme.of(context).hintColor, fontSize: 12)),
      ],
    );
  }
}
