#!/usr/bin/env python3
"""
kyro_companion.pyw - KYRO Floating AI Mascot & Minimalist Assistant
- True per-pixel alpha transparency & anti-aliased QPainter vector mascot (PySide6)
- Ultra-modern, minimalist matte-glass floating command card
- Direct model selector + standalone local `agy` execution (or remote KYRO server)
"""

import json
import math
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional

import httpx
from PySide6 import QtCore, QtGui, QtWidgets

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from config import find_agy_binary, WORKSPACE_DIR
except Exception:
    WORKSPACE_DIR = BASE_DIR

    def find_agy_binary() -> Optional[str]:
        import shutil
        for name in ("agy", "agy.exe", "agy.cmd"):
            found = shutil.which(name)
            if found:
                return found
        local = Path.home() / "AppData" / "Local" / "agy" / "bin" / "agy.exe"
        return str(local) if local.is_file() else None


COMPANION_CONF = Path.home() / ".kyro_companion.json"

MODELS = [
    ("Gemini 4 Hydrogen", "gemini-4-hydrogen-medium"),
    ("Gemini 4 Neon", "gemini-4-neon-medium"),
    ("Gemini 4 Carbon", "gemini-4-carbon-medium"),
    ("Gemini Helium", "gemini-helium-high"),
    ("Orchestrator", "gemini-pro-orchestrator"),
    ("Claude Sonnet 5.5", "claude-sonnet-5-5"),
]


