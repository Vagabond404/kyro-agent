#!/usr/bin/env python3
"""
kyro_companion.pyw - KYRO Windows Companion (Losange)
- Matte, restrained English UI with Light & Dark themes
- Frameless, always-on-top draggable Losange mascot (upright, no mouth, no spin)
- 3 fixed calm state colors (user primary color, light blue listening, amber alert)
- Runs quietly in the background with instant interactive panel on click
- Easy ON/OFF toggles: UIA Control, Screen Access, Telegram Forward, Theme
- Built-in native `agy mic-serve` launcher (zero external API cost)
"""

import json
import math
import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont

import httpx

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import find_agy_binary
from pc_manager.config_store import load_pc_config, save_pc_config

COMPANION_CONF = Path.home() / ".kyro_companion.json"
TRANSPARENT_KEY = "#010203"

THEMES = {
    "dark": {
        "surface": "#13161C",
        "surface2": "#1A1E26",
        "input": "#0C0E12",
        "border": "#252A34",
        "text": "#F3F4F6",
        "muted": "#9CA3AF",
        "btn_bg": "#1A1E26",
        "danger_text": "#F59E0B",
    },
    "light": {
        "surface": "#FFFFFF",
        "surface2": "#F3F4F6",
        "input": "#F8FAFC",
        "border": "#E5E7EB",
        "text": "#111827",
        "muted": "#6B7280",
        "btn_bg": "#F3F4F6",
        "danger_text": "#B45309",
    },
}

SWATCHES = ["#2563EB", "#475569", "#0D9488", "#4F46E5", "#374151"]

STATE_LABELS = {
    "idle": "Ready",
    "listening": "Microphone active",
    "thinking": "Processing...",
    "working": "Running task...",
    "approval": "Attention required",
}


