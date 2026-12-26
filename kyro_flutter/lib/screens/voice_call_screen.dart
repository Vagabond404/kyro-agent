import 'dart:async';
import 'dart:collection';
import 'dart:convert';
import 'dart:io';
import 'dart:ui';
import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart';
import '../services/kyro_api.dart';
import '../services/phone_control.dart';
import '../theme.dart';
import '../widgets/losange_mascot.dart';

/// Écran d'appel vocal plein écran avec streaming WebSocket sans coupure
/// et mode Push-to-Talk + glisser vers le haut pour verrouiller (comme Telegram / WhatsApp).
class VoiceCallScreen extends StatefulWidget {
  final KyroApi api;
  final String model;
  final bool overlayMode;
  final void Function(String userText, String assistantText)? onTurnComplete;

  const VoiceCallScreen({
    super.key,
    required this.api,
    required this.model,
    this.overlayMode = false,
    this.onTurnComplete,
  });

  @override
  State<VoiceCallScreen> createState() => _VoiceCallScreenState();
}

class _VoiceCallScreenState extends State<VoiceCallScreen> {
  static const _voiceSvcChannel = MethodChannel('com.kyro.kyro_mobile/voice_service');

  final _speech = SpeechToText();
  final _tts = FlutterTts();
  final _player = AudioPlayer();

  WebSocket? _ws;
  StreamSubscription? _wsSub;
  final Queue<String> _audioQueue = Queue<String>();
  bool _playingChunk = false;
  bool _turnStreamingDone = true;
  final List<File> _tempFiles = [];

  MascotState _state = MascotState.idle;
  bool _muted = false;
  bool _closed = false;
  bool _sending = false;
  bool _ending = false;
  bool _speechReady = false;
  String? _callId;
  late String _selectedVoice;
  late String _voiceMode; // 'ptt' | 'auto'
  bool _pttHolding = false;
  bool _pttLocked = false;
  double _pttDragY = 0;
  double _pttDragX = 0;
  List<Map<String, String>> _voices = const [];

  String _statusText = 'Initialisation...';
  String _liveTranscript = '';
  String _lastReply = '';
  String _latencyBadge = '';
  String _actionBadge = '';
  String _activityLabel = '';
  int _thinkElapsedSec = 0;
  Timer? _thinkTimer;
  Offset? _pttOrigin;
  Timer? _idleTimer;

  String get _agentName =>
      widget.api.config.agentName.trim().isEmpty ? 'Atlas' : widget.api.config.agentName.trim();

  @override
  void initState() {
    super.initState();
    _selectedVoice = widget.api.config.voiceId;
    _voiceMode = widget.api.config.voiceMode;
    _startBgVoiceService();
    _configureBgAudio();
    if (widget.overlayMode && widget.api.config.wakeChimeEnabled) {
      unawaited(_playChime());
    }
    _player.onPlayerComplete.listen((_) {
      _playingChunk = false;
      _playNextQueuedChunk();
    });
    _resetIdleTimer();
    _boot();
  }

  Future<void> _playChime() async {
    try {
      await _voiceSvcChannel.invokeMethod('playChime');
    } catch (_) {}
  }

  void _resetIdleTimer() {
    _idleTimer?.cancel();
    final sec = widget.api.config.overlayAutoCloseSec;
    if (!widget.overlayMode || sec <= 0) return;
    _idleTimer = Timer(Duration(seconds: sec), () {
      if (_closed || !mounted) return;
      if (_state == MascotState.thinking || _state == MascotState.speaking || _pttHolding || _pttLocked || _sending) {
        _resetIdleTimer();
        return;
      }
      _hangupAndSummarize();
    });
  }