def load_companion_conf() -> dict:
    defaults = {
        "server_url": "",
        "server_token": "",
        "model": "gemini-4-hydrogen-medium",
        "pos_x": None,
        "pos_y": None,
    }
    if COMPANION_CONF.is_file():
        try:
            data = json.loads(COMPANION_CONF.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {**defaults, **data}
        except Exception:
            pass
    return defaults


def save_companion_conf(cfg: dict) -> None:
    try:
        COMPANION_CONF.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


class MascotWidget(QtWidgets.QWidget):
    clicked = QtCore.Signal()
    settings_requested = QtCore.Signal()
    quit_requested = QtCore.Signal()

    def __init__(self, conf: dict):
        super().__init__()
        self.conf = conf
        self.state = "idle"  # idle | thinking | error
        self._phase = 0.0
        self._hovered = False
        self._dragging = False
        self._drag_origin = QtCore.QPoint()
        self._press_global = QtCore.QPoint()

        self.setFixedSize(88, 88)
        self.setWindowFlags(
            QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
            | QtCore.Qt.WindowType.Tool
        )
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)

        self._anim = QtCore.QTimer(self)
        self._anim.timeout.connect(self._tick)
        self._anim.start(33)  # ~30fps smooth breathing

    def set_state(self, state: str) -> None:
        self.state = state
        self.update()

    def _tick(self) -> None:
        step = 0.16 if self.state == "thinking" else 0.05
        self._phase = (self._phase + step) % (math.tau)
        self.update()

    def enterEvent(self, event: QtGui.QEnterEvent) -> None:
        self._hovered = True
        self.update()

    def leaveEvent(self, event: QtCore.QEvent) -> None:
        self._hovered = False
        self.update()

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._dragging = False
            self._press_global = event.globalPosition().toPoint()
            self._drag_origin = self._press_global - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == QtCore.Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:
        if event.buttons() & QtCore.Qt.MouseButton.LeftButton:
            curr = event.globalPosition().toPoint()
            if (curr - self._press_global).manhattanLength() > 5:
                self._dragging = True
                self.move(curr - self._drag_origin)
            event.accept()

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            if self._dragging:
                pos = self.pos()
                self.conf["pos_x"] = pos.x()
                self.conf["pos_y"] = pos.y()
                save_companion_conf(self.conf)
            else:
                self.clicked.emit()
            self._dragging = False
            event.accept()

    def _show_context_menu(self, global_pos: QtCore.QPoint) -> None:
        menu = QtWidgets.QMenu(self)
        menu.setStyleSheet(
            """
            QMenu {
                background-color: #13161E;
                color: #F3F4F6;
                border: 1px solid rgba(255,255,255,0.12);
                border-radius: 10px;
                padding: 6px;
                font-family: 'Segoe UI Variable', 'Segoe UI', sans-serif;
                font-size: 12px;
            }
            QMenu::item {
                padding: 7px 16px;
                border-radius: 6px;
            }
            QMenu::item:selected {
                background-color: rgba(59,130,246,0.25);
            }
            """
        )
        act_open = menu.addAction("Open KYRO")
        act_conn = menu.addAction("Connection...")
        menu.addSeparator()
        act_quit = menu.addAction("Quit")
        chosen = menu.exec(global_pos)
        if chosen == act_open:
            self.clicked.emit()
        elif chosen == act_conn:
            self.settings_requested.emit()
        elif chosen == act_quit:
            self.quit_requested.emit()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, True)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pulse = (math.sin(self._phase) + 1.0) / 2.0

        if self.state == "thinking":
            accent = QtGui.QColor("#38BDF8")
            accent2 = QtGui.QColor("#6366F1")
        elif self.state == "error":
            accent = QtGui.QColor("#F59E0B")
            accent2 = QtGui.QColor("#EF4444")
        else:
            accent = QtGui.QColor("#3B82F6")
            accent2 = QtGui.QColor("#6366F1")

        # Soft ambient glow (stays well inside 88x88 bounds so it never clips)
        glow_r = 34.0 + (4.0 * pulse if self.state == "thinking" else 2.0 * pulse)
        glow = QtGui.QRadialGradient(cx, cy, glow_r)
        c_glow = QtGui.QColor(accent)
        c_glow.setAlpha(int(75 + (45 if self._hovered else 0) + 35 * pulse))
        glow.setColorAt(0.0, c_glow)
        c_zero = QtGui.QColor(accent)
        c_zero.setAlpha(0)
        glow.setColorAt(1.0, c_zero)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QtCore.QPointF(cx, cy), glow_r, glow_r)

        # Dark glass outer ring
        orb_r = 25.0 + (1.2 if self._hovered else 0.0)
        ring_grad = QtGui.QLinearGradient(cx - orb_r, cy - orb_r, cx + orb_r, cy + orb_r)
        ring_grad.setColorAt(0.0, QtGui.QColor("#1E2433"))
        ring_grad.setColorAt(1.0, QtGui.QColor("#0B0D13"))
        p.setBrush(ring_grad)
        border_col = QtGui.QColor(accent)
        border_col.setAlpha(180 if self._hovered or self.state == "thinking" else 110)
        p.setPen(QtGui.QPen(border_col, 1.6))
        p.drawEllipse(QtCore.QPointF(cx, cy), orb_r, orb_r)

        # Crisp vector rounded Losange core
        s = 13.0
        losange = QtGui.QPainterPath()
        losange.moveTo(cx, cy - s)
        losange.quadTo(cx + s * 0.28, cy - s * 0.28, cx + s, cy)
        losange.quadTo(cx + s * 0.28, cy + s * 0.28, cx, cy + s)
        losange.quadTo(cx - s * 0.28, cy + s * 0.28, cx - s, cy)
        losange.quadTo(cx - s * 0.28, cy - s * 0.28, cx, cy - s)
        losange.closeSubpath()

        core_grad = QtGui.QLinearGradient(cx - s, cy - s, cx + s, cy + s)
        core_grad.setColorAt(0.0, accent)
        core_grad.setColorAt(1.0, accent2)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(core_grad)
        p.drawPath(losange)

        # Subtle inner specular highlight dot
        p.setBrush(QtGui.QColor(255, 255, 255, 190))
        p.drawEllipse(QtCore.QPointF(cx, cy), 2.3, 2.3)


