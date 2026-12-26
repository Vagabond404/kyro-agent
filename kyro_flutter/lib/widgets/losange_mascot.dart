import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme.dart';

enum MascotState { idle, listening, thinking, speaking, working, approval }

/// Mascotte Losange minimaliste :
/// - Reste toujours droite (aucune rotation)
/// - 3 couleurs fixes max (Bleu KYRO, Bleu clair, Ambre)
/// - Aucune bouche : deux yeux pilules calmes au repos et pendant l'action
class LosangeMascot extends StatefulWidget {
  final MascotState state;
  final double size;
  final Color primaryColor;
  final VoidCallback? onTap;

  const LosangeMascot({
    super.key,
    required this.state,
    this.size = 112,
    this.primaryColor = KyroTokens.blue,
    this.onTap,
  });

  @override
  State<LosangeMascot> createState() => _LosangeMascotState();
}

class _LosangeMascotState extends State<LosangeMascot>
    with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2600),
    )..repeat();
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Color get _color => switch (widget.state) {
        MascotState.listening => KyroTokens.blueLight,
        MascotState.approval => KyroTokens.amber,
        _ => widget.primaryColor,
      };

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: widget.onTap,
      behavior: HitTestBehavior.opaque,
      child: SizedBox(
        width: widget.size,
        height: widget.size,
        child: AnimatedBuilder(
          animation: _ctrl,
          builder: (_, __) => CustomPaint(
            painter: _LosangePainter(
              state: widget.state,
              color: _color,
              t: _ctrl.value,
            ),
          ),
        ),
      ),
    );
  }
}

class _LosangePainter extends CustomPainter {
  final MascotState state;
  final Color color;
  final double t;

  _LosangePainter({required this.state, required this.color, required this.t});

  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height / 2);
    final phase = t * 2 * math.pi;
    final bob = (state == MascotState.idle || state == MascotState.working)
        ? math.sin(phase) * (size.height * 0.025)
        : 0.0;
    final center = Offset(c.dx, c.dy + bob);
    final side = size.shortestSide * 0.56;
    final radius = Radius.circular(side * 0.28);

    // Subtle concentric pulse ring only when active
    if (state == MascotState.listening ||
        state == MascotState.working ||
        state == MascotState.approval) {
      final p = t;
      final ringSide = side * (1.0 + p * 0.34);
      canvas.save();
      canvas.translate(center.dx, center.dy);
      canvas.rotate(math.pi / 4);
      final ringPaint = Paint()
        ..color = color.withOpacity((1.0 - p) * 0.45)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.0;
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          Rect.fromCenter(center: Offset.zero, width: ringSide, height: ringSide),
          radius,
        ),
        ringPaint,
      );
      canvas.restore();
    }

    // Upright rounded diamond body (no spinning)
    canvas.save();
    canvas.translate(center.dx, center.dy);
    canvas.rotate(math.pi / 4);
    final bodyScale =
        state == MascotState.listening ? 1.0 + math.sin(phase * 2) * 0.035 : 1.0;
    final s = side * bodyScale;
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(center: Offset.zero, width: s, height: s),
        radius,
      ),
      Paint()..color = color,
    );
    canvas.restore();

    // Inner glyph — strictly minimalist, no mouth
    final white = Paint()..color = Colors.white;
    switch (state) {
      case MascotState.speaking:
        final w = size.width * 0.055;
        final gap = size.width * 0.11;
        for (var i = -1; i <= 1; i++) {
          final h = size.height *
              (0.11 + (math.sin(phase * 4 + i * 1.1) + 1) * 0.065);
          canvas.drawRRect(
            RRect.fromRectAndRadius(
              Rect.fromCenter(
                center: Offset(center.dx + i * gap, center.dy),
                width: w,
                height: h,
              ),
              Radius.circular(w / 2),
            ),
            white,
          );
        }
        break;
      case MascotState.thinking:
        final r = size.width * 0.04;
        final gap = size.width * 0.11;
        for (var i = -1; i <= 1; i++) {
          final dy = math.sin(phase * 3 + i * 0.9) * (size.height * 0.025);
          canvas.drawCircle(
            Offset(center.dx + i * gap, center.dy + dy),
            r,
            white,
          );
        }
        break;
      case MascotState.approval:
        final w = size.width * 0.07;
        canvas.drawRRect(
          RRect.fromRectAndRadius(
            Rect.fromCenter(
              center: Offset(center.dx, center.dy - size.height * 0.055),
              width: w,
              height: size.height * 0.15,
            ),
            Radius.circular(w / 2),
          ),
          white,
        );
        canvas.drawCircle(
          Offset(center.dx, center.dy + size.height * 0.095),
          w * 0.56,
          white,
        );
        break;
      case MascotState.listening:
      case MascotState.working:
      case MascotState.idle:
        // Calm two pill eyes (subtle blink on idle/working, slightly taller on listening)
        final isBlink =
            (state == MascotState.idle || state == MascotState.working) &&
                t > 0.92;
        final eyeW = size.width * 0.072;
        final eyeH = isBlink
            ? eyeW * 0.38
            : (state == MascotState.listening
                ? size.height * 0.19
                : size.height * 0.155);
        final eyeOffset = size.width * 0.095;
        for (final dir in const [-1.0, 1.0]) {
          canvas.drawRRect(
            RRect.fromRectAndRadius(
              Rect.fromCenter(
                center: Offset(center.dx + dir * eyeOffset, center.dy),
                width: eyeW,
                height: eyeH,
              ),
              Radius.circular(eyeW / 2),
            ),
            white,
          );
        }
        break;
    }
  }

  @override
  bool shouldRepaint(covariant _LosangePainter old) =>
      old.t != t || old.state != state || old.color != color;
}
