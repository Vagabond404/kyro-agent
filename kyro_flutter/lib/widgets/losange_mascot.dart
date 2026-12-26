import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme.dart';

enum MascotState { idle, listening, thinking, speaking, working, approval }

/// Mascotte Losange KYRO :
/// - Toujours droite (sans rotation)
/// - Dégradé bleu subtil + halo lumineux doux quand active
/// - Deux yeux pilules calmes qui clignent naturellement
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

  Color get _baseColor => switch (widget.state) {
        MascotState.listening => KyroTokens.sky,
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
              color: _baseColor,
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
    final side = size.shortestSide * 0.54;
    final radius = Radius.circular(side * 0.28);

    // Ambient soft glow
    final glowRadius = size.shortestSide * (state == MascotState.listening || state == MascotState.speaking ? 0.50 : 0.42);
    canvas.drawCircle(
      center,
      glowRadius,
      Paint()
        ..color = color.withOpacity(state == MascotState.idle ? 0.14 : 0.24)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, size.shortestSide * 0.12),
    );

    // Concentric pulse ring when active
    if (state == MascotState.listening ||
        state == MascotState.speaking ||
        state == MascotState.working ||
        state == MascotState.approval) {
      final ringSide = side * (1.0 + t * 0.40);
      canvas.save();
      canvas.translate(center.dx, center.dy);
      canvas.rotate(math.pi / 4);
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          Rect.fromCenter(center: Offset.zero, width: ringSide, height: ringSide),
          radius,
        ),
        Paint()
          ..color = color.withOpacity((1.0 - t) * 0.48)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.0,
      );
      canvas.restore();
    }

    // Upright rounded diamond body with gradient
    final lightColor = Color.lerp(color, Colors.white, 0.28) ?? color;
    final bodyScale = state == MascotState.listening
        ? 1.0 + math.sin(phase * 2.5) * 0.045
        : state == MascotState.speaking
            ? 1.0 + math.sin(phase * 4.0) * 0.03
            : 1.0;
    final s = side * bodyScale;
    final bodyRect = Rect.fromCenter(center: Offset.zero, width: s, height: s);

    canvas.save();
    canvas.translate(center.dx, center.dy);
    canvas.rotate(math.pi / 4);
    canvas.drawRRect(
      RRect.fromRectAndRadius(bodyRect, radius),
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [lightColor, color],
        ).createShader(bodyRect),
    );
    canvas.restore();

    // Inner facial glyph
    final white = Paint()..color = Colors.white;
    switch (state) {
      case MascotState.speaking:
        final w = size.width * 0.055;
        final gap = size.width * 0.105;
        for (var i = -1; i <= 1; i++) {
          final h = size.height * (0.10 + (math.sin(phase * 4.5 + i * 1.15) + 1) * 0.075);
          canvas.drawRRect(
            RRect.fromRectAndRadius(
              Rect.fromCenter(center: Offset(center.dx + i * gap, center.dy), width: w, height: h),
              Radius.circular(w / 2),
            ),
            white,
          );
        }
        break;
      case MascotState.thinking:
        final r = size.width * 0.038;
        final gap = size.width * 0.105;
        for (var i = -1; i <= 1; i++) {
          final dy = math.sin(phase * 3 + i * 0.9) * (size.height * 0.025);
          canvas.drawCircle(Offset(center.dx + i * gap, center.dy + dy), r, white);
        }
        break;
      case MascotState.approval:
        final w = size.width * 0.068;
        canvas.drawRRect(
          RRect.fromRectAndRadius(
            Rect.fromCenter(center: Offset(center.dx, center.dy - size.height * 0.052), width: w, height: size.height * 0.14),
            Radius.circular(w / 2),
          ),
          white,
        );
        canvas.drawCircle(Offset(center.dx, center.dy + size.height * 0.088), w * 0.56, white);
        break;
      case MascotState.listening:
      case MascotState.working:
      case MascotState.idle:
        final isBlink = (state == MascotState.idle || state == MascotState.working) && t > 0.93;
        final eyeW = size.width * 0.072;
        final eyeH = isBlink
            ? eyeW * 0.36
            : (state == MascotState.listening ? size.height * 0.19 : size.height * 0.155);
        final eyeOffset = size.width * 0.092;
        for (final dir in const [-1.0, 1.0]) {
          canvas.drawRRect(
            RRect.fromRectAndRadius(
              Rect.fromCenter(center: Offset(center.dx + dir * eyeOffset, center.dy), width: eyeW, height: eyeH),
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