class ConnectionDialog(QtWidgets.QDialog):
    def __init__(self, parent: QtWidgets.QWidget, conf: dict):
        super().__init__(parent)
        self.conf = conf
        self.setWindowTitle("KYRO Connection")
        self.setFixedWidth(360)
        self.setWindowFlags(
            QtCore.Qt.WindowType.Dialog
            | QtCore.Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        card = QtWidgets.QFrame()
        card.setStyleSheet(
            """
            QFrame {
                background-color: #10131A;
                border: 1px solid rgba(255,255,255,0.12);
                border-radius: 16px;
                color: #F3F4F6;
                font-family: 'Segoe UI Variable', 'Segoe UI', sans-serif;
            }
            QLabel { border: none; background: transparent; }
            QLineEdit {
                background-color: #181C26;
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 10px;
                padding: 8px 11px;
                color: #F3F4F6;
                font-size: 12px;
            }
            QLineEdit:focus { border: 1px solid #3B82F6; }
            QPushButton {
                background-color: #1E2433;
                border: none;
                border-radius: 9px;
                padding: 7px 14px;
                color: #E5E7EB;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #283044; }
            QPushButton#primary { background-color: #3B82F6; color: #FFFFFF; }
            QPushButton#primary:hover { background-color: #2563EB; }
            """
        )
        outer.addWidget(card)

        lay = QtWidgets.QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)

        title = QtWidgets.QLabel("Remote Server (Optional)")
        title.setStyleSheet("font-size: 14px; font-weight: 700;")
        lay.addWidget(title)

        hint = QtWidgets.QLabel("Leave empty to run KYRO directly on this PC.")
        hint.setStyleSheet("font-size: 11px; color: #9CA3AF;")
        lay.addWidget(hint)

        self.url_in = QtWidgets.QLineEdit(conf.get("server_url", ""))
        self.url_in.setPlaceholderText("http://100.x.x.x:8766")
        lay.addWidget(self.url_in)

        self.tok_in = QtWidgets.QLineEdit(conf.get("server_token", ""))
        self.tok_in.setPlaceholderText("Bearer token (optional)")
        self.tok_in.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        lay.addWidget(self.tok_in)

        row = QtWidgets.QHBoxLayout()
        row.addStretch()
        btn_cancel = QtWidgets.QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QtWidgets.QPushButton("Save")
        btn_save.setObjectName("primary")
        btn_save.clicked.connect(self._save)
        row.addWidget(btn_cancel)
        row.addWidget(btn_save)
        lay.addLayout(row)

    def _save(self) -> None:
        self.conf["server_url"] = self.url_in.text().strip()
        self.conf["server_token"] = self.tok_in.text().strip()
        save_companion_conf(self.conf)
        self.accept()


