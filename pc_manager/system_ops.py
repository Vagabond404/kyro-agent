"""
system_ops.py - Native PC operations for Antigravity PC Manager:
- Antigravity CLI (agy) install, update, version, usage quotas
- X96-Agent (bot.py) install, update, start/stop/restart, .env & settings.json sync
- Allowed folders management (synced with Bridge + X96-Agent workspace_dir/extra_dirs)
- MCP Servers management (agy mcp list/enable/disable/add/remove + mcp_config.json)
- Skills management (scan & toggle SKILL.md / SKILL.md.disabled)
- Tailscale & LAN network inspection
"""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psutil

from pc_manager.config_store import (
    BASE_DIR,
    IS_WINDOWS,
    load_pc_config,
    save_pc_config,
)


def _run_cmd_sync(args: List[str], cwd: Optional[Path] = None, timeout: float = 30.0) -> Tuple[int, str, str]:
    try:
        kwargs: Dict[str, Any] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "cwd": str(cwd or BASE_DIR),
            "timeout": timeout,
            "env": {**os.environ, "NO_COLOR": "1", "TERM": "dumb"},
        }
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        res = subprocess.run(args, **kwargs)
        return res.returncode, (res.stdout or "").strip(), (res.stderr or "").strip()
    except subprocess.TimeoutExpired:
        return 124, "", f"Timeout ({int(timeout)}s)"
    except Exception as e:
        return 1, "", str(e)


def _find_agy() -> Optional[str]:
    for name in ("agy.exe", "agy") if IS_WINDOWS else ("agy",):
        found = shutil.which(name)
        if found:
            return found
    if IS_WINDOWS:
        candidates = [
            Path(os.getenv("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe",
            Path.home() / ".local" / "bin" / "agy.exe",
        ]
    else:
        candidates = [
            Path.home() / ".local" / "bin" / "agy",
            Path("/usr/local/bin/agy"),
            Path("/usr/bin/agy"),
        ]
    for c in candidates:
        if c.is_file():
            return str(c.resolve())
    return None


# ==============================================================================
# 1. ANTIGRAVITY CLI (agy)
# ==============================================================================

_AGY_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}
_NET_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}
_TASK_STATUS: Dict[str, Any] = {"active": False, "step": "", "progress": 0, "detail": ""}


def get_runtime_task_status() -> Dict[str, Any]:
    return dict(_TASK_STATUS)


def _set_task(active: bool, step: str = "", progress: int = 0, detail: str = "") -> None:
    _TASK_STATUS["active"] = active
    _TASK_STATUS["step"] = step
    _TASK_STATUS["progress"] = max(0, min(100, int(progress)))
    _TASK_STATUS["detail"] = detail


def get_agy_status(force_refresh: bool = False) -> Dict[str, Any]:
    now = time.time()
    if not force_refresh and _AGY_CACHE["data"] and (now - _AGY_CACHE["ts"]) < 20.0:
        return _AGY_CACHE["data"]

    bin_path = _find_agy()
    if not bin_path:
        res = {"installed": False, "path": "", "version": "", "logged_in": False, "usage": []}
        _AGY_CACHE.update({"ts": now, "data": res})
        return res

    rc, out, err = _run_cmd_sync([bin_path, "--version"], timeout=5.0)
    raw = out or err
    m = re.search(r"\d+\.\d+(?:\.\d+)?", raw)
    version = m.group(0) if m else raw[:32]

    usage_rows: List[Dict[str, str]] = []
    rc_j, out_j, _ = _run_cmd_sync([bin_path, "usage", "--json"], timeout=8.0)
    if rc_j == 0 and out_j:
        try:
            parsed_j = json.loads(out_j)
            for grp in parsed_j.get("command", {}).get("data", {}).get("groups", []):
                g_name = grp.get("name", "")
                for b in grp.get("buckets", []):
                    pct = int(round(float(b.get("remaining_fraction", 1.0)) * 100))
                    usage_rows.append({
                        "group": g_name,
                        "bucket": b.get("name", ""),
                        "remaining": f"{max(0, min(100, pct))}%",
                        "reset_at": b.get("reset_time", "") or "",
                    })
        except Exception:
            pass

    if not usage_rows:
        rc_u, out_u, _ = _run_cmd_sync([bin_path, "usage"], timeout=6.0)
        if rc_u == 0 and out_u:
            for line in out_u.splitlines():
                parts = [p.strip() for p in line.split("\t")]
                if len(parts) >= 3 and parts[2].endswith("%"):
                    usage_rows.append({
                        "group": parts[0],
                        "bucket": parts[1],
                        "remaining": parts[2],
                        "reset_at": parts[3] if len(parts) >= 4 else "",
                    })

    res = {
        "installed": True,
        "path": bin_path,
        "version": version,
        "logged_in": len(usage_rows) > 0,
        "usage": usage_rows,
    }
    _AGY_CACHE.update({"ts": now, "data": res})
    return res


