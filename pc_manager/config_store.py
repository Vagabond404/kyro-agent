"""
config_store.py - Persistent configuration & Windows startup management
for Antigravity PC Manager & Remote Bridge.
"""

import json
import os
import secrets
import sys
from pathlib import Path
from typing import Any, Dict, List

IS_WINDOWS = (os.name == "nt")
if getattr(sys, "frozen", False):
    _exe_dir = Path(sys.executable).resolve().parent
    BASE_DIR = _exe_dir.parent if (_exe_dir.name.lower() == "bin" and (_exe_dir.parent / "bot.py").is_file()) else _exe_dir
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
PC_MANAGER_CONFIG_FILE = Path.home() / ".antigravity_pc_manager.json"

DEFAULT_WHITELIST = [
    "python", "python3", "pip", "pytest", "node", "npm", "npx", "git",
    "dir", "ls", "cat", "type", "echo", "pwd", "whoami", "hostname",
    "where", "which", "findstr", "rg", "agy", "tailscale",
]

DEFAULT_BLOCKLIST = [
    "format ", "diskpart", "bcdedit", "shutdown", "restart-computer",
    "reg delete", "rm -rf /", "del /f /s /q c:\\", "rd /s /q c:\\",
    "cipher /w", "mkfs", "dd if=",
]


def _default_config() -> Dict[str, Any]:
    default_ws = str((BASE_DIR / "workspace").resolve())
    return {
        "language": "fr",
        "setup_completed": False,
        "active_target": "",  # "" (unset) | "local" | "remote:<alias>"
        "agent_dir": str(BASE_DIR),
        "agent_workspace": default_ws,
        "pc_access_enabled": False,
        "pc_folders": [],
        "bridge_enabled": True,
        "bridge_port": 8765,
        "bind_mode": "all",  # "all" | "tailscale" | "lan"
        "bridge_token": secrets.token_urlsafe(32),
        "webhook_enabled": False,
        "webhook_token": secrets.token_urlsafe(24),
        "allowed_folders": [default_ws],
        "allow_read": True,
        "allow_write": True,
        "allow_delete": False,
        "allow_exec": True,
        "allow_exec_workspace": True,
        "allow_exec_pc": False,
        "allow_screenshot": False,
        "allow_gui_control": False,
        "exec_policy": "blocklist",  # "whitelist" | "blocklist" | "full"
        "exec_whitelist": list(DEFAULT_WHITELIST),
        "exec_blocklist": list(DEFAULT_BLOCKLIST),
        "allowed_remote_ips": [],
        "remote_servers": [],
        "start_minimized": False,
    }


def load_pc_config() -> Dict[str, Any]:
    defaults = _default_config()
    if PC_MANAGER_CONFIG_FILE.is_file():
        try:
            data = json.loads(PC_MANAGER_CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                merged = {**defaults, **data}
                if not merged.get("bridge_token"):
                    merged["bridge_token"] = secrets.token_urlsafe(32)
                return merged
        except Exception:
            pass
    save_pc_config(defaults)
    return defaults


def save_pc_config(cfg: Dict[str, Any]) -> bool:
    try:
        tmp = PC_MANAGER_CONFIG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(PC_MANAGER_CONFIG_FILE)
        return True
    except Exception:
        return False


def regenerate_token() -> str:
    cfg = load_pc_config()
    new_tok = secrets.token_urlsafe(32)
    cfg["bridge_token"] = new_tok
    save_pc_config(cfg)
    return new_tok


# --- Windows Startup (Registry HKCU\...\Run) ---
STARTUP_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_VALUE_NAME = "AntigravityPCManager"


def get_startup_enabled() -> bool:
    if not IS_WINDOWS:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, STARTUP_VALUE_NAME)
            return True
    except Exception:
        return False


def set_startup_enabled(enabled: bool, headless: bool = False) -> Dict[str, Any]:
    if not IS_WINDOWS:
        return {"ok": False, "error": "Windows Registry startup is only supported on Windows."}
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                pythonw = Path(sys.executable).with_name("pythonw.exe")
                exe = str(pythonw) if pythonw.is_file() else sys.executable
                app_script = str((BASE_DIR / "pc_manager" / "app.py").resolve())
                flag = " --headless" if headless else ""
                cmd = f'"{exe}" "{app_script}"{flag}'
                winreg.SetValueEx(key, STARTUP_VALUE_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_VALUE_NAME)
                except FileNotFoundError:
                    pass
        return {"ok": True, "enabled": enabled}
    except Exception as e:
        return {"ok": False, "error": str(e)}