class CommandPanel(QtWidgets.QWidget):
    state_changed = QtCore.Signal(str)
    reply_ready = QtCore.Signal(str, bool)

    def __init__(self, conf: dict):
        super().__init__()
        self.conf = conf
        self._busy = False

        self.setFixedWidth(430)
        self.setWindowFlags(
            QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
            | QtCore.Qt.WindowType.Tool
        )
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.reply_ready.connect(self._on_reply)

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)

        self.card = QtWidgets.QFrame()
        self.card.setObjectName("card")
        shadow = QtWidgets.QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QtGui.QColor(0, 0, 0, 150))
        self.card.setGraphicsEffect(shadow)

        self.card.setStyleSheet(
            """
            QFrame#card {
                background-color: rgba(14, 17, 24, 246);
                border: 1px solid rgba(255, 255, 255, 0.10);
                border-radius: 20px;
                font-family: 'Segoe UI Variable', 'Segoe UI', sans-serif;
            }
            QLabel { border: none; background: transparent; color: #F3F4F6; }
            QComboBox {
                background-color: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 10px;
                padding: 4px 10px;
                color: #E5E7EB;
                font-size: 11px;
                font-weight: 600;
            }
            QComboBox:hover {
                background-color: rgba(255, 255, 255, 0.10);
            }
            QComboBox::drop-down { border: none; width: 18px; }
            QComboBox QAbstractItemView {
                background-color: #151923;
                color: #F3F4F6;
                border: 1px solid rgba(255,255,255,0.12);
                border-radius: 10px;
                selection-background-color: rgba(59,130,246,0.35);
                padding: 4px;
                outline: 0;
            }
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical {
                width: 5px; background: transparent;
            }
            QScrollBar::handle:vertical {
                background: rgba(255,255,255,0.14);
                border-radius: 2px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QLineEdit {
                background-color: transparent;
                border: none;
                color: #F9FAFB;
                font-size: 13px;
                padding: 4px 2px;
            }
            QPushButton#iconBtn {
                background: transparent;
                border: none;
                border-radius: 8px;
                color: #9CA3AF;
                font-size: 13px;
                padding: 4px 7px;
            }
            QPushButton#iconBtn:hover {
                background-color: rgba(255,255,255,0.08);
                color: #F3F4F6;
            }
            QPushButton#sendBtn {
                background-color: #3B82F6;
                border: none;
                border-radius: 13px;
                color: #FFFFFF;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton#sendBtn:hover { background-color: #2563EB; }
            QPushButton#sendBtn:disabled { background-color: #1E293B; color: #64748B; }
            """
        )
        outer.addWidget(self.card)

        root = QtWidgets.QVBoxLayout(self.card)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # Minimal top bar: status dot + KYRO + model selector + close
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(8)

        self.dot = QtWidgets.QLabel("●")
        self.dot.setStyleSheet("color: #3B82F6; font-size: 10px;")
        top.addWidget(self.dot)

        brand = QtWidgets.QLabel("KYRO")
        brand.setStyleSheet("font-size: 13px; font-weight: 700; letter-spacing: 0.5px;")
        top.addWidget(brand)

        self.status_lbl = QtWidgets.QLabel("Ready")
        self.status_lbl.setStyleSheet("color: #6B7280; font-size: 11px;")
        top.addWidget(self.status_lbl)

        top.addStretch()

        self.model_box = QtWidgets.QComboBox()
        for label, mid in MODELS:
            self.model_box.addItem(label, mid)
        saved_model = self.conf.get("model") or "gemini-4-hydrogen-medium"
        idx = self.model_box.findData(saved_model)
        if idx >= 0:
            self.model_box.setCurrentIndex(idx)
        self.model_box.currentIndexChanged.connect(self._on_model_changed)
        top.addWidget(self.model_box)

        btn_close = QtWidgets.QPushButton("✕")
        btn_close.setObjectName("iconBtn")
        btn_close.setFixedSize(26, 26)
        btn_close.clicked.connect(self.hide)
        top.addWidget(btn_close)

        root.addLayout(top)

        # Scrollable chat area (hidden until first message for ultra-clean Spotlight feel)
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setMaximumHeight(280)
        self.scroll.setVisible(False)

        self.msg_container = QtWidgets.QWidget()
        self.msg_container.setStyleSheet("background: transparent;")
        self.msg_layout = QtWidgets.QVBoxLayout(self.msg_container)
        self.msg_layout.setContentsMargins(0, 4, 4, 4)
        self.msg_layout.setSpacing(8)
        self.msg_layout.addStretch()
        self.scroll.setWidget(self.msg_container)
        root.addWidget(self.scroll)

        # Sleek pill input bar
        composer = QtWidgets.QFrame()
        composer.setStyleSheet(
            """
            QFrame {
                background-color: #171B24;
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 16px;
            }
            """
        )
        comp_lay = QtWidgets.QHBoxLayout(composer)
        comp_lay.setContentsMargins(12, 6, 6, 6)
        comp_lay.setSpacing(8)

        self.input = QtWidgets.QLineEdit()
        self.input.setPlaceholderText("Ask KYRO anything...")
        self.input.returnPressed.connect(self._send)
        comp_lay.addWidget(self.input)

        self.send_btn = QtWidgets.QPushButton("↑")
        self.send_btn.setObjectName("sendBtn")
        self.send_btn.setFixedSize(28, 28)
        self.send_btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.send_btn.clicked.connect(self._send)
        comp_lay.addWidget(self.send_btn)

        root.addWidget(composer)

    def _on_model_changed(self) -> None:
        self.conf["model"] = self.model_box.currentData()
        save_companion_conf(self.conf)

    def _add_bubble(self, text: str, is_user: bool) -> None:
        if not self.scroll.isVisible():
            self.scroll.setVisible(True)

        row = QtWidgets.QHBoxLayout()
        lbl = QtWidgets.QLabel(text)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
        if is_user:
            lbl.setStyleSheet(
                """
                background-color: #2563EB;
                color: #FFFFFF;
                border-radius: 13px;
                padding: 8px 12px;
                font-size: 12.5px;
                """
            )
            row.addStretch()
            row.addWidget(lbl, 0)
        else:
            lbl.setStyleSheet(
                """
                background-color: rgba(255, 255, 255, 0.05);
                color: #E5E7EB;
                border-radius: 13px;
                padding: 9px 12px;
                font-size: 12.5px;
                """
            )
            row.addWidget(lbl, 1)

        # Insert before trailing stretch
        self.msg_layout.insertLayout(self.msg_layout.count() - 1, row)
        self.adjustSize()
        QtCore.QTimer.singleShot(
            20,
            lambda: self.scroll.verticalScrollBar().setValue(
                self.scroll.verticalScrollBar().maximum()
            ),
        )

    def _set_busy(self, busy: bool, status: str, dot_color: str, mascot_state: str) -> None:
        self._busy = busy
        self.send_btn.setEnabled(not busy)
        self.input.setEnabled(not busy)
        self.status_lbl.setText(status)
        self.dot.setStyleSheet(f"color: {dot_color}; font-size: 10px;")
        self.state_changed.emit(mascot_state)

    def _send(self) -> None:
        if self._busy:
            return
        prompt = self.input.text().strip()
        if not prompt:
            return
        self.input.clear()
        self._add_bubble(prompt, is_user=True)
        self._set_busy(True, "Thinking...", "#38BDF8", "thinking")

        model = self.model_box.currentData()
        server_url = (self.conf.get("server_url") or "").strip().rstrip("/")
        token = (self.conf.get("server_token") or "").strip()

        def worker() -> None:
            # 1) Try remote/configured KYRO server if set (or local bridge if running)
            target_url = server_url or "http://127.0.0.1:8766"
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            try:
                with httpx.Client(timeout=120.0) as client:
                    r = client.post(
                        f"{target_url}/api/mobile/chat",
                        headers=headers,
                        json={"message": prompt, "model": model},
                    )
                    if r.status_code == 200:
                        data = r.json()
                        if data.get("ok"):
                            self.reply_ready.emit(data.get("reply") or "Done.", True)
                            return
                        self.reply_ready.emit(data.get("error") or "Agent error.", False)
                        return
                    elif server_url:
                        self.reply_ready.emit(f"Server error HTTP {r.status_code}", False)
                        return
            except Exception as e:
                if server_url:
                    self.reply_ready.emit(f"Connection failed: {e}", False)
                    return

            # 2) Standalone direct local `agy` CLI execution
            bin_path = find_agy_binary()
            if not bin_path:
                self.reply_ready.emit(
                    "Antigravity CLI (agy) not found on this PC. Install agy or set a remote server (right-click mascot -> Connection).",
                    False,
                )
                return

            cmd = [bin_path, "-p", prompt]
            if model:
                cmd.extend(["--model", model])
            kwargs = {
                "stdout": subprocess.PIPE,
                "stderr": subprocess.PIPE,
                "text": True,
                "encoding": "utf-8",
                "errors": "replace",
                "cwd": str(WORKSPACE_DIR if WORKSPACE_DIR.exists() else BASE_DIR),
                "timeout": 180,
            }
            if os.name == "nt":
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            try:
                res = subprocess.run(cmd, **kwargs)
                out = (res.stdout or "").strip() or (res.stderr or "").strip() or "Done."
                self.reply_ready.emit(out, res.returncode == 0)
            except subprocess.TimeoutExpired:
                self.reply_ready.emit("Timeout after 180s.", False)
            except Exception as e:
                self.reply_ready.emit(str(e), False)

        threading.Thread(target=worker, daemon=True).start()

    @QtCore.Slot(str, bool)
    def _on_reply(self, text: str, ok: bool) -> None:
        self._add_bubble(text, is_user=False)
        if ok:
            self._set_busy(False, "Ready", "#3B82F6", "idle")
        else:
            self._set_busy(False, "Error", "#F59E0B", "error")
        self.input.setFocus()


