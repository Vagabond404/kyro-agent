import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart';
import '../services/kyro_api.dart';
import '../theme.dart';
import '../widgets/losange_mascot.dart';

class ChatEntry {
  final String text;
  final bool isUser;
  ChatEntry(this.text, {required this.isUser});
}

class AssistantScreen extends StatefulWidget {
  final KyroApi api;
  final bool connected;
  final String agyVersion;
  final List<dynamic> approvals;
  final VoidCallback onRefresh;

  const AssistantScreen({
    super.key,
    required this.api,
    required this.connected,
    required this.agyVersion,
    required this.approvals,
    required this.onRefresh,
  });

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen> {
  final _inputCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();
  final _speech = SpeechToText();
  final _tts = FlutterTts();

  final List<ChatEntry> _messages = [];
  MascotState _state = MascotState.idle;
  bool _listening = false;

  @override
  void initState() {
    super.initState();
    _tts.setLanguage('en-US');
    _tts.setStartHandler(() {
      if (mounted) setState(() => _state = MascotState.speaking);
    });
    _tts.setCompletionHandler(() {
      if (mounted) setState(() => _state = MascotState.idle);
    });
  }

  @override
  void dispose() {
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    _tts.stop();
    super.dispose();
  }

  MascotState get _effectiveState =>
      widget.approvals.isNotEmpty && _state == MascotState.idle
          ? MascotState.approval
          : _state;

  String get _stateLabel => switch (_effectiveState) {
        MascotState.idle => widget.connected ? 'Ready' : 'Server disconnected',
        MascotState.listening => 'Listening',
        MascotState.thinking => 'Processing',
        MascotState.speaking => 'Speaking',
        MascotState.working => 'Running remote task',
        MascotState.approval => widget.approvals.isNotEmpty
            ? '${widget.approvals.length} approval pending'
            : 'Check connection',
      };

  Future<void> _toggleMic() async {
    if (_listening) {
      await _speech.stop();
      setState(() {
        _listening = false;
        if (_state == MascotState.listening) _state = MascotState.idle;
      });
      return;
    }
    final ready = await _speech.initialize(
      onStatus: (s) {
        if (s == 'done' || s == 'notListening') {
          if (mounted) {
            setState(() {
              _listening = false;
              if (_state == MascotState.listening) _state = MascotState.idle;
            });
          }
        }
      },
      onError: (_) {
        if (mounted) {
          setState(() {
            _listening = false;
            _state = MascotState.approval;
          });
        }
      },
    );
    if (!ready) {
      setState(() => _state = MascotState.approval);
      return;
    }
    setState(() {
      _listening = true;
      _state = MascotState.listening;
    });
    await _speech.listen(
      onResult: (res) {
        if (res.finalResult && res.recognizedWords.trim().isNotEmpty) {
          _send(res.recognizedWords.trim());
        }
      },
    );
  }

  Future<void> _send(String raw) async {
    final text = raw.trim();
    if (text.isEmpty) return;
    _inputCtrl.clear();
    setState(() {
      _messages.add(ChatEntry(text, isUser: true));
      _state = MascotState.thinking;
    });
    _scrollToEnd();

    final res = await widget.api.sendMessage(text);
    if (!mounted) return;
    if (res['ok'] == true) {
      final reply = (res['reply'] ?? '').toString();
      setState(() {
        _messages.add(ChatEntry(reply.isEmpty ? 'Done.' : reply, isUser: false));
        _state = MascotState.idle;
      });
      if (widget.api.config.ttsEnabled && reply.isNotEmpty) {
        await _tts.speak(reply);
      }
    } else {
      final err = (res['error'] ?? res['detail'] ?? 'Network error').toString();
      setState(() {
        _messages.add(ChatEntry(err, isUser: false));
        _state = MascotState.approval;
      });
    }
    _scrollToEnd();
    widget.onRefresh();
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final primary = Color(widget.api.config.mascotColorValue);
    final muted = Theme.of(context).textTheme.bodySmall?.color ?? KyroTokens.darkMuted;

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.only(top: 12, bottom: 8),
          child: Column(
            children: [
              LosangeMascot(
                state: _effectiveState,
                size: 112,
                primaryColor: primary,
                onTap: _toggleMic,
              ),
              const SizedBox(height: 6),
              Text(
                _stateLabel,
                style: TextStyle(color: muted, fontSize: 12.5, fontWeight: FontWeight.w500),
              ),
            ],
          ),
        ),
        // Inline real-time approval card banner
        if (widget.approvals.isNotEmpty)
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 0, 12, 10),
            child: _ApprovalCard(
              item: widget.approvals.first as Map<String, dynamic>,
              primary: primary,
              onDecide: (id, decision) async {
                await widget.api.decideApproval(id, decision);
                widget.onRefresh();
              },
            ),
          ),
        const Divider(height: 1),

        Expanded(
          child: _messages.isEmpty
              ? Center(
                  child: Text(
                    'Tap the diamond to speak\nor type a command.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: muted, fontSize: 13.5, height: 1.5),
                  ),
                )
              : ListView.separated(
                  controller: _scrollCtrl,
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                  itemCount: _messages.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 10),
                  itemBuilder: (_, i) {
                    final m = _messages[i];
                    return Align(
                      alignment: m.isUser ? Alignment.centerRight : Alignment.centerLeft,
                      child: Container(
                        constraints: BoxConstraints(
                          maxWidth: MediaQuery.of(context).size.width * 0.82,
                        ),
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                        decoration: BoxDecoration(
                          color: m.isUser ? primary : cs.surface,
                          border: m.isUser ? null : Border.all(color: Theme.of(context).dividerColor),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Text(
                          m.text,
                          style: TextStyle(
                            color: m.isUser ? Colors.white : cs.onSurface,
                            fontSize: 14,
                            height: 1.42,
                          ),
                        ),
                      ),
                    );
                  },
                ),
        ),

        Container(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
          decoration: BoxDecoration(
            color: Theme.of(context).scaffoldBackgroundColor,
            border: Border(top: BorderSide(color: Theme.of(context).dividerColor)),
          ),
          child: Row(
            children: [
              SizedBox(
                width: 44,
                height: 44,
                child: IconButton(
                  style: IconButton.styleFrom(
                    backgroundColor: _listening ? KyroTokens.blueLight : cs.surface,
                    foregroundColor: _listening ? KyroTokens.darkBg : cs.onSurface,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                      side: BorderSide(color: Theme.of(context).dividerColor),
                    ),
                  ),
                  icon: Icon(_listening ? Icons.stop_rounded : Icons.mic_rounded, size: 20),
                  onPressed: _toggleMic,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: TextField(
                  controller: _inputCtrl,
                  textInputAction: TextInputAction.send,
                  onSubmitted: _send,
                  decoration: const InputDecoration(hintText: 'Message or command...'),
                ),
              ),
              const SizedBox(width: 8),
              SizedBox(
                width: 44,
                height: 44,
                child: IconButton(
                  style: IconButton.styleFrom(
                    backgroundColor: primary,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  icon: const Icon(Icons.arrow_upward_rounded, size: 20),
                  onPressed: () => _send(_inputCtrl.text),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _ApprovalCard extends StatelessWidget {
  final Map<String, dynamic> item;
  final Color primary;
  final Future<void> Function(String id, String decision) onDecide;

  const _ApprovalCard({
    required this.item,
    required this.primary,
    required this.onDecide,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final id = (item['id'] ?? '').toString();
    final source = (item['source'] ?? 'PC').toString();
    final window = (item['window'] ?? '').toString();
    final action = (item['action'] ?? '').toString();

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: cs.surface,
        border: Border.all(color: KyroTokens.amber.withOpacity(0.6)),
        borderRadius: BorderRadius.circular(12),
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
                  window.isEmpty ? 'Approval required · $source' : 'Approval · $source ($window)',
                  style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: KyroTokens.amber),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(action, style: TextStyle(fontSize: 13.5, color: cs.onSurface)),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: primary,
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  onPressed: () => onDecide(id, 'allow'),
                  child: const Text('Allow', style: TextStyle(fontSize: 13)),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton(
                  style: OutlinedButton.styleFrom(
                    foregroundColor: KyroTokens.amber,
                    side: BorderSide(color: Theme.of(context).dividerColor),
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  onPressed: () => onDecide(id, 'deny'),
                  child: const Text('Deny', style: TextStyle(fontSize: 13)),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