def load_companion_conf() -> dict:
    defaults = {
        "server_url": "http://127.0.0.1:8766",
        "server_token": "",
        "send_telegram": False,
        "theme": "dark",
        "mascot_color": "#2563EB",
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


class KyroCompanion:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("KYRO Companion")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        if os.name == "nt":
            self.root.attributes("-transparentcolor", TRANSPARENT_KEY)
        self.root.configure(bg=TRANSPARENT_KEY)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.size = 82
        self.root.geometry(f"{self.size}x{self.size}+{sw - 116}+{sh - 156}")

        self.canvas = tk.Canvas(
            self.root, width=self.size, height=self.size,
            bg=TRANSPARENT_KEY, highlightthickness=0, cursor="hand2"
        )
        self.canvas.pack()

        self.state = "idle"
        self.phase = 0.0
        self._drag_origin = None
        self._dragged = False
        self.panel = None
        self.mic_proc = None
        self.conf = load_companion_conf()

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", lambda e: self._toggle_panel())

        self._animate()

    def _theme(self) -> dict:
        return THEMES.get(self.conf.get("theme", "dark"), THEMES["dark"])

    def _mascot_color(self) -> str:
        if self.state == "listening":
            return "#38BDF8"
        if self.state == "approval":
            return "#D97706"
        return self.conf.get("mascot_color") or "#2563EB"

    def _draw_losange(self):
        c = self.canvas
        c.delete("all")
        fill_col = self._mascot_color()
        cx = self.size / 2
        bob = math.sin(self.phase) * (2.2 if self.state in ("idle", "working") else 0.8)
        cy = self.size / 2 + bob

        # Subtle concentric pulse only when active (no spinning, no mouth)
        if self.state in ("listening", "working", "approval"):
            p = (math.sin(self.phase * 2.0) + 1.0) / 2.0
            r_out = 26 + p * 9
            pts_a = [cx, cy - r_out, cx + r_out, cy, cx, cy + r_out, cx - r_out, cy]
            c.create_polygon(pts_a, outline=fill_col, fill="", width=2, smooth=True)

        # Upright rounded diamond
        r = 26 if self.state != "listening" else 26 + math.sin(self.phase * 2.4) * 1.4
        pts = [cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy]
        c.create_polygon(pts, fill=fill_col, outline=fill_col, width=1, smooth=True)

        if self.state == "thinking":
            for dx, off in ((-9, 0), (0, 1.0), (9, 2.0)):
                dy = math.sin(self.phase * 3.2 + off) * 2.6
                c.create_oval(cx + dx - 2.6, cy + dy - 2.6, cx + dx + 2.6, cy + dy + 2.6, fill="#FFFFFF", outline="")
        elif self.state == "approval":
            c.create_rectangle(cx - 2.2, cy - 10, cx + 2.2, cy + 2.5, fill="#FFFFFF", outline="")
            c.create_oval(cx - 2.5, cy + 5.5, cx + 2.5, cy + 10.5, fill="#FFFFFF", outline="")
        else:
            blink = (self.state in ("idle", "working") and (self.phase % 14.0) > 13.5)
            eh = 1.4 if blink else (7.5 if self.state == "listening" else 6.0)
            for dx in (-6.5, 6.5):
                c.create_rectangle(cx + dx - 2.6, cy - eh, cx + dx + 2.6, cy + eh, fill="#FFFFFF", outline="")

    def _animate(self):
        self.phase += 0.13
        self._draw_losange()
        self.root.after(40, self._animate)

    def _on_press(self, event):
        self._drag_origin = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())
        self._dragged = False

    def _on_drag(self, event):
        if not self._drag_origin:
            return
        nx = event.x_root - self._drag_origin[0]
        ny = event.y_root - self._drag_origin[1]
        self.root.geometry(f"+{nx}+{ny}")
        self._dragged = True
        if self.panel and self.panel.winfo_exists():
            self._position_panel()

    def _on_release(self, _event):
        if not self._dragged:
            self._toggle_panel()
        self._drag_origin = None

    def _position_panel(self):
        if not self.panel or not self.panel.winfo_exists():
            return
        pw, ph = 360, 390
        ox = self.root.winfo_x()
        oy = self.root.winfo_y()
        sw = self.root.winfo_screenwidth()
        x = max(12, min(ox - pw + self.size, sw - pw - 12))
        y = max(12, oy - ph - 8)
        self.panel.geometry(f"{pw}x{ph}+{x}+{y}")

    def _toggle_panel(self):
        if self.panel and self.panel.winfo_exists():
            self.panel.destroy()
            self.panel = None
            return
        self._open_panel()

    def _reopen_panel(self):
        if self.panel and self.panel.winfo_exists():
            self.panel.destroy()
            self.panel = None
            self._open_panel()

    def _open_panel(self):
        t = self._theme()
        p = tk.Toplevel(self.root)
        p.title("KYRO Companion")
        p.overrideredirect(True)
        p.attributes("-topmost", True)
        p.configure(bg=t["surface"], highlightbackground=t["border"], highlightthickness=1)
        self.panel = p
        self._position_panel()

        f_title = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        f_body = tkfont.Font(family="Segoe UI", size=9)
        f_small = tkfont.Font(family="Segoe UI", size=8)

        # Header
        hdr = tk.Frame(p, bg=t["surface"])
        hdr.pack(fill="x", padx=14, pady=(12, 4))
        tk.Label(hdr, text="KYRO", bg=t["surface"], fg=t["text"], font=f_title).pack(side="left")
        theme_lbl = "Light" if self.conf.get("theme") == "dark" else "Dark"
        tk.Button(hdr, text=theme_lbl, bg=t["surface2"], fg=t["muted"], bd=0, padx=8, pady=2, font=f_small, command=self._toggle_theme, cursor="hand2").pack(side="right", padx=(6, 0))
        tk.Button(hdr, text="×", bg=t["surface"], fg=t["muted"], bd=0, font=f_title, command=p.destroy, cursor="hand2").pack(side="right")

        self.status_lbl = tk.Label(p, text=STATE_LABELS.get(self.state, "Ready"), bg=t["surface"], fg=t["muted"], font=f_small, anchor="w")
        self.status_lbl.pack(fill="x", padx=14)

        # Output log
        self.reply_box = tk.Text(
            p, height=7, bg=t["input"], fg=t["text"], insertbackground=t["text"],
            bd=0, wrap="word", font=f_body, padx=10, pady=8,
            highlightbackground=t["border"], highlightthickness=1
        )
        self.reply_box.pack(fill="both", expand=True, padx=14, pady=10)
        self.reply_box.insert("end", "Ready. Type a command, inspect active UI elements, or start native mic-serve.\n")
        self.reply_box.configure(state="disabled")

        # Composer
        in_row = tk.Frame(p, bg=t["surface"])
        in_row.pack(fill="x", padx=14, pady=(0, 8))
        self.entry = tk.Entry(
            in_row, bg=t["input"], fg=t["text"], insertbackground=t["text"],
            bd=0, font=f_body, highlightbackground=t["border"], highlightthickness=1
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 6))
        self.entry.bind("<Return>", lambda e: self._send_prompt())
        tk.Button(
            in_row, text="Send", bg=self.conf.get("mascot_color", "#2563EB"),
            fg="#FFFFFF", bd=0, padx=12, pady=5, font=f_small,
            command=self._send_prompt, cursor="hand2"
        ).pack(side="right")

        # Permission toggles
        pc_cfg = load_pc_config()
        self.gui_var = tk.BooleanVar(value=bool(pc_cfg.get("allow_gui_control", False)))
        self.shot_var = tk.BooleanVar(value=bool(pc_cfg.get("allow_screenshot", False)))
        self.tg_var = tk.BooleanVar(value=bool(self.conf.get("send_telegram", False)))

        opts = tk.Frame(p, bg=t["surface"])
        opts.pack(fill="x", padx=14, pady=(0, 6))
        for label, var, cmd in (
            ("UIA Control", self.gui_var, self._save_gui_toggle),
            ("Screen", self.shot_var, self._save_shot_toggle),
            ("Telegram", self.tg_var, self._save_tg_toggle),
        ):
            tk.Checkbutton(
                opts, text=label, variable=var,
                bg=t["surface"], fg=t["text"], selectcolor=t["surface2"],
                activebackground=t["surface"], activeforeground=t["text"],
                font=f_small, command=cmd
            ).pack(side="left", padx=(0, 8))

        # Swatches row
        sw_row = tk.Frame(p, bg=t["surface"])
        sw_row.pack(fill="x", padx=14, pady=(0, 8))
        tk.Label(sw_row, text="Color", bg=t["surface"], fg=t["muted"], font=f_small).pack(side="left", padx=(0, 8))
        for hx in SWATCHES:
            active = (hx.lower() == (self.conf.get("mascot_color") or "#2563EB").lower())
            tk.Button(
                sw_row, bg=hx, width=2, height=1, bd=1 if active else 0,
                relief="solid" if active else "flat",
                command=lambda c=hx: self._set_color(c), cursor="hand2"
            ).pack(side="left", padx=2)

        # Action bar
        btns = tk.Frame(p, bg=t["surface"])
        btns.pack(fill="x", padx=14, pady=(0, 12))
        mic_text = "Stop mic" if self._mic_running() else "mic-serve"
        self.mic_btn = tk.Button(btns, text=mic_text, bg=t["btn_bg"], fg=t["text"], bd=0, padx=8, pady=5, font=f_small, command=self._toggle_mic, cursor="hand2")
        self.mic_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))
        tk.Button(btns, text="Inspect UIA", bg=t["btn_bg"], fg=t["text"], bd=0, padx=8, pady=5, font=f_small, command=self._inspect_uia, cursor="hand2").pack(side="left", padx=(0, 4))
        tk.Button(btns, text="Settings", bg=t["btn_bg"], fg=t["text"], bd=0, padx=8, pady=5, font=f_small, command=self._open_settings, cursor="hand2").pack(side="left", padx=(0, 4))
        tk.Button(btns, text="Quit", bg=t["btn_bg"], fg=t["danger_text"], bd=0, padx=8, pady=5, font=f_small, command=self._quit, cursor="hand2").pack(side="right")

        self.entry.focus_set()

    def _toggle_theme(self):
        self.conf["theme"] = "light" if self.conf.get("theme") == "dark" else "dark"
        save_companion_conf(self.conf)
        self._reopen_panel()

    def _set_color(self, hx: str):
        self.conf["mascot_color"] = hx
        save_companion_conf(self.conf)
        self._reopen_panel()

    def _append_reply(self, text: str):
        if not self.panel or not self.panel.winfo_exists():
            return
        self.reply_box.configure(state="normal")
        self.reply_box.insert("end", text + "\n\n")
        self.reply_box.see("end")
        self.reply_box.configure(state="disabled")

    def _set_state(self, st: str):
        self.state = st
        if self.panel and self.panel.winfo_exists():
            self.status_lbl.configure(text=STATE_LABELS.get(st, "Ready"))

    def _send_prompt(self):
        msg = self.entry.get().strip()
        if not msg:
            return
        self.entry.delete(0, "end")
        self._append_reply(f"You: {msg}")
        self._set_state("thinking")

        def worker():
            url = (self.conf.get("server_url") or "http://127.0.0.1:8766").rstrip("/")
            token = self.conf.get("server_token") or ""
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            try:
                with httpx.Client(timeout=120.0) as client:
                    r = client.post(
                        f"{url}/api/mobile/chat",
                        headers=headers,
                        json={"message": msg, "send_telegram": bool(self.tg_var.get())},
                    )
                    data = r.json()
                    if r.status_code == 200 and data.get("ok"):
                        reply = data.get("reply") or "Done."
                        self.root.after(0, lambda: (self._append_reply(f"KYRO: {reply}"), self._set_state("idle")))
                    else:
                        err = data.get("error") or data.get("detail") or f"HTTP {r.status_code}"
                        self.root.after(0, lambda: (self._append_reply(f"Error: {err}"), self._set_state("approval")))
            except Exception as e:
                self.root.after(0, lambda: (self._append_reply(f"Connection failed: {e}"), self._set_state("approval")))

        threading.Thread(target=worker, daemon=True).start()

    def _save_gui_toggle(self):
        cfg = load_pc_config()
        cfg["allow_gui_control"] = bool(self.gui_var.get())
        save_pc_config(cfg)
        self._append_reply("UIA Control " + ("enabled." if self.gui_var.get() else "disabled."))

    def _save_shot_toggle(self):
        cfg = load_pc_config()
        cfg["allow_screenshot"] = bool(self.shot_var.get())
        save_pc_config(cfg)
        self._append_reply("Screen access " + ("enabled." if self.shot_var.get() else "disabled."))

    def _save_tg_toggle(self):
        self.conf["send_telegram"] = bool(self.tg_var.get())
        save_companion_conf(self.conf)

    def _inspect_uia(self):
        self._set_state("working")

        def worker():
            try:
                from pc_manager import ui_automation as uia
                snap = uia.snapshot_ui_tree(max_elements=15, max_depth=4)
                if not snap.get("ok"):
                    txt = f"UIA: {snap.get('error', 'unavailable')}"
                else:
                    lines = [f"Window: {snap.get('window', '?')} ({snap.get('count', 0)} elements)"]
                    for el in (snap.get("elements") or [])[:10]:
                        lines.append(f"- [{el.get('role')}] {el.get('name') or el.get('automation_id')} @ {el.get('center')}")
                    txt = "\n".join(lines)
                self.root.after(0, lambda: (self._append_reply(txt), self._set_state("idle")))
            except Exception as e:
                self.root.after(0, lambda: (self._append_reply(f"UIA error: {e}"), self._set_state("approval")))

        threading.Thread(target=worker, daemon=True).start()

    def _mic_running(self) -> bool:
        return self.mic_proc is not None and self.mic_proc.poll() is None

    def _toggle_mic(self):
        if self._mic_running():
            try:
                self.mic_proc.terminate()
            except Exception:
                pass
            self.mic_proc = None
            self.mic_btn.configure(text="mic-serve")
            self._set_state("idle")
            return

        bin_path = find_agy_binary()
        if not bin_path:
            self._append_reply("Error: `agy` binary not found on this PC.")
            self._set_state("approval")
            return
        try:
            kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
            if os.name == "nt":
                kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            self.mic_proc = subprocess.Popen([bin_path, "mic-serve", "--addr", "127.0.0.1:4713"], **kwargs)
            self.mic_btn.configure(text="Stop mic")
            self._set_state("listening")
            self._append_reply("agy mic-serve listening on 127.0.0.1:4713.")
        except Exception as e:
            self._append_reply(f"mic-serve error: {e}")
            self._set_state("approval")

    def _open_settings(self):
        t = self._theme()
        s = tk.Toplevel(self.root)
        s.title("KYRO Server Settings")
        s.geometry("360x190")
        s.attributes("-topmost", True)
        s.configure(bg=t["surface"])
        tk.Label(s, text="Server URL (e.g. http://100.x.y.z:8766)", bg=t["surface"], fg=t["muted"]).pack(anchor="w", padx=14, pady=(14, 2))
        e_url = tk.Entry(s, bg=t["input"], fg=t["text"], insertbackground=t["text"], bd=0, highlightbackground=t["border"], highlightthickness=1)
        e_url.insert(0, self.conf.get("server_url", "http://127.0.0.1:8766"))
        e_url.pack(fill="x", padx=14, ipady=5)
        tk.Label(s, text="Bearer Token (kyro_server_api.py)", bg=t["surface"], fg=t["muted"]).pack(anchor="w", padx=14, pady=(10, 2))
        e_tok = tk.Entry(s, bg=t["input"], fg=t["text"], insertbackground=t["text"], bd=0, show="*", highlightbackground=t["border"], highlightthickness=1)
        e_tok.insert(0, self.conf.get("server_token", ""))
        e_tok.pack(fill="x", padx=14, ipady=5)

        def save():
            self.conf["server_url"] = e_url.get().strip()
            self.conf["server_token"] = e_tok.get().strip()
            save_companion_conf(self.conf)
            s.destroy()

        tk.Button(s, text="Save", bg=self.conf.get("mascot_color", "#2563EB"), fg="#FFFFFF", bd=0, padx=16, pady=6, command=save).pack(pady=14)

    def _quit(self):
        if self._mic_running():
            try:
                self.mic_proc.terminate()
            except Exception:
                pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    KyroCompanion().run()