class KyroCompanionApp:
    def __init__(self):
        QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(
            QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        self.app = QtWidgets.QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.conf = load_companion_conf()

        self.mascot = MascotWidget(self.conf)
        self.panel = CommandPanel(self.conf)

        self.mascot.clicked.connect(self.toggle_panel)
        self.mascot.settings_requested.connect(self.open_connection)
        self.mascot.quit_requested.connect(self.app.quit)
        self.panel.state_changed.connect(self.mascot.set_state)

        self._place_mascot()
        self.mascot.show()

    def _place_mascot(self) -> None:
        screen = self.app.primaryScreen().availableGeometry()
        px = self.conf.get("pos_x")
        py = self.conf.get("pos_y")
        if isinstance(px, int) and isinstance(py, int):
            x = max(screen.left(), min(px, screen.right() - self.mascot.width()))
            y = max(screen.top(), min(py, screen.bottom() - self.mascot.height()))
        else:
            x = screen.right() - self.mascot.width() - 28
            y = screen.bottom() - self.mascot.height() - 28
        self.mascot.move(x, y)

    def toggle_panel(self) -> None:
        if self.panel.isVisible():
            self.panel.hide()
            return
        self.panel.adjustSize()
        screen = self.app.primaryScreen().availableGeometry()
        mx, my = self.mascot.x(), self.mascot.y()
        pw, ph = self.panel.width(), self.panel.height()

        x = max(screen.left() + 8, min(mx + self.mascot.width() - pw, screen.right() - pw - 8))
        y = my - ph - 6
        if y < screen.top() + 8:
            y = my + self.mascot.height() + 6
        self.panel.move(x, y)
        self.panel.show()
        self.panel.activateWindow()
        self.panel.input.setFocus()

    def open_connection(self) -> None:
        dlg = ConnectionDialog(self.mascot, self.conf)
        dlg.exec()

    def run(self) -> int:
        return self.app.exec()


def main():
    app = KyroCompanionApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()