  void _startThinkTicker(String initialLabel) {
    _thinkTimer?.cancel();
    _thinkElapsedSec = 0;
    _activityLabel = initialLabel;
    _thinkTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (_closed || !mounted || _state != MascotState.thinking) {
        _thinkTimer?.cancel();
        return;
      }
      setState(() {
        _thinkElapsedSec++;
        if (_thinkElapsedSec >= 35) {
          _activityLabel = 'Finalisation...';
        } else if (_thinkElapsedSec >= 15) {
          _activityLabel = 'Exécution en cours...';
        } else if (_thinkElapsedSec >= 5) {
          _activityLabel = 'Recherche & outils...';
        }
      });
    });
  }

  void _stopThinkTicker() {
    _thinkTimer?.cancel();
    _thinkElapsedSec = 0;
    _activityLabel = '';
  }

  Future<void> _startBgVoiceService() async {
    try {
      await _voiceSvcChannel.invokeMethod('start', {'agent_name': _agentName});
    } catch (_) {}
  }

  Future<void> _stopBgVoiceService() async {
    try {
      await _voiceSvcChannel.invokeMethod('stop');
    } catch (_) {}
  }

  Future<void> _configureBgAudio() async {
    try {
      await _voiceSvcChannel.invokeMethod('setSpeakerLoud');
      await _player.setVolume(widget.api.config.speakerVolume.clamp(0.4, 1.0));
      await _player.setAudioContext(AudioContext(
        android: const AudioContextAndroid(
          isSpeakerphoneOn: true,
          stayAwake: true,
          // Use MEDIA stream (loud bottom speakerphone) instead of quiet earpiece voiceCommunication stream!
          contentType: AndroidContentType.music,
          usageType: AndroidUsageType.media,
          audioFocus: AndroidAudioFocus.gainTransient,
        ),
      ));
    } catch (_) {}
  }

  Future<void> _connectWs() async {
    try {
      final uri = widget.api.wsVoiceUri();
      _ws = await WebSocket.connect(uri.toString()).timeout(const Duration(seconds: 6));
      _ws!.add(jsonEncode({
        'type': 'start',
        'agent_name': _agentName,
        'model': widget.model,
        'voice': _selectedVoice,
        'rate': widget.api.config.voiceRate,
        'source': 'android_mobile',
      }));
      _wsSub = _ws!.listen(
        _onWsMessage,
        onError: (_) {
          _ws = null;
        },
        onDone: () {
          _ws = null;
        },
      );
    } catch (_) {
      _ws = null;
    }
  }

  void _onWsMessage(dynamic raw) {
    if (_closed || !mounted) return;
    try {
      final msg = jsonDecode(raw.toString());
      if (msg is! Map<String, dynamic>) return;
      final type = (msg['type'] ?? '').toString();
      if (type == 'started') {
        _callId = msg['call_id']?.toString() ?? _callId;
      } else if (type == 'activity') {
        final lbl = (msg['label'] ?? '').toString().trim();
        if (lbl.isNotEmpty) {
          setState(() => _activityLabel = lbl);
        }
      } else if (type == 'progress_note') {
        final note = (msg['text'] ?? '').toString().trim();
        if (note.isNotEmpty) {
          _resetIdleTimer();
          setState(() {
            _statusText = note;
            _lastReply = note;
          });
        }
      } else if (type == 'reply') {
        _stopThinkTicker();
        final reply = (msg['text'] ?? '').toString().trim();
        if (msg['call_id'] != null) _callId = msg['call_id'].toString();
        final lane = (msg['lane'] ?? 'fast').toString();
        final ms = (msg['latency_ms'] is num) ? (msg['latency_ms'] as num).toInt() : 0;
        final sec = ms > 0 ? '${(ms / 1000).toStringAsFixed(1)}s' : '';
        final laneLabel = lane == 'pro' ? '🧠 Pro' : (lane == 'flash' ? '⚡ Flash' : '⚡ Fast');
        setState(() {
          _lastReply = reply;
          _latencyBadge = sec.isNotEmpty ? '$laneLabel · $sec' : laneLabel;
          _actionBadge = '';
        });
        widget.onTurnComplete?.call(_liveTranscript, reply);
        final phoneActions = msg['phone_actions'];
        if (phoneActions is List && phoneActions.isNotEmpty) {
          PhoneControl.executeActions(phoneActions).then((r) {
            if (!mounted || _closed) return;
            if (r.joinedSummary.isNotEmpty) {
              setState(() => _actionBadge = '📱 ${r.joinedSummary}');
            }
          });
        }
      } else if (type == 'audio_chunk') {
        final b64 = (msg['data_b64'] ?? '').toString();
        if (b64.isNotEmpty) {
          _audioQueue.add(b64);
          if (!_playingChunk) _playNextQueuedChunk();
        }
      } else if (type == 'turn_done') {
        _turnStreamingDone = true;
        _sending = false;
        if (!_playingChunk && _audioQueue.isEmpty) {
          _onSpeakingFinished();
        }
      } else if (type == 'error') {
        _sending = false;
        _turnStreamingDone = true;
        setState(() {
          _state = MascotState.idle;
          _statusText = (msg['error'] ?? 'Erreur').toString();
        });
      }
    } catch (_) {}
  }

  Future<void> _playNextQueuedChunk() async {
    if (_closed || !mounted) return;
    if (_audioQueue.isEmpty) {
      if (_turnStreamingDone && _state == MascotState.speaking) {
        _onSpeakingFinished();
      }
      return;
    }
    _playingChunk = true;
    final b64 = _audioQueue.removeFirst();
    try {
      final bytes = base64Decode(b64);
      final file = File('${Directory.systemTemp.path}/kyro_c_${DateTime.now().microsecondsSinceEpoch}.mp3');
      await file.writeAsBytes(bytes, flush: true);
      _tempFiles.add(file);
      if (_tempFiles.length > 6) {
        final old = _tempFiles.removeAt(0);
        try {
          if (await old.exists()) await old.delete();
        } catch (_) {}
      }
      if (!_closed && mounted) {
        setState(() {
          _state = MascotState.speaking;
          _statusText = '$_agentName parle...';
        });
      }
      await _player.play(DeviceFileSource(file.path));
    } catch (_) {
      _playingChunk = false;
      _playNextQueuedChunk();
    }
  }

  void _onSpeakingFinished() {
    if (_closed || !mounted) return;
    _resetIdleTimer();
    if (_voiceMode == 'auto' && !_muted) {
      _startListening();
    } else {
      setState(() {
        _state = MascotState.idle;
        _statusText = _voiceMode == 'ptt'
            ? 'Maintiens pour parler (↑ verrouiller)'
            : 'Appuie sur le losange pour parler';
      });
    }
  }

  Future<void> _boot() async {
    unawaited(_connectWs());
    _callId ??= await widget.api.startVoiceCall(model: widget.model);
    _voices = await widget.api.fetchVoices();
    if (mounted) setState(() {});

    try {
      await _tts.setLanguage(widget.api.config.ttsLocale);
      await _tts.setSpeechRate(0.54);
    } catch (_) {}

    try {
      _speechReady = await _speech.initialize(
        onStatus: (s) {
          if (_closed || !mounted) return;
          if ((s == 'done' || s == 'notListening') && _state == MascotState.listening) {
            if (_voiceMode == 'ptt' && (_pttHolding || _pttLocked)) {
              // Keep listening seamlessly while user holds or locked PTT
              Future.delayed(const Duration(milliseconds: 120), () {
                if (!_closed && mounted && (_pttHolding || _pttLocked) && !_sending) {
                  _startListening(clearTranscript: false);
                }
              });
              return;
            }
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
                    ? 'Maintiens pour parler (↑ verrouiller)'
                    : 'Appuie sur le losange pour parler';
              });
            }
          }
        },
        onError: (err) {
          if (_closed || !mounted) return;
          final msg = err.errorMsg.toLowerCase();
          final transient = msg.contains('no_match') || msg.contains('timeout') || msg.contains('busy');
          if (transient && ((_voiceMode == 'auto' && !_muted) || _pttLocked || _pttHolding) && !_sending) {
            Future.delayed(const Duration(milliseconds: 250), () {
              if (!_closed && mounted && !_sending) {
                _startListening(clearTranscript: false);
              }
            });
            return;
          }
          setState(() {
            _state = MascotState.idle;
            _statusText = _voiceMode == 'ptt'
                ? 'Maintiens pour parler (↑ verrouiller)'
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
          _statusText = 'Maintiens pour parler (↑ verrouiller)';
        });
      }
    } else {
      setState(() {
        _state = MascotState.idle;
        _statusText = _speechReady ? 'Micro coupé' : 'Autorise le micro dans Android';
      });
    }
  }

  Future<void> _startListening({bool clearTranscript = true}) async {
    if (_closed || _muted || !_speechReady) return;
    await _stopAllAudio();
    if (!mounted) return;
    setState(() {
      _state = MascotState.listening;
      _statusText = _pttLocked
          ? '🔒 Enregistrement verrouillé...'
          : (_pttHolding ? 'Parle... (↑ glisse pour verrouiller)' : 'Je t\'écoute...');
      if (clearTranscript) _liveTranscript = '';
    });
    try {
      await _speech.listen(
        localeId: widget.api.config.language,
        listenFor: Duration(seconds: _voiceMode == 'ptt' ? 60 : 35),
        pauseFor: Duration(milliseconds: _voiceMode == 'ptt' ? 5000 : 1200),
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
          _statusText = _voiceMode == 'ptt' ? 'Maintiens pour parler (↑ verrouiller)' : 'Appuie pour parler';
        });
      }
    }
  }

  Future<void> _onPttDown() async {
    if (_closed || _sending || _muted || !_speechReady || _pttLocked) return;
    HapticFeedback.lightImpact();
    _pttHolding = true;
    _pttDragY = 0;
    _pttDragX = 0;
    await _stopAllAudio();
    await _startListening(clearTranscript: true);
  }

  void _onPttPointerMove(PointerMoveEvent e) {
    if (!_pttHolding || _pttLocked || _pttOrigin == null) return;
    final dy = e.position.dy - _pttOrigin!.dy;
    final dx = e.position.dx - _pttOrigin!.dx;
    setState(() {
      _pttDragY = dy;
      _pttDragX = dx;
    });
    if (dy < -42) {
      HapticFeedback.mediumImpact();
      setState(() {
        _pttLocked = true;
        _pttHolding = false;
        _pttOrigin = null;
        _pttDragY = 0;
        _pttDragX = 0;
        _statusText = '🔒 Enregistrement verrouillé...';
      });
    } else if (dx < -72) {
      HapticFeedback.heavyImpact();
      _pttOrigin = null;
      _cancelPttRecording();
    }
  }

  Future<void> _onPttUp() async {
    if (_pttLocked) return;
    if (!_pttHolding) return;
    _pttHolding = false;
    setState(() {
      _pttDragY = 0;
      _pttDragX = 0;
    });
    await _finishPttAndSend();
  }

  Future<void> _finishPttAndSend() async {
    _pttHolding = false;
    _pttLocked = false;
    try {
      await _speech.stop();
    } catch (_) {}
    final txt = _liveTranscript.trim();
    if (txt.isNotEmpty) {
      await _sendTurn(txt);
    } else if (mounted) {
      setState(() {
        _state = MascotState.idle;
        _statusText = 'Maintiens pour parler (↑ verrouiller)';
      });
    }
  }

  Future<void> _cancelPttRecording() async {
    _pttHolding = false;
    _pttLocked = false;
    _pttDragY = 0;
    _pttDragX = 0;
    try {
      await _speech.stop();
    } catch (_) {}
    if (mounted) {
      setState(() {
        _liveTranscript = '';
        _state = MascotState.idle;
        _statusText = 'Annulé — maintiens pour parler';
      });
    }
  }

  Future<void> _toggleVoiceMode() async {
    final next = _voiceMode == 'auto' ? 'ptt' : 'auto';
    _pttHolding = false;
    _pttLocked = false;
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
        _statusText = 'Maintiens pour parler (↑ verrouiller)';
      });
    }
  }

  Future<void> _sendTurn(String text) async {
    if (_closed || _sending || _state == MascotState.thinking) return;
    _sending = true;
    _turnStreamingDone = false;
    _audioQueue.clear();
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
    _startThinkTicker('Analyse...');

    // Prefer low-latency WebSocket streaming (gapless prefetched chunks)
    if (_ws != null && _ws!.readyState == WebSocket.open) {
      try {
        _ws!.add(jsonEncode({
          'type': 'turn',
          'text': text,
          'model': widget.model,
          'voice': _selectedVoice,
          'rate': widget.api.config.voiceRate,
          'language': widget.api.config.language,
          'lane_mode': widget.api.config.laneMode,
          'timeout_sec': widget.api.config.proTimeoutSec,
          'agent_name': _agentName,
          'source': 'android_mobile',
        }));
        return;
      } catch (_) {
        _ws = null;
      }
    }

    // Fallback REST call
    final res = await KyroApi(widget.api.config.copyWith(voiceId: _selectedVoice)).sendVoiceTurn(
      callId: _callId,
      text: text,
      model: widget.model,
    );
    _sending = false;
    _turnStreamingDone = true;
    if (_closed || !mounted) return;
    if (res['duplicate'] == true) {
      _onSpeakingFinished();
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
      _actionBadge = '';
    });
    widget.onTurnComplete?.call(text, reply);
    final phoneActions = res['phone_actions'];
    if (phoneActions is List && phoneActions.isNotEmpty) {
      unawaited(PhoneControl.executeActions(phoneActions).then((r) {
        if (!mounted || _closed) return;
        if (r.joinedSummary.isNotEmpty) {
          setState(() => _actionBadge = '📱 ${r.joinedSummary}');
        }
      }));
    }

    final audioB64 = (res['audio_b64'] ?? '').toString().trim();
    if (audioB64.isNotEmpty) {
      _audioQueue.add(audioB64);
      await _playNextQueuedChunk();
    } else {
      try {
        final spoken = reply.length > 600 ? '${reply.substring(0, 600)}...' : reply;
        await _tts.speak(spoken);
      } catch (_) {
        _onSpeakingFinished();
      }
    }
  }

  Future<void> _stopAllAudio() async {
    _audioQueue.clear();
    _playingChunk = false;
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
                  if (b64.isNotEmpty) {
                    _audioQueue.clear();
                    _turnStreamingDone = true;
                    _audioQueue.add(b64);
                    await _playNextQueuedChunk();
                  }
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
      _pttHolding = false;
      _pttLocked = false;
      try {
        await _speech.stop();
        await _stopAllAudio();
      } catch (_) {}
      setState(() {
        _state = MascotState.idle;
        _statusText = 'Micro coupé';
      });
    } else if (_voiceMode == 'auto') {
      await _startListening();
    } else {
      setState(() {
        _state = MascotState.idle;
        _statusText = 'Maintiens pour parler (↑ verrouiller)';
      });
    }
  }

  Future<void> _interrupt() async {
    await _stopAllAudio();
    try {
      await _speech.stop();
    } catch (_) {}
    if (!_muted && _voiceMode == 'auto') {
      await _startListening();
    } else if (mounted) {
      setState(() {
        _state = MascotState.idle;
        _statusText = 'Maintiens pour parler (↑ verrouiller)';
      });
    }
  }

  Future<void> _hangupAndSummarize() async {
    if (_ending) return;
    _ending = true;
    _closed = true;
    _pttHolding = false;
    _pttLocked = false;

    final cid = _callId;
    _callId = null;

    // Fire-and-forget cleanup & summary so Hangup closes the screen INSTANTLY (0ms)
    unawaited(_stopAllAudio());
    unawaited(_stopBgVoiceService());
    try {
      _speech.stop();
      _wsSub?.cancel();
      _ws?.close();
    } catch (_) {}
    if (cid != null && cid.isNotEmpty) {
      unawaited(widget.api.endVoiceCall(cid, sendTelegram: widget.api.config.sendCallSummaryTg));
    }

    if (mounted) {
      Navigator.of(context).pop();
    }
  }

  @override
  void dispose() {
    _closed = true;
    _idleTimer?.cancel();
    _thinkTimer?.cancel();
    try {
      _speech.stop();
      _stopBgVoiceService();
      _wsSub?.cancel();
      _ws?.close();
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

    final content = SafeArea(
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
                          '$_agentName Live',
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
                    onPressed: _hangupAndSummarize,
                  ),
                ],
              ),

              const Spacer(),

              // Giant reactive mascot
              LosangeMascot(
                state: _state,
                size: widget.api.config.mascotSize == 'compact'
                    ? 152
                    : (widget.api.config.mascotSize == 'large' ? 228 : 196),
                primaryColor: primary,
                onTap: _interrupt,
              ),
              const SizedBox(height: 20),
              Text(
                _statusText,
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: textColor,
                  fontSize: 18,
                  fontWeight: FontWeight.w600,
                  letterSpacing: -0.2,
                ),
              ),
              if (widget.api.config.showActivityPill && _state == MascotState.thinking && _activityLabel.isNotEmpty) ...[
                const SizedBox(height: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                  decoration: BoxDecoration(
                    color: primary.withOpacity(0.10),
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      SizedBox(
                        width: 8,
                        height: 8,
                        child: DecoratedBox(
                          decoration: BoxDecoration(color: primary, shape: BoxShape.circle),
                        ),
                      ),
                      const SizedBox(width: 7),
                      Text(
                        _thinkElapsedSec > 0 ? '$_activityLabel · ${_thinkElapsedSec}s' : _activityLabel,
                        style: TextStyle(color: primary, fontSize: 11.5, fontWeight: FontWeight.w600),
                      ),
                    ],
                  ),
                ),
              ],
              if (_latencyBadge.isNotEmpty) ...[
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                  decoration: BoxDecoration(
                    color: primary.withOpacity(0.12),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    _latencyBadge,
                    style: TextStyle(color: primary, fontSize: 11.5, fontWeight: FontWeight.w600),
                  ),
                ),
              ],
              if (_actionBadge.isNotEmpty) ...[
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                  decoration: BoxDecoration(
                    color: KyroTokens.emerald.withOpacity(0.14),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    _actionBadge,
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: KyroTokens.emerald, fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                ),
              ],
              const SizedBox(height: 14),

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

              // Slide-up lock hint while holding PTT
              if (_pttHolding && !_pttLocked)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                    decoration: BoxDecoration(
                      color: primary.withOpacity(0.14),
                      borderRadius: BorderRadius.circular(18),
                    ),
                    child: Text(
                      '↑ Glisse vers le haut pour verrouiller  ·  ← Annuler',
                      style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w500),
                    ),
                  ),
                ),

              // Bottom call controls (Locked PTT bar OR normal controls)
              if (_pttLocked)
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                  children: [
                    _CallBtn(
                      icon: Icons.delete_outline_rounded,
                      label: 'Annuler',
                      bg: isDark ? KyroTokens.darkElevated : Colors.white,
                      fg: KyroTokens.red,
                      onTap: _cancelPttRecording,
                    ),
                    _CallBtn(
                      icon: Icons.send_rounded,
                      label: 'Envoyer',
                      bg: KyroTokens.emerald,
                      fg: Colors.white,
                      onTap: _finishPttAndSend,
                      size: 72,
                    ),
                    _CallBtn(
                      icon: Icons.call_end_rounded,
                      label: 'Raccrocher',
                      bg: KyroTokens.red,
                      fg: Colors.white,
                      onTap: _hangupAndSummarize,
                    ),
                  ],
                )
              else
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
                    Listener(
                      onPointerDown: (e) {
                        if (_voiceMode == 'ptt') {
                          _pttOrigin = e.position;
                          _onPttDown();
                        } else {
                          _interrupt();
                        }
                      },
                      onPointerMove: _voiceMode == 'ptt' ? _onPttPointerMove : null,
                      onPointerUp: _voiceMode == 'ptt'
                          ? (_) {
                              _pttOrigin = null;
                              _onPttUp();
                            }
                          : null,
                      onPointerCancel: _voiceMode == 'ptt'
                          ? (_) {
                              _pttOrigin = null;
                              _onPttUp();
                            }
                          : null,
                      child: Transform.translate(
                        offset: Offset(_pttDragX.clamp(-55, 0), _pttDragY.clamp(-55, 0)),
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
                                _voiceMode == 'ptt' ? Icons.mic_rounded : Icons.graphic_eq_rounded,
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
      );

    if (widget.overlayMode) {
      return Scaffold(
        backgroundColor: Colors.transparent,
        body: Stack(
          fit: StackFit.expand,
          children: [
            GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTap: _hangupAndSummarize,
              child: BackdropFilter(
                filter: ImageFilter.blur(
                  sigmaX: widget.api.config.overlayBlurSigma,
                  sigmaY: widget.api.config.overlayBlurSigma,
                ),
                child: Container(
                  color: (isDark ? Colors.black : const Color(0xFF0F172A)).withOpacity(0.58),
                ),
              ),
            ),
            Center(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 34),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(32),
                  child: Container(
                    constraints: const BoxConstraints(maxWidth: 420, maxHeight: 620),
                    decoration: BoxDecoration(
                      color: (isDark ? const Color(0xFF0D1117) : Colors.white).withOpacity(0.92),
                      borderRadius: BorderRadius.circular(32),
                      border: Border.all(color: primary.withOpacity(0.28), width: 1.2),
                      boxShadow: [
                        BoxShadow(
                          color: primary.withOpacity(0.22),
                          blurRadius: 34,
                          spreadRadius: 2,
                        ),
                      ],
                    ),
                    child: content,
                  ),
                ),
              ),
            ),
          ],
        ),
      );
    }

    return Scaffold(
      backgroundColor: bg,
      body: content,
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
    this.size = 56,
  });

  @override
  Widget build(BuildContext context) {
    final muted = Theme.of(context).brightness == Brightness.dark ? KyroTokens.darkMuted : KyroTokens.lightMuted;
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(size),
          child: Container(
            width: size,
            height: size,
            decoration: BoxDecoration(color: bg, shape: BoxShape.circle),
            child: Icon(icon, color: fg, size: size * 0.44),
          ),
        ),
        const SizedBox(height: 8),
        Text(label, style: TextStyle(color: muted, fontSize: 12.5, fontWeight: FontWeight.w500)),
      ],
    );
  }
}