def launch_google_login() -> Dict[str, Any]:
    bin_path = _find_agy()
    if not bin_path:
        return {"ok": False, "error": "Antigravity CLI (agy) is not installed."}
    try:
        kwargs: Dict[str, Any] = {"cwd": str(_get_agent_dir())}
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NEW_CONSOLE
        subprocess.Popen([bin_path, "login"], **kwargs)
        return {"ok": True, "message": "Google login opened in browser/terminal."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def logout_google() -> Dict[str, Any]:
    bin_path = _find_agy()
    if not bin_path:
        return {"ok": False, "error": "Antigravity CLI (agy) is not installed."}
    rc, out, err = _run_cmd_sync([bin_path, "logout"], timeout=15.0)
    return {"ok": rc == 0, "output": (out + "\n" + err).strip(), "status": get_agy_status()}


def detect_telegram_chat_id(token: str) -> Dict[str, Any]:
    """Poll Telegram getUpdates to auto-detect the user's Telegram ID after they send /start."""
    tok = (token or "").strip()
    if not tok:
        env_data = _read_env_file(_get_agent_dir() / ".env")
        tok = (env_data.get("TELEGRAM_BOT_TOKEN") or "").strip()
    if not tok:
        return {"ok": False, "error": "Telegram Bot Token is required."}
    try:
        import httpx
        with httpx.Client(timeout=10.0) as client:
            r = client.get(f"https://api.telegram.org/bot{tok}/getUpdates", params={"limit": 20})
            data = r.json()
            if not data.get("ok"):
                return {"ok": False, "error": data.get("description", "Telegram API error")}
            results = data.get("result") or []
            for upd in reversed(results):
                msg = upd.get("message") or upd.get("edited_message") or {}
                frm = msg.get("from") or {}
                chat = msg.get("chat") or {}
                uid = frm.get("id") or chat.get("id")
                if uid:
                    return {
                        "ok": True,
                        "user_id": str(uid),
                        "username": frm.get("username") or "",
                        "first_name": frm.get("first_name") or "",
                        "text": (msg.get("text") or "")[:40],
                    }
            return {"ok": False, "waiting": True, "error": "Aucun message reçu. Envoyez /start à votre bot sur Telegram."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def test_telegram_token(token: str) -> Dict[str, Any]:
    tok = (token or "").strip()
    if not tok:
        return {"ok": False, "error": "Empty token."}
    try:
        import httpx
        with httpx.Client(timeout=8.0) as client:
            r = client.get(f"https://api.telegram.org/bot{tok}/getMe")
            data = r.json()
            if data.get("ok") and isinstance(data.get("result"), dict):
                res = data["result"]
                return {
                    "ok": True,
                    "bot_id": res.get("id"),
                    "username": res.get("username", ""),
                    "first_name": res.get("first_name", ""),
                }
            return {"ok": False, "error": data.get("description", "Invalid token")}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def install_agy_cli() -> Dict[str, Any]:
    if IS_WINDOWS:
        try:
            from updater import resilient_windows_agy_update_sync
            ok_w, msg_w = resilient_windows_agy_update_sync(None, 1800.0)
            if ok_w:
                status = get_agy_status(force_refresh=True)
                return {"ok": True, "output": msg_w, "status": status}
        except Exception:
            pass
        rc, out, err = _run_cmd_sync(
            [
                "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-Command", "irm https://antigravity.google/cli/install.ps1 | iex",
            ],
            timeout=900.0,
        )
    else:
        rc, out, err = _run_cmd_sync(
            ["bash", "-c", "curl -fsSL https://antigravity.google/cli/install.sh | bash"],
            timeout=900.0,
        )
    status = get_agy_status(force_refresh=True)
    return {
        "ok": rc == 0 or status["installed"],
        "output": (out + "\n" + err).strip(),
        "status": status,
    }


def update_agy_cli() -> Dict[str, Any]:
    bin_path = _find_agy()
    if not bin_path:
        return install_agy_cli()
    rc, out, err = _run_cmd_sync([bin_path, "update"], timeout=900.0)
    combined = (out + "\n" + err).strip()
    if IS_WINDOWS and (rc != 0 or "download interrupted" in combined.lower() or "error:" in combined.lower()):
        try:
            from updater import resilient_windows_agy_update_sync
            ok_w, msg_w = resilient_windows_agy_update_sync(bin_path, 1800.0)
            if ok_w:
                status = get_agy_status(force_refresh=True)
                return {"ok": True, "output": msg_w, "status": status}
            combined = f"{combined}\n{msg_w}".strip()
        except Exception:
            pass
    status = get_agy_status(force_refresh=True)
    return {
        "ok": rc == 0 and "download interrupted" not in combined.lower(),
        "output": combined,
        "status": status,
    }


# ==============================================================================
# 2. X96-AGENT (LOCAL TELEGRAM AGENT)
# ==============================================================================

def _get_agent_dir() -> Path:
    cfg = load_pc_config()
    p = Path(cfg.get("agent_dir") or str(BASE_DIR))
    return p if p.exists() else BASE_DIR


def _find_running_bot_pids(agent_dir: Path) -> List[int]:
    pids: List[int] = []
    target_script = str((agent_dir / "bot.py").resolve()).lower()
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            cmdline = proc.info.get("cmdline") or []
            joined = " ".join(cmdline).lower()
            if "bot.py" in joined and (target_script in joined or "x96-agent" in joined or "antigravity" in joined):
                if proc.info["pid"] != os.getpid():
                    pids.append(proc.info["pid"])
        except Exception:
            continue
    return pids


def _read_env_file(env_path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    if not env_path.is_file():
        return data
    for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def _write_env_key(env_path: Path, key: str, value: str) -> None:
    lines: List[str] = []
    if env_path.is_file():
        lines = env_path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    new_lines: List[str] = []
    found = False
    for line in lines:
        if line.strip().startswith(f"{key}="):
            new_lines.append(f"{key}={value}\n")
            found = True
        else:
            new_lines.append(line)
    if not found:
        if new_lines and not new_lines[-1].endswith("\n"):
            new_lines[-1] += "\n"
        new_lines.append(f"{key}={value}\n")
    env_path.write_text("".join(new_lines), encoding="utf-8")


def _mask_token(tok: str) -> str:
    if not tok or len(tok) < 10:
        return ""
    return tok[:6] + "•" * 8 + tok[-4:]


def get_agent_status() -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    bot_exists = (agent_dir / "bot.py").is_file()
    version_file = agent_dir / "VERSION.json"
    version_info = {"bot_version": "unknown", "min_agy_version": "1.6.4", "changelog": ""}
    if version_file.is_file():
        try:
            version_info.update(json.loads(version_file.read_text(encoding="utf-8")))
        except Exception:
            pass

    env_data = _read_env_file(agent_dir / ".env")
    settings_path = agent_dir / "settings.json"
    settings_data: Dict[str, Any] = {}
    if settings_path.is_file():
        try:
            settings_data = json.loads(settings_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    pids = _find_running_bot_pids(agent_dir)
    tg_token = env_data.get("TELEGRAM_BOT_TOKEN", "")
    return {
        "installed": bot_exists,
        "python_installed": bool(_find_python_exe(agent_dir)),
        "python_path": _find_python_exe(agent_dir) or "",
        "agent_dir": str(agent_dir),
        "running": len(pids) > 0,
        "pids": pids,
        "bot_version": version_info.get("bot_version", "unknown"),
        "min_agy_version": version_info.get("min_agy_version", "1.6.4"),
        "changelog": version_info.get("changelog", ""),
        "has_telegram_token": bool(tg_token),
        "telegram_token_masked": _mask_token(tg_token),
        "allowed_user_id": env_data.get("ALLOWED_USER_ID", ""),
        "has_gemini_key": bool(env_data.get("GEMINI_API_KEY")),
        "has_openrouter_key": bool(env_data.get("OPENROUTER_API_KEY")),
        "has_github_token": bool(env_data.get("GITHUB_PERSONAL_ACCESS_TOKEN")),
        "has_firecrawl_key": bool(env_data.get("FIRECRAWL_API_KEY")),
        "agent_name": settings_data.get("agent_name", "KYRO"),
        "model": settings_data.get("model", "auto"),
        "mode": settings_data.get("mode", "auto-approve"),
        "effort": settings_data.get("effort", "auto"),
        "sandbox": bool(settings_data.get("sandbox", False)),
        "workspace_dir": settings_data.get("workspace_dir", str(agent_dir / "workspace")),
        "extra_dirs": settings_data.get("extra_dirs", []),
    }


def save_agent_config(payload: Dict[str, Any]) -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    env_path = agent_dir / ".env"

    env_map = {
        "telegram_bot_token": "TELEGRAM_BOT_TOKEN",
        "allowed_user_id": "ALLOWED_USER_ID",
        "gemini_api_key": "GEMINI_API_KEY",
        "openrouter_api_key": "OPENROUTER_API_KEY",
        "github_token": "GITHUB_PERSONAL_ACCESS_TOKEN",
        "firecrawl_key": "FIRECRAWL_API_KEY",
    }
    for p_key, env_key in env_map.items():
        if payload.get(p_key):
            _write_env_key(env_path, env_key, str(payload[p_key]).strip())

    settings_path = agent_dir / "settings.json"
    st: Dict[str, Any] = {}
    if settings_path.is_file():
        try:
            st = json.loads(settings_path.read_text(encoding="utf-8"))
        except Exception:
            st = {}

    for key in ("agent_name", "model", "mode", "effort", "sandbox", "workspace_dir"):
        if key in payload and payload[key] is not None:
            st[key] = payload[key]

    try:
        settings_path.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"ok": True, "status": get_agent_status()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _find_python_exe(agent_dir: Path, prefer_windowless: bool = False) -> Optional[str]:
    """Locate a real Python interpreter (never sys.executable when frozen as .exe)."""
    candidates: List[Path] = []
    if IS_WINDOWS:
        venv_dir = agent_dir / ".venv" / "Scripts"
        if prefer_windowless:
            candidates.append(venv_dir / "pythonw.exe")
        candidates.append(venv_dir / "python.exe")
    else:
        candidates.append(agent_dir / ".venv" / "bin" / "python")

    if not getattr(sys, "frozen", False):
        if IS_WINDOWS and prefer_windowless:
            candidates.append(Path(sys.executable).with_name("pythonw.exe"))
        candidates.append(Path(sys.executable))

    for name in ("python.exe", "python") if IS_WINDOWS else ("python3", "python"):
        w = shutil.which(name)
        if w and "windowsapps" not in w.lower():
            candidates.append(Path(w))

    if IS_WINDOWS:
        for base in (Path(os.getenv("LOCALAPPDATA", "")) / "Programs" / "Python", Path("C:/Program Files")):
            if base.is_dir():
                for sub in sorted(base.glob("Python3*"), reverse=True):
                    candidates.append(sub / ("pythonw.exe" if prefer_windowless else "python.exe"))
                    candidates.append(sub / "python.exe")

    for c in candidates:
        try:
            if c.is_file():
                return str(c.resolve())
        except Exception:
            continue
    return None


def install_python_runtime(agent_dir: Optional[Path] = None) -> Tuple[bool, str]:
    """Automatically download and silently install Python 3.11 (per-user, no admin needed) if missing."""
    adir = agent_dir or _get_agent_dir()
    existing = _find_python_exe(adir, prefer_windowless=False)
    if existing:
        return True, f"Python already available: {existing}"

    if not IS_WINDOWS:
        return False, "Automatic Python installation is only supported on Windows."

    installer_path = Path(os.getenv("TEMP", str(adir))) / "python-3.11.9-amd64.exe"
    url = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
    target_dir = Path(os.getenv("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "Programs" / "Python" / "Python311"

    try:
        _set_task(True, "Téléchargement de Python 3.11...", 5, "Connexion à python.org...")
        import httpx
        with httpx.Client(follow_redirects=True, timeout=120.0) as client:
            with client.stream("GET", url) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0))
                downloaded = 0
                with open(installer_path, "wb") as f:
                    for chunk in r.iter_bytes(chunk_size=65536):
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            pct = int(5 + (downloaded / total) * 45)
                            mb_done = round(downloaded / (1024 * 1024), 1)
                            mb_tot = round(total / (1024 * 1024), 1)
                            _set_task(True, f"Téléchargement de Python 3.11 ({mb_done}/{mb_tot} MB)...", pct)
    except Exception as e:
        _set_task(False)
        return False, f"Échec téléchargement Python 3.11 : {e}"

    _set_task(True, "Installation silencieuse de Python 3.11...", 60, str(target_dir))
    rc, out, err = _run_cmd_sync(
        [
            str(installer_path),
            "/quiet",
            "InstallAllUsers=0",
            f"TargetDir={target_dir}",
            "PrependPath=1",
            "Include_pip=1",
            "Include_test=0",
        ],
        cwd=adir,
        timeout=240.0,
    )
    try:
        installer_path.unlink(missing_ok=True)
    except Exception:
        pass

    py_exe = _find_python_exe(adir, prefer_windowless=False)
    if py_exe:
        _set_task(True, "Python 3.11 installé !", 75, py_exe)
        return True, f"Python 3.11 installed successfully: {py_exe}"
    _set_task(False)
    return False, f"Python installer exited with code {rc}: {err or out}"


def _install_bot_dependencies(py_exe: str, agent_dir: Path) -> Tuple[bool, str]:
    _set_task(True, "Vérification de pip...", 78, py_exe)
    rc_pip, _, _ = _run_cmd_sync([py_exe, "-m", "pip", "--version"], cwd=agent_dir, timeout=15.0)
    if rc_pip != 0:
        _run_cmd_sync([py_exe, "-m", "ensurepip", "--upgrade"], cwd=agent_dir, timeout=60.0)

    _set_task(True, "Installation des paquets du Bot Telegram...", 82, "python-telegram-bot, httpx, PyYAML...")
    core_pkgs = [
        "python-telegram-bot>=21.0,<23.0",
        "httpx>=0.27.0",
        "python-dotenv>=1.0.0",
        "PyYAML>=6.0",
        "requests>=2.31.0",
        "psutil>=5.9.0",
    ]
    rc1, out1, err1 = _run_cmd_sync(
        [py_exe, "-m", "pip", "install", "--no-input", "--upgrade", *core_pkgs],
        cwd=agent_dir,
        timeout=240.0,
    )
    _set_task(True, "Finalisation des dépendances...", 92)
    req_file = agent_dir / "requirements.txt"
    if req_file.is_file():
        _run_cmd_sync([py_exe, "-m", "pip", "install", "--no-input", "-r", str(req_file)], cwd=agent_dir, timeout=240.0)

    rc_imp, _, err_imp = _run_cmd_sync(
        [py_exe, "-c", "import telegram, httpx, dotenv, psutil, yaml"],
        cwd=agent_dir,
        timeout=15.0,
    )
    if rc_imp != 0:
        msg = f"Échec installation dépendances ({err1 or out1 or err_imp})"
        log_file = agent_dir / "tmp" / "bot_runtime.log"
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(log_file, "a", encoding="utf-8", errors="replace") as lf:
            lf.write(f"\n[PIP ERROR] {msg}\n")
        return False, msg
    return True, "OK"


def heal_with_agy_cli(error_msg: str, logs: str, agent_dir: Path, py_exe: Optional[str]) -> Tuple[bool, str]:
    """Send live error & logs to Antigravity CLI (`agy -p`) so the AI diagnoses and fixes the issue itself."""
    agy_bin = _find_agy()
    if not agy_bin:
        return False, "Antigravity CLI (agy) introuvable pour l'auto-réparation."

    _set_task(True, "🤖 Antigravity CLI analyse et corrige l'erreur...", 88, error_msg[:100])
    prompt = (
        f"CRITICAL AUTO-HEAL TASK in '{agent_dir}':\n"
        f"The Telegram bot (bot.py) failed to start using Python '{py_exe or 'unknown'}'.\n"
        f"Error: {error_msg}\n\n"
        f"Recent logs:\n{logs[-2000:]}\n\n"
        "Diagnose the root cause and fix it immediately on this machine (e.g. run pip install / ensurepip / fix missing files or config). "
        "Verify with `python -c \"import telegram, httpx, dotenv, psutil, yaml\"` using that Python interpreter, then reply concisely with what you fixed."
    )
    rc, out, err = _run_cmd_sync(
        [agy_bin, "-p", prompt, "--dangerously-skip-permissions", "--model", "gemini-4-hydrogen-medium"],
        cwd=agent_dir,
        timeout=180.0,
    )
    log_file = agent_dir / "tmp" / "bot_runtime.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8", errors="replace") as lf:
        lf.write(f"\n[AGY AUTO-HEAL rc={rc}]\n{out}\n{err}\n")
    return (rc == 0), (out or err or "Antigravity CLI repair finished.")


def get_bot_logs(lines: int = 80) -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    for p in (agent_dir / "tmp" / "bot_runtime.log", agent_dir / "bot.log", agent_dir / "tmp" / "bot.log"):
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="replace").splitlines()
            return {"ok": True, "file": str(p), "lines": txt[-lines:]}
    return {"ok": True, "file": "", "lines": ["Aucun log pour le moment."]}


def start_agent(_retried: bool = False) -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    bot_py = agent_dir / "bot.py"
    if not bot_py.is_file():
        return {"ok": False, "error": "bot.py introuvable dans le dossier de l'agent."}

    if _find_running_bot_pids(agent_dir):
        return {"ok": True, "message": "Déjà en cours d'exécution", "status": get_agent_status()}

    env_data = _read_env_file(agent_dir / ".env")
    if not env_data.get("TELEGRAM_BOT_TOKEN"):
        return {"ok": False, "error": "TELEGRAM_BOT_TOKEN manquant. Configurez le bot Telegram d'abord."}

    python_exe = _find_python_exe(agent_dir, prefer_windowless=False)
    if not python_exe:
        ok_py, msg_py = install_python_runtime(agent_dir)
        if not ok_py:
            _set_task(False)
            return {"ok": False, "error": msg_py}
        python_exe = _find_python_exe(agent_dir, prefer_windowless=False)
        if not python_exe:
            _set_task(False)
            return {"ok": False, "error": "Python 3 introuvable après installation."}
        _install_bot_dependencies(python_exe, agent_dir)
    else:
        rc_pre, _, _ = _run_cmd_sync([python_exe, "-c", "import telegram, httpx, dotenv, psutil, yaml"], cwd=agent_dir, timeout=10.0)
        if rc_pre != 0:
            _install_bot_dependencies(python_exe, agent_dir)
    _set_task(True, "Démarrage du Bot Telegram...", 96)

    log_dir = agent_dir / "tmp"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "bot_runtime.log"

    kwargs: Dict[str, Any] = {
        "cwd": str(agent_dir),
        "stdin": subprocess.DEVNULL,
    }
    if IS_WINDOWS:
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        kwargs["start_new_session"] = True

    with open(log_file, "a", encoding="utf-8", errors="replace") as lf:
        lf.write(f"\n--- Starting KYRO Bot ({time.strftime('%Y-%m-%d %H:%M:%S')}) ---\n")
        lf.flush()
        kwargs["stdout"] = lf
        kwargs["stderr"] = lf
        proc = subprocess.Popen([python_exe, "-u", str(bot_py)], **kwargs)

    # Verify the process survives startup (1.5s) and auto-heal missing packages or invoke agy CLI if needed
    time.sleep(1.5)
    rc = proc.poll()
    if rc is not None:
        tail_lines = get_bot_logs(40).get("lines", [])
        tail = "\n".join(tail_lines)
        if not _retried:
            if "ModuleNotFoundError" in tail or "ImportError" in tail or "No module named" in tail:
                _install_bot_dependencies(python_exe, agent_dir)
            else:
                heal_with_agy_cli(f"Exit code {rc}", tail, agent_dir, python_exe)
            return start_agent(_retried=True)
        # Final AI repair attempt if still failing
        last_err = next((ln for ln in reversed(tail_lines) if "Error" in ln or "Exception" in ln or ln.strip()), f"code {rc}")
        ok_agy, agy_msg = heal_with_agy_cli(last_err, tail, agent_dir, python_exe)
        _set_task(False)
        return {"ok": False, "error": f"Arrêt du bot ({last_err[:120]})", "logs": "\n".join(get_bot_logs(50).get("lines", [])), "agy_heal": agy_msg, "status": get_agent_status()}

    _set_task(False)
    return {"ok": True, "pid": proc.pid, "status": get_agent_status()}


def diagnose_and_fix_agent() -> Dict[str, Any]:
    """Automatically diagnose and fix common setup/runtime issues (Python, deps, duplicate bots, agy, workspace)."""
    agent_dir = _get_agent_dir()
    fixes: List[str] = []

    # 1. Ensure workspace exists
    ws = agent_dir / "workspace"
    if not ws.exists():
        ws.mkdir(parents=True, exist_ok=True)
        fixes.append("Workspace créé")

    # 2. Ensure Python & dependencies (auto-install Python 3.11 if missing)
    py = _find_python_exe(agent_dir, prefer_windowless=False)
    if not py:
        ok_py, msg_py = install_python_runtime(agent_dir)
        if not ok_py:
            return {"ok": False, "fixes": fixes, "error": msg_py}
        fixes.append("Python 3.11 installé automatiquement")
        py = _find_python_exe(agent_dir, prefer_windowless=False)

    rc_chk, _, _ = _run_cmd_sync([py, "-c", "import telegram, httpx, dotenv, psutil, yaml"], cwd=agent_dir, timeout=10.0)
    if rc_chk != 0:
        ok_dep, dep_msg = _install_bot_dependencies(py, agent_dir)
        if ok_dep:
            fixes.append("Dépendances Python installées")
        else:
            ok_agy, agy_msg = heal_with_agy_cli(dep_msg, "\n".join(get_bot_logs(30).get("lines", [])), agent_dir, py)
            fixes.append(f"Auto-réparation Antigravity CLI ({'OK' if ok_agy else 'tentée'})")

    # 3. Ensure agy CLI
    if not _find_agy():
        install_agy_cli()
        fixes.append("Antigravity CLI installé")

    # 4. Kill duplicate/stuck bot processes and restart cleanly
    pids = _find_running_bot_pids(agent_dir)
    if len(pids) > 1:
        stop_agent()
        fixes.append(f"Processus en double nettoyés ({len(pids)})")

    if not _find_running_bot_pids(agent_dir):
        res = start_agent()
        if res.get("ok"):
            fixes.append("Bot Telegram redémarré")
        else:
            _set_task(False)
            return {"ok": False, "fixes": fixes, "error": res.get("error", "Échec démarrage"), "logs": res.get("logs", "")}

    _set_task(False)
    return {"ok": True, "fixes": fixes or ["Tout fonctionne correctement."], "status": get_agent_status()}


def stop_agent() -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    pids = _find_running_bot_pids(agent_dir)
    for pid in pids:
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            try:
                psutil.Process(pid).kill()
            except Exception:
                pass
    return {"ok": True, "stopped": pids, "status": get_agent_status()}


def restart_agent() -> Dict[str, Any]:
    stop_agent()
    return start_agent()


def _ensure_kyro_remote(agent_dir: Path) -> None:
    repo_url = "https://github.com/Vagabond404/kyro-agent.git"
    v_file = agent_dir / "VERSION.json"
    if v_file.is_file():
        try:
            repo_url = json.loads(v_file.read_text(encoding="utf-8")).get("repository", repo_url)
        except Exception:
            pass
    rc_u, cur_u, _ = _run_cmd_sync(["git", "remote", "get-url", "origin"], cwd=agent_dir, timeout=5.0)
    if rc_u == 0 and "antigravity-telegram-bot" in cur_u and "kyro-agent" in repo_url:
        _run_cmd_sync(["git", "remote", "set-url", "origin", repo_url], cwd=agent_dir, timeout=5.0)


def check_agent_updates() -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    latest_release = {}
    try:
        import httpx
        with httpx.Client(timeout=6.0) as client:
            r = client.get("https://api.github.com/repos/Vagabond404/kyro-agent/releases/latest")
            if r.status_code == 200:
                rel = r.json()
                latest_release = {"tag": rel.get("tag_name", ""), "name": rel.get("name", ""), "url": rel.get("html_url", "")}
    except Exception:
        pass

    if not (agent_dir / ".git").exists():
        return {"ok": False, "error": "Not a git repository.", "latest_release": latest_release}
    _ensure_kyro_remote(agent_dir)
    rc_f, _, err_f = _run_cmd_sync(["git", "fetch", "origin", "main", "--quiet"], cwd=agent_dir, timeout=20.0)
    if rc_f != 0:
        return {"ok": False, "error": err_f or "git fetch failed", "latest_release": latest_release}
    rc_c, count_str, _ = _run_cmd_sync(["git", "rev-list", "--count", "HEAD..origin/main"], cwd=agent_dir, timeout=8.0)
    behind = int(count_str) if (rc_c == 0 and count_str.isdigit()) else 0
    commits: List[str] = []
    if behind > 0:
        rc_l, log_out, _ = _run_cmd_sync(["git", "log", "HEAD..origin/main", "--oneline", "-n", "8"], cwd=agent_dir, timeout=8.0)
        if rc_l == 0 and log_out:
            commits = [line.strip() for line in log_out.splitlines() if line.strip()]
    return {"ok": True, "commits_behind": behind, "commits": commits, "latest_release": latest_release}


def install_or_update_agent() -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    outputs: List[str] = []

    if (agent_dir / ".git").exists():
        _ensure_kyro_remote(agent_dir)
        snapshot = None
        try:
            import updater
            snapshot = updater._backup_user_data()
            outputs.append("[backup] Protected user data (.env, memory.db, conversations, settings) backed up.")
        except Exception as e:
            outputs.append(f"[backup warning] {e}")

        rc_f, out_f, err_f = _run_cmd_sync(["git", "fetch", "origin", "main"], cwd=agent_dir, timeout=45.0)
        if rc_f == 0:
            rc_r, out_r, err_r = _run_cmd_sync(["git", "reset", "--hard", "origin/main"], cwd=agent_dir, timeout=30.0)
            outputs.append(f"[git update] rc={rc_r}\n{out_r}\n{err_r}".strip())
        else:
            outputs.append(f"[git fetch] rc={rc_f}\n{out_f}\n{err_f}".strip())

        if snapshot is not None:
            try:
                import updater
                updater._restore_user_data(snapshot)
                outputs.append("[restore] User data, memory, and conversations restored.")
            except Exception as e:
                outputs.append(f"[restore warning] {e}")

    req_file = agent_dir / "requirements.txt"
    if req_file.is_file():
        py_exe = _find_python_exe(agent_dir, prefer_windowless=False)
        if not py_exe:
            ok_py, msg_py = install_python_runtime(agent_dir)
            outputs.append(f"[python install] {msg_py}")
            py_exe = _find_python_exe(agent_dir, prefer_windowless=False)
        if py_exe:
            venv_dir = agent_dir / ".venv"
            if not venv_dir.exists():
                _run_cmd_sync([py_exe, "-m", "venv", str(venv_dir)], cwd=agent_dir, timeout=60.0)
                py_exe = _find_python_exe(agent_dir, prefer_windowless=False) or py_exe
            rc_pip, out_pip, err_pip = _run_cmd_sync(
                [py_exe, "-m", "pip", "install", "-r", str(req_file), "--quiet"],
                cwd=agent_dir,
                timeout=240.0,
            )
            outputs.append(f"[pip install] rc={rc_pip}\n{out_pip}\n{err_pip}".strip())
        else:
            outputs.append("[pip install] Python 3 installation failed.")

    return {"ok": True, "output": "\n\n".join(outputs), "status": get_agent_status()}


# ==============================================================================
# 3. ISOLATED WORKSPACE & PC ACCESS FOLDERS
# ==============================================================================

def sync_isolation_state(cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Recompute allowed_folders from agent_workspace + (pc_folders if pc_access_enabled) and sync to settings.json."""
    if cfg is None:
        cfg = load_pc_config()
    agent_dir = _get_agent_dir()
    ws_raw = cfg.get("agent_workspace") or str((agent_dir / "workspace").resolve())
    ws_path = Path(ws_raw).expanduser()
    ws_path.mkdir(parents=True, exist_ok=True)
    ws_resolved = str(ws_path.resolve())
    cfg["agent_workspace"] = ws_resolved

    pc_enabled = bool(cfg.get("pc_access_enabled", False))
    pc_folders = [f for f in (cfg.get("pc_folders") or []) if f and f != ws_resolved]
    cfg["pc_folders"] = pc_folders

    allowed = [ws_resolved] + (pc_folders if pc_enabled else [])
    cfg["allowed_folders"] = allowed
    save_pc_config(cfg)

    settings_path = agent_dir / "settings.json"
    st: Dict[str, Any] = {}
    if settings_path.is_file():
        try:
            st = json.loads(settings_path.read_text(encoding="utf-8"))
        except Exception:
            st = {}
    st["workspace_dir"] = ws_resolved
    st["extra_dirs"] = pc_folders if pc_enabled else []
    st["sandbox"] = not bool(cfg.get("allow_exec_pc", False))
    try:
        settings_path.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return cfg


def get_folders_state() -> Dict[str, Any]:
    cfg = load_pc_config()
    agent_ws = cfg.get("agent_workspace") or str((_get_agent_dir() / "workspace").resolve())
    pc_folders = cfg.get("pc_folders") or []
    return {
        "agent_workspace": agent_ws,
        "pc_access_enabled": bool(cfg.get("pc_access_enabled", False)),
        "pc_folders": pc_folders,
        "allowed_folders": cfg.get("allowed_folders", [agent_ws]),
        "primary_workspace": agent_ws,
        "allow_exec_workspace": bool(cfg.get("allow_exec_workspace", True)),
        "allow_exec_pc": bool(cfg.get("allow_exec_pc", False)),
    }


def update_isolation_settings(
    pc_access_enabled: Optional[bool] = None,
    allow_exec_workspace: Optional[bool] = None,
    allow_exec_pc: Optional[bool] = None,
    agent_workspace: Optional[str] = None,
) -> Dict[str, Any]:
    cfg = load_pc_config()
    if pc_access_enabled is not None:
        cfg["pc_access_enabled"] = bool(pc_access_enabled)
    if allow_exec_workspace is not None:
        cfg["allow_exec_workspace"] = bool(allow_exec_workspace)
    if allow_exec_pc is not None:
        cfg["allow_exec_pc"] = bool(allow_exec_pc)
    if agent_workspace:
        p = Path(agent_workspace).expanduser()
        p.mkdir(parents=True, exist_ok=True)
        cfg["agent_workspace"] = str(p.resolve())
    sync_isolation_state(cfg)
    return {"ok": True, **get_folders_state()}


def add_allowed_folder(folder_path: str) -> Dict[str, Any]:
    p = Path(folder_path).expanduser()
    if not p.exists() or not p.is_dir():
        return {"ok": False, "error": f"Folder does not exist: {folder_path}"}
    resolved = str(p.resolve())
    cfg = load_pc_config()
    pc_folders: List[str] = cfg.get("pc_folders") or []
    if resolved not in pc_folders and resolved != cfg.get("agent_workspace"):
        pc_folders.append(resolved)
        cfg["pc_folders"] = pc_folders
    cfg["pc_access_enabled"] = True
    sync_isolation_state(cfg)
    return {"ok": True, **get_folders_state()}


def remove_allowed_folder(folder_path: str) -> Dict[str, Any]:
    cfg = load_pc_config()
    target = str(Path(folder_path).resolve()) if Path(folder_path).exists() else folder_path
    pc_folders = [f for f in (cfg.get("pc_folders") or []) if f != target and f != folder_path]
    cfg["pc_folders"] = pc_folders
    sync_isolation_state(cfg)
    return {"ok": True, **get_folders_state()}


def set_primary_workspace(folder_path: str) -> Dict[str, Any]:
    return update_isolation_settings(agent_workspace=folder_path)


# ==============================================================================
# 4. MCP SERVERS MANAGEMENT
# ==============================================================================

def _mcp_config_path() -> Path:
    return Path.home() / ".gemini" / "antigravity" / "mcp_config.json"


def list_mcp_servers() -> Dict[str, Any]:
    servers: List[Dict[str, Any]] = []
    seen = set()

    # 1. Read ~/.gemini/antigravity/mcp_config.json
    mcp_file = _mcp_config_path()
    cfg_servers: Dict[str, Any] = {}
    if mcp_file.is_file():
        try:
            raw = json.loads(mcp_file.read_text(encoding="utf-8"))
            cfg_servers = raw.get("mcpServers", {}) if isinstance(raw, dict) else {}
        except Exception:
            cfg_servers = {}

    # 2. Query `agy mcp list` for authoritative status
    bin_path = _find_agy()
    cli_status: Dict[str, Dict[str, str]] = {}
    if bin_path:
        rc, out, _ = _run_cmd_sync([bin_path, "mcp", "list"], timeout=10.0)
        if rc == 0 and out:
            for line in out.splitlines()[1:]:
                cols = re.split(r"\s{2,}", line.strip())
                if len(cols) >= 3:
                    name = cols[0].strip()
                    srv_type = cols[1].strip()
                    status = cols[2].strip().lower()
                    target = cols[3].strip() if len(cols) >= 4 else ""
                    cli_status[name] = {
                        "type": srv_type,
                        "enabled": (status == "enabled"),
                        "target": target,
                    }

    all_names = list(dict.fromkeys(list(cli_status.keys()) + list(cfg_servers.keys())))
    for name in all_names:
        c_info = cli_status.get(name, {})
        f_info = cfg_servers.get(name, {})
        srv_type = c_info.get("type") or ("http" if f_info.get("serverUrl") or f_info.get("url") else "stdio")
        enabled = c_info["enabled"] if "enabled" in c_info else (not bool(f_info.get("disabled", False)))
        target = c_info.get("target") or f_info.get("serverUrl") or f_info.get("url") or (
            f"{f_info.get('command', '')} {' '.join(f_info.get('args', []))}".strip()
        )
        servers.append({
            "name": name,
            "type": srv_type,
            "enabled": enabled,
            "target": target,
            "installed": True,
        })
        seen.add(name)

    return {"servers": servers}


def toggle_mcp_server(name: str, enable: bool) -> Dict[str, Any]:
    bin_path = _find_agy()
    action = "enable" if enable else "disable"
    if bin_path:
        rc, out, err = _run_cmd_sync([bin_path, "mcp", action, name], timeout=10.0)
        if rc == 0:
            return {"ok": True, "output": out, **list_mcp_servers()}
        return {"ok": False, "error": err or out, **list_mcp_servers()}
    return {"ok": False, "error": "agy CLI not found"}


def add_mcp_server(name: str, command_or_url: str, args: List[str], srv_type: str = "stdio") -> Dict[str, Any]:
    name = re.sub(r"[^a-zA-Z0-9_-]", "-", name.strip())
    if not name or not command_or_url:
        return {"ok": False, "error": "Name and command/URL are required."}
    mcp_file = _mcp_config_path()
    mcp_file.parent.mkdir(parents=True, exist_ok=True)
    data: Dict[str, Any] = {"mcpServers": {}}
    if mcp_file.is_file():
        try:
            data = json.loads(mcp_file.read_text(encoding="utf-8"))
        except Exception:
            data = {"mcpServers": {}}
    servers = data.setdefault("mcpServers", {})
    if srv_type == "http":
        servers[name] = {"serverUrl": command_or_url}
    else:
        servers[name] = {"command": command_or_url, "args": args}
    mcp_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, **list_mcp_servers()}


def remove_mcp_server(name: str) -> Dict[str, Any]:
    bin_path = _find_agy()
    if bin_path:
        _run_cmd_sync([bin_path, "mcp", "remove", name], timeout=10.0)
    mcp_file = _mcp_config_path()
    if mcp_file.is_file():
        try:
            data = json.loads(mcp_file.read_text(encoding="utf-8"))
            if name in data.get("mcpServers", {}):
                del data["mcpServers"][name]
                mcp_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    return {"ok": True, **list_mcp_servers()}


# ==============================================================================
# 5. SKILLS MANAGEMENT
# ==============================================================================

def _parse_skill_frontmatter(skill_file: Path) -> Tuple[str, str]:
    name = skill_file.parent.name
    desc = ""
    try:
        text = skill_file.read_text(encoding="utf-8", errors="replace")[:2000]
        if text.startswith("---"):
            end_idx = text.find("---", 3)
            if end_idx != -1:
                fm = text[3:end_idx]
                for line in fm.splitlines():
                    if line.startswith("name:"):
                        name = line.split(":", 1)[1].strip().strip('"').strip("'")
                    elif line.startswith("description:"):
                        desc = line.split(":", 1)[1].strip().strip('"').strip("'")
    except Exception:
        pass
    return name, desc


def list_skills() -> Dict[str, Any]:
    agent_dir = _get_agent_dir()
    roots = [
        ("global", Path.home() / ".gemini" / "config" / "skills"),
        ("antigravity", Path.home() / ".gemini" / "antigravity" / "skills"),
        ("user", Path.home() / ".agents" / "skills"),
        ("workspace", agent_dir / ".agents" / "skills"),
    ]
    skills: List[Dict[str, Any]] = []
    seen_paths = set()

    for scope, root in roots:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            if not child.is_dir():
                continue
            active_file = child / "SKILL.md"
            disabled_file = child / "SKILL.md.disabled"
            if active_file.is_file():
                target = active_file
                enabled = True
            elif disabled_file.is_file():
                target = disabled_file
                enabled = False
            else:
                continue

            resolved_dir = str(child.resolve())
            if resolved_dir in seen_paths:
                continue
            seen_paths.add(resolved_dir)

            s_name, s_desc = _parse_skill_frontmatter(target)
            skills.append({
                "name": s_name,
                "folder": child.name,
                "description": s_desc,
                "scope": scope,
                "path": resolved_dir,
                "enabled": enabled,
            })

    return {"skills": skills}


def toggle_skill(skill_dir: str, enable: bool) -> Dict[str, Any]:
    p = Path(skill_dir)
    if not p.is_dir():
        return {"ok": False, "error": "Skill folder not found."}
    active_file = p / "SKILL.md"
    disabled_file = p / "SKILL.md.disabled"
    try:
        if enable and disabled_file.is_file():
            disabled_file.rename(active_file)
        elif not enable and active_file.is_file():
            active_file.rename(disabled_file)
        return {"ok": True, **list_skills()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ==============================================================================
# 6. TAILSCALE & NETWORK STATUS
# ==============================================================================

def _get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_network_status(force_refresh: bool = False) -> Dict[str, Any]:
    now = time.time()
    if not force_refresh and _NET_CACHE["data"] and (now - _NET_CACHE["ts"]) < 15.0:
        return _NET_CACHE["data"]

    lan_ip = _get_lan_ip()
    hostname = socket.gethostname()
    ts_bin = shutil.which("tailscale") or (
        r"C:\Program Files\Tailscale\tailscale.exe"
        if IS_WINDOWS and Path(r"C:\Program Files\Tailscale\tailscale.exe").is_file()
        else None
    )

    ts_info: Dict[str, Any] = {
        "installed": bool(ts_bin),
        "running": False,
        "backend_state": "NotInstalled" if not ts_bin else "Unknown",
        "tailscale_ip": "",
        "dns_name": "",
        "peers": [],
    }

    if ts_bin:
        rc, out, _ = _run_cmd_sync([ts_bin, "status", "--json"], timeout=6.0)
        if rc == 0 and out:
            try:
                data = json.loads(out)
                state = data.get("BackendState", "Unknown")
                self_node = data.get("Self", {})
                ts_ips = self_node.get("TailscaleIPs", [])
                ipv4 = next((ip for ip in ts_ips if "." in ip), ts_ips[0] if ts_ips else "")
                peers_raw = data.get("Peer", {}) or {}
                peers = []
                for _, p in peers_raw.items():
                    p_ips = p.get("TailscaleIPs", [])
                    p_ipv4 = next((ip for ip in p_ips if "." in ip), "")
                    peers.append({
                        "name": p.get("HostName", ""),
                        "dns": (p.get("DNSName") or "").rstrip("."),
                        "ip": p_ipv4,
                        "os": p.get("OS", ""),
                        "online": bool(p.get("Online", False)),
                    })
                ts_info.update({
                    "running": (state == "Running"),
                    "backend_state": state,
                    "tailscale_ip": ipv4,
                    "dns_name": (self_node.get("DNSName") or "").rstrip("."),
                    "peers": sorted(peers, key=lambda x: (not x["online"], x["name"].lower())),
                })
            except Exception:
                pass

    res = {
        "hostname": hostname,
        "lan_ip": lan_ip,
        "tailscale": ts_info,
    }
    _NET_CACHE.update({"ts": now, "data": res})
    return res


# ==============================================================================
# 7. SCHEDULED TASKS, BACKGROUND PROCESSES & USAGE ANALYTICS
# ==============================================================================

def get_scheduled_tasks() -> List[Dict[str, Any]]:
    import sqlite3
    from datetime import datetime
    agent_dir = _get_agent_dir()
    db_path = agent_dir / "scheduled_tasks.db"
    if not db_path.is_file():
        return []
    try:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, name, task_type, schedule_expr, action_type, payload, status, "
            "next_run_ts, last_run_ts, run_count, last_result FROM scheduled_tasks ORDER BY id DESC LIMIT 100"
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            next_str = datetime.fromtimestamp(r["next_run_ts"]).strftime("%Y-%m-%d %H:%M") if r["next_run_ts"] else "—"
            last_str = datetime.fromtimestamp(r["last_run_ts"]).strftime("%Y-%m-%d %H:%M") if r["last_run_ts"] else "—"
            out.append({
                "id": r["id"],
                "name": r["name"],
                "task_type": r["task_type"],
                "schedule_expr": r["schedule_expr"],
                "action_type": r["action_type"],
                "payload": (r["payload"] or "")[:160],
                "status": r["status"],
                "next_run": next_str,
                "last_run": last_str,
                "run_count": r["run_count"],
                "last_result": (r["last_result"] or "")[:120],
            })
        return out
    except Exception:
        return []


def toggle_scheduled_task(task_id: int, pause: bool) -> Dict[str, Any]:
    import sqlite3
    db_path = _get_agent_dir() / "scheduled_tasks.db"
    if not db_path.is_file():
        return {"ok": False, "error": "scheduled_tasks.db not found."}
    new_status = "paused" if pause else "active"
    try:
        conn = sqlite3.connect(str(db_path))
        conn.execute("UPDATE scheduled_tasks SET status = ? WHERE id = ?", (new_status, int(task_id)))
        conn.commit()
        conn.close()
        return {"ok": True, "tasks": get_scheduled_tasks()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def delete_scheduled_task(task_id: int) -> Dict[str, Any]:
    import sqlite3
    db_path = _get_agent_dir() / "scheduled_tasks.db"
    if not db_path.is_file():
        return {"ok": False, "error": "scheduled_tasks.db not found."}
    try:
        conn = sqlite3.connect(str(db_path))
        conn.execute("DELETE FROM scheduled_tasks WHERE id = ?", (int(task_id),))
        conn.commit()
        conn.close()
        return {"ok": True, "tasks": get_scheduled_tasks()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def get_background_processes() -> List[Dict[str, Any]]:
    procs: List[Dict[str, Any]] = []
    keywords = ("bot.py", "agy", "kyro", "mcp", "playwright", "tailscale")
    for p in psutil.process_iter(["pid", "name", "cmdline", "memory_info", "cpu_percent"]):
        try:
            name = (p.info.get("name") or "").lower()
            cmd = " ".join(p.info.get("cmdline") or []).lower()
            if any(k in name or k in cmd for k in keywords):
                mem_mb = round((p.info["memory_info"].rss / (1024 * 1024)), 1) if p.info.get("memory_info") else 0.0
                procs.append({
                    "pid": p.info["pid"],
                    "name": p.info.get("name") or "process",
                    "cmd": " ".join(p.info.get("cmdline") or [])[:120],
                    "ram_mb": mem_mb,
                    "cpu": p.info.get("cpu_percent") or 0.0,
                })
        except Exception:
            continue
    return procs[:50]


def get_usage_analytics() -> Dict[str, Any]:
    agy = get_agy_status()
    quotas_file = _get_agent_dir() / "model_quotas.json"
    models_usage: List[Dict[str, Any]] = []
    if quotas_file.is_file():
        try:
            data = json.loads(quotas_file.read_text(encoding="utf-8"))
            for m_id, rec in (data.get("models") or {}).items():
                if m_id == "auto":
                    continue
                models_usage.append({
                    "model": m_id,
                    "requests_today": rec.get("requests_today", 0),
                    "tokens_today": rec.get("tokens_today", 0),
                    "total_tokens": rec.get("total_tokens", 0),
                    "total_requests": rec.get("total_requests", 0),
                })
            models_usage.sort(key=lambda x: x["tokens_today"], reverse=True)
        except Exception:
            pass
    return {
        "live_usage": agy.get("usage", []),
        "logged_in": agy.get("logged_in", False),
        "models": models_usage,
    }


# ==============================================================================
# 8. TELEGRAM NOTIFICATION WEBHOOK & JAILED FILE EXPLORER HELPERS
# ==============================================================================

def send_telegram_webhook_message(
    message: str,
    title: str = "",
    chat_id: Optional[str] = None,
    parse_mode: str = "HTML",
) -> Dict[str, Any]:
    """Send a direct Telegram notification via Bot API without invoking the AI agent."""
    agent_dir = _get_agent_dir()
    env_data = _read_env_file(agent_dir / ".env")
    bot_token = (env_data.get("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    target_chat = (str(chat_id or "").strip() or env_data.get("ALLOWED_USER_ID") or os.getenv("ALLOWED_USER_ID") or "").strip()

    if not bot_token:
        return {"ok": False, "error": "TELEGRAM_BOT_TOKEN is not configured."}
    if not target_chat:
        return {"ok": False, "error": "ALLOWED_USER_ID / chat_id is not configured."}
    if not (message or "").strip():
        return {"ok": False, "error": "Message cannot be empty."}

    text = f"<b>{title}</b>\n{message}" if title else message
    try:
        import httpx
        with httpx.Client(timeout=10.0) as client:
            r = client.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": target_chat, "text": text[:4096], "parse_mode": parse_mode},
            )
            data = r.json()
            if data.get("ok"):
                return {"ok": True, "message_id": data.get("result", {}).get("message_id")}
            return {"ok": False, "error": data.get("description", "Telegram API error")}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _jail_resolve(root_dir: Path, rel_path: str = "") -> Path:
    root = root_dir.resolve()
    root.mkdir(parents=True, exist_ok=True)
    clean_rel = (rel_path or "").strip().lstrip("/\\")
    target = (root / clean_rel).resolve() if clean_rel else root
    if target != root and root not in target.parents:
        raise ValueError("Path escapes agent workspace jail.")
    return target


def fs_explorer_list(root_dir: Path, rel_path: str = "") -> Dict[str, Any]:
    target = _jail_resolve(root_dir, rel_path)
    if not target.is_dir():
        return {"ok": False, "error": "Directory not found."}
    root = root_dir.resolve()
    rel_cur = "" if target == root else str(target.relative_to(root)).replace("\\", "/")
    items = []
    for entry in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        try:
            st = entry.stat()
            items.append({
                "name": entry.name,
                "rel_path": str(entry.relative_to(root)).replace("\\", "/"),
                "is_dir": entry.is_dir(),
                "size": st.st_size if entry.is_file() else 0,
            })
        except Exception:
            continue
    return {"ok": True, "root": str(root), "rel_path": rel_cur, "items": items}


def fs_explorer_read_b64(root_dir: Path, rel_path: str) -> Dict[str, Any]:
    import base64
    target = _jail_resolve(root_dir, rel_path)
    if not target.is_file():
        return {"ok": False, "error": "File not found."}
    raw = target.read_bytes()
    is_text = True
    preview = ""
    if len(raw) <= 512_000:
        try:
            preview = raw.decode("utf-8")
        except UnicodeDecodeError:
            is_text = False
    else:
        is_text = False
    return {
        "ok": True,
        "name": target.name,
        "size": len(raw),
        "is_text": is_text,
        "text": preview if is_text else "",
        "data_b64": base64.b64encode(raw).decode("ascii") if len(raw) <= 15_000_000 else "",
    }


def fs_explorer_write_b64(root_dir: Path, rel_path: str, data_b64: str) -> Dict[str, Any]:
    import base64
    target = _jail_resolve(root_dir, rel_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = base64.b64decode(data_b64.encode("ascii"))
    target.write_bytes(raw)
    return {"ok": True, "name": target.name, "size": len(raw)}


def fs_explorer_mkdir(root_dir: Path, rel_path: str) -> Dict[str, Any]:
    target = _jail_resolve(root_dir, rel_path)
    target.mkdir(parents=True, exist_ok=True)
    return {"ok": True, "rel_path": str(target.relative_to(root_dir.resolve())).replace("\\", "/")}


def fs_explorer_delete(root_dir: Path, rel_path: str) -> Dict[str, Any]:
    target = _jail_resolve(root_dir, rel_path)
    if target == root_dir.resolve():
        return {"ok": False, "error": "Cannot delete workspace root."}
    if target.is_dir():
        shutil.rmtree(target)
    elif target.is_file():
        target.unlink()
    else:
        return {"ok": False, "error": "Target not found."}
    return {"ok": True}
