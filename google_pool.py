#!/usr/bin/env python3
"""
google_pool.py - Per-User Multi-Account Google OAuth Pool & Auto-Failover for KYRO
Each Telegram user (`user_id`) has their own isolated Google accounts pool in
`~/.kyro/google_accounts/users/<user_id>/` (or `~/.kyro/google_accounts/` for default).
Switching/rotating accounts preserves 100% of workspace, memory.db, MCP servers,
skills, and conversation context.
"""

import json
import logging
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("google_pool")

IS_WINDOWS = (os.name == "nt")
GEMINI_DIR = Path.home() / ".gemini"
AUTH_FILES = [
    GEMINI_DIR / "antigravity-cli" / "jetski_state.pbtxt",
    GEMINI_DIR / "antigravity" / "antigravity_state.pbtxt",
]

POOL_DIR = Path.home() / ".kyro" / "google_accounts"
POOL_INDEX_FILE = POOL_DIR / "pool.json"

_POOL_LOCK = threading.Lock()
_LOGIN_PROC: Optional[subprocess.Popen] = None
_LOGIN_LOCK_TS: float = 0.0
_PENDING_NOBROWSER: Dict[str, subprocess.Popen] = {}


def _user_pool_paths(user_id: Optional[str] = None) -> Tuple[Path, Path]:
    uid = re.sub(r"[^a-zA-Z0-9_-]", "", str(user_id or "").strip())
    if not uid or uid == "default":
        return POOL_DIR, POOL_INDEX_FILE
    udir = POOL_DIR / "users" / uid
    return udir, udir / "pool.json"


def _find_agy() -> Optional[str]:
    for name in ("agy.exe", "agy") if IS_WINDOWS else ("agy",):
        found = shutil.which(name)
        if found:
            return found
    if IS_WINDOWS:
        cand = Path(os.getenv("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe"
        if cand.is_file():
            return str(cand)
    else:
        for cand in (Path.home() / ".local" / "bin" / "agy", Path("/usr/local/bin/agy")):
            if cand.is_file():
                return str(cand)
    return None


def _run_agy(args: List[str], timeout: float = 15.0) -> Tuple[int, str, str]:
    bin_path = _find_agy()
    if not bin_path:
        return 1, "", "agy CLI not found"
    try:
        kwargs: Dict[str, Any] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "timeout": timeout,
            "env": {**os.environ, "NO_COLOR": "1", "TERM": "dumb"},
        }
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        res = subprocess.run([bin_path, *args], **kwargs)
        return res.returncode, (res.stdout or "").strip(), (res.stderr or "").strip()
    except Exception as e:
        return 1, "", str(e)


def _slug(email: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]", "_", email.strip().lower())


def get_current_signed_in_email() -> Optional[str]:
    rc, out, err = _run_agy(["login", "--status"], timeout=10.0)
    if rc != 0:
        return None
    text = out or err
    m = re.search(r"Signed in as\s+([^\s(]+@[^\s(]+)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    return m2.group(0) if m2 else "default_account"


def _load_pool(user_id: Optional[str] = None) -> Dict[str, Any]:
    pdir, idx_file = _user_pool_paths(user_id)
    pdir.mkdir(parents=True, exist_ok=True)
    if idx_file.is_file():
        try:
            data = json.loads(idx_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("accounts", [])
                data.setdefault("auto_rotate", True)
                return data
        except Exception:
            pass
    return {"active_email": "", "auto_rotate": True, "accounts": []}


def _save_pool(data: Dict[str, Any], user_id: Optional[str] = None) -> None:
    pdir, idx_file = _user_pool_paths(user_id)
    pdir.mkdir(parents=True, exist_ok=True)
    tmp = idx_file.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(idx_file)


def _fetch_usage_rows() -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    rc_j, out_j, _ = _run_agy(["usage", "--json"], timeout=10.0)
    if rc_j == 0 and out_j:
        try:
            parsed = json.loads(out_j)
            groups = parsed.get("command", {}).get("data", {}).get("groups", [])
            for grp in groups:
                g_name = grp.get("name", "")
                for b in grp.get("buckets", []):
                    pct = int(round(float(b.get("remaining_fraction", 1.0)) * 100))
                    rows.append({
                        "group": g_name,
                        "bucket": b.get("name", ""),
                        "remaining": f"{max(0, min(100, pct))}%",
                        "reset_at": b.get("reset_time", "") or "",
                    })
            if rows:
                return rows
        except Exception:
            pass

    rc_u, out_u, _ = _run_agy(["usage"], timeout=10.0)
    if rc_u == 0 and out_u:
        for line in out_u.splitlines():
            parts = [p.strip() for p in line.split("\t")]
            if len(parts) >= 3 and parts[2].endswith("%"):
                rows.append({
                    "group": parts[0],
                    "bucket": parts[1],
                    "remaining": parts[2],
                    "reset_at": parts[3] if len(parts) >= 4 else "",
                })
    return rows


def snapshot_current_account(
    label: Optional[str] = None,
    user_id: Optional[str] = None,
    fetch_quotas: bool = False,
    known_email: Optional[str] = None,
) -> Dict[str, Any]:
    """Save the currently authenticated Google account's auth state into the user's pool."""
    email = known_email or get_current_signed_in_email()
    if not email:
        return {"ok": False, "error": "No Google account is currently signed in."}

    pdir, _ = _user_pool_paths(user_id)
    slug = _slug(email)
    acc_dir = pdir / slug
    acc_dir.mkdir(parents=True, exist_ok=True)

    copied = 0
    for src in AUTH_FILES:
        if src.is_file():
            shutil.copy2(src, acc_dir / src.name)
            copied += 1

    if copied == 0:
        return {"ok": False, "error": "Auth state files not found."}

    quotas = _fetch_usage_rows() if fetch_quotas else []

    with _POOL_LOCK:
        pool = _load_pool(user_id)
        existing = next((a for a in pool["accounts"] if a.get("email") == email), None)
        if existing:
            existing["last_synced"] = int(time.time())
            if quotas:
                existing["quotas"] = quotas
                existing["quotas_updated_at"] = int(time.time())
            if label:
                existing["label"] = label
        else:
            pool["accounts"].append({
                "email": email,
                "slug": slug,
                "label": label or email.split("@")[0],
                "added_at": int(time.time()),
                "last_synced": int(time.time()),
                "cooldown_until": 0,
                "enabled": True,
                "quotas": quotas,
                "quotas_updated_at": int(time.time()) if quotas else 0,
            })
        pool["active_email"] = email
        _save_pool(pool, user_id)
    return {"ok": True, "email": email, "pool": list_accounts(user_id=user_id, _skip_auto_snapshot=True)}


def switch_account(email: str, user_id: Optional[str] = None) -> Dict[str, Any]:
    """Activate a saved Google account from the user's pool."""
    pdir, _ = _user_pool_paths(user_id)
    with _POOL_LOCK:
        pool = _load_pool(user_id)
        target = next((a for a in pool["accounts"] if a.get("email") == email), None)
        if not target:
            return {"ok": False, "error": f"Account '{email}' not found in pool."}

        acc_dir = pdir / target["slug"]
        if not acc_dir.is_dir():
            return {"ok": False, "error": f"Snapshot directory missing for '{email}'."}

        restored = 0
        for dst in AUTH_FILES:
            snap = acc_dir / dst.name
            if snap.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(snap, dst)
                restored += 1

        if restored == 0:
            return {"ok": False, "error": "No auth snapshot files found."}

        pool["active_email"] = email
        _save_pool(pool, user_id)
    logger.info(f"Switched active Google account (user={user_id or 'default'}) to: {email}")
    return {"ok": True, "email": email, "pool": list_accounts(user_id=user_id, _skip_auto_snapshot=True)}


def ensure_user_active_account(user_id: Optional[str] = None) -> Optional[str]:
    """Ensure the user's active Google account is loaded before running an agent turn."""
    pool = _load_pool(user_id)
    accounts = [a for a in pool.get("accounts", []) if a.get("enabled", True)]
    if not accounts:
        return None
    active = pool.get("active_email")
    if not active or not any(a.get("email") == active for a in accounts):
        active = accounts[0]["email"]
    cur = get_current_signed_in_email()
    if cur != active:
        switch_account(active, user_id=user_id)
    return active


def mark_account_cooldown(email: Optional[str] = None, cooldown_seconds: int = 1800, user_id: Optional[str] = None) -> None:
    with _POOL_LOCK:
        pool = _load_pool(user_id)
        target_email = email or pool.get("active_email") or get_current_signed_in_email()
        if not target_email:
            return
        for a in pool["accounts"]:
            if a.get("email") == target_email:
                a["cooldown_until"] = int(time.time()) + max(60, int(cooldown_seconds))
                break
        _save_pool(pool, user_id)


def rotate_to_next_account(cooldown_seconds: int = 1800, user_id: Optional[str] = None) -> Tuple[bool, Optional[str]]:
    """Mark current account as quota-exhausted and switch to the next available account for this user."""
    pool = _load_pool(user_id)
    if not pool.get("auto_rotate", True):
        return False, None

    accounts = [a for a in pool.get("accounts", []) if a.get("enabled", True)]
    if len(accounts) < 2:
        return False, None

    cur_email = pool.get("active_email") or get_current_signed_in_email()
    if cur_email:
        mark_account_cooldown(cur_email, cooldown_seconds=cooldown_seconds, user_id=user_id)
        pool = _load_pool(user_id)

    now = time.time()
    candidates = [
        a for a in pool.get("accounts", [])
        if a.get("enabled", True) and a.get("email") != cur_email and a.get("cooldown_until", 0) <= now
    ]
    if not candidates:
        others = [a for a in pool.get("accounts", []) if a.get("enabled", True) and a.get("email") != cur_email]
        if not others:
            return False, None
        others.sort(key=lambda x: x.get("cooldown_until", 0))
        candidates = [others[0]]

    next_acc = candidates[0]
    res = switch_account(next_acc["email"], user_id=user_id)
    if res.get("ok"):
        return True, next_acc["email"]
    return False, None


def remove_account(email: str, user_id: Optional[str] = None) -> Dict[str, Any]:
    pdir, _ = _user_pool_paths(user_id)
    with _POOL_LOCK:
        pool = _load_pool(user_id)
        target = next((a for a in pool["accounts"] if a.get("email") == email), None)
        if target:
            acc_dir = pdir / target["slug"]
            if acc_dir.is_dir():
                shutil.rmtree(acc_dir, ignore_errors=True)
            pool["accounts"] = [a for a in pool["accounts"] if a.get("email") != email]
            if pool.get("active_email") == email:
                pool["active_email"] = ""
            _save_pool(pool, user_id)
    return {"ok": True, "pool": list_accounts(user_id=user_id)}


def set_auto_rotate(enabled: bool, user_id: Optional[str] = None) -> Dict[str, Any]:
    with _POOL_LOCK:
        pool = _load_pool(user_id)
        pool["auto_rotate"] = bool(enabled)
        _save_pool(pool, user_id)
    return {"ok": True, "pool": list_accounts(user_id=user_id)}


def refresh_all_quotas(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Query `agy usage` for each saved Google account in the user's pool and restore active account."""
    pool = _load_pool(user_id)
    accounts = pool.get("accounts", [])
    if not accounts:
        return {"ok": True, "pool": list_accounts(user_id=user_id)}

    orig_email = pool.get("active_email") or get_current_signed_in_email() or ""
    for acc in accounts:
        em = acc.get("email", "")
        if not em:
            continue
        switch_account(em, user_id=user_id)
        q = _fetch_usage_rows()
        with _POOL_LOCK:
            p = _load_pool(user_id)
            for a in p["accounts"]:
                if a.get("email") == em:
                    a["quotas"] = q
                    a["quotas_updated_at"] = int(time.time())
                    break
            _save_pool(p, user_id)

    if orig_email:
        switch_account(orig_email, user_id=user_id)
    return {"ok": True, "pool": list_accounts(user_id=user_id)}


def start_add_account_login(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Snapshot current account (if any), log out, and launch ONE `agy login` process."""
    global _LOGIN_PROC, _LOGIN_LOCK_TS
    now = time.time()
    if _LOGIN_PROC is not None and _LOGIN_PROC.poll() is None:
        return {"ok": True, "already_running": True, "message": "Connexion Google déjà en cours dans votre navigateur."}
    if (now - _LOGIN_LOCK_TS) < 4.0:
        return {"ok": True, "already_running": True, "message": "Ouverture en cours..."}
    _LOGIN_LOCK_TS = now

    cur = get_current_signed_in_email()
    if cur:
        snapshot_current_account(user_id=user_id)
    _run_agy(["logout"], timeout=10.0)
    bin_path = _find_agy()
    if not bin_path:
        return {"ok": False, "error": "agy CLI not found."}
    try:
        kwargs: Dict[str, Any] = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        _LOGIN_PROC = subprocess.Popen([bin_path, "login"], **kwargs)
        return {"ok": True, "message": "Navigateur ouvert pour la connexion Google."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def poll_login_status(user_id: Optional[str] = None) -> Dict[str, Any]:
    email = get_current_signed_in_email()
    if email:
        res = snapshot_current_account(user_id=user_id)
        return {"logged_in": True, "email": email, "pool": res.get("pool") or list_accounts(user_id=user_id)}
    running = (_LOGIN_PROC is not None and _LOGIN_PROC.poll() is None)
    return {"logged_in": False, "running": running}


def start_no_browser_login(user_id: str) -> Dict[str, Any]:
    """Start `agy login --no-browser` for a remote Telegram user and return the OAuth URL."""
    bin_path = _find_agy()
    if not bin_path:
        return {"ok": False, "error": "agy CLI not found."}
    uid = str(user_id)
    old = _PENDING_NOBROWSER.pop(uid, None)
    if old and old.poll() is None:
        old.kill()

    cur = get_current_signed_in_email()
    if cur:
        snapshot_current_account(user_id=uid, known_email=cur)

    _run_agy(["logout"], timeout=8.0)
    kwargs: Dict[str, Any] = {
        "stdin": subprocess.PIPE,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if IS_WINDOWS:
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    proc = subprocess.Popen([bin_path, "login", "--no-browser"], **kwargs)
    _PENDING_NOBROWSER[uid] = proc

    url = ""
    t_end = time.time() + 10.0
    while time.time() < t_end and proc.stdout:
        line = proc.stdout.readline()
        if not line:
            break
        m = re.search(r"https://accounts\.google\.com\S+|https://\S+", line)
        if m:
            url = m.group(0).strip()
            break
    if url:
        return {"ok": True, "url": url}
    return {"ok": False, "error": "Impossible d'obtenir l'URL OAuth."}


def submit_no_browser_code(user_id: str, code: str) -> Dict[str, Any]:
    """Send the Google OAuth authorization code to the user's pending `agy login --no-browser` process."""
    uid = str(user_id)
    proc = _PENDING_NOBROWSER.get(uid)
    if not proc or proc.poll() is not None or not proc.stdin:
        return {"ok": False, "error": "Aucune connexion en attente. Lancez /google add d'abord."}
    try:
        proc.stdin.write(code.strip() + "\n")
        proc.stdin.flush()
        proc.wait(timeout=20.0)
    except Exception:
        pass
    _PENDING_NOBROWSER.pop(uid, None)
    email = get_current_signed_in_email()
    if email:
        res = snapshot_current_account(user_id=uid)
        return {"ok": True, "email": email, "pool": res.get("pool")}
    return {"ok": False, "error": "Code invalide ou expiré."}


def list_accounts(user_id: Optional[str] = None, _skip_auto_snapshot: bool = False) -> Dict[str, Any]:
    pool = _load_pool(user_id)
    # Only auto-register host's signed-in account for default pool (not other users)
    if not _skip_auto_snapshot and (not user_id or str(user_id) == "default"):
        cur = get_current_signed_in_email()
        if cur and not any(a.get("email") == cur for a in pool.get("accounts", [])):
            snapshot_current_account(user_id=user_id, known_email=cur)
            pool = _load_pool(user_id)

    active = pool.get("active_email", "")
    now = int(time.time())
    accounts_out = []
    for a in pool.get("accounts", []):
        cd = max(0, int(a.get("cooldown_until", 0)) - now)
        accounts_out.append({
            **a,
            "is_active": (a.get("email") == active),
            "cooldown_remaining": cd,
        })
    return {
        "active_email": active,
        "auto_rotate": bool(pool.get("auto_rotate", True)),
        "accounts": accounts_out,
    }
