#!/usr/bin/env python3
"""
google_pool.py - Seamless Multi-Account Google OAuth Pool & Auto-Failover for KYRO
Snapshots `agy` auth state (`jetski_state.pbtxt` / `antigravity_state.pbtxt`) per Google account
so switching accounts preserves 100% of the same workspace, memory.db, MCP servers, skills,
and conversation context with zero visible difference to the user.
"""

import json
import logging
import os
import re
import shutil
import subprocess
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
    # Fallback: any email in output
    m2 = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    return m2.group(0) if m2 else "default_account"


def _load_pool() -> Dict[str, Any]:
    POOL_DIR.mkdir(parents=True, exist_ok=True)
    if POOL_INDEX_FILE.is_file():
        try:
            data = json.loads(POOL_INDEX_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("accounts", [])
                data.setdefault("auto_rotate", True)
                return data
        except Exception:
            pass
    return {"active_email": "", "auto_rotate": True, "accounts": []}


def _save_pool(data: Dict[str, Any]) -> None:
    POOL_DIR.mkdir(parents=True, exist_ok=True)
    tmp = POOL_INDEX_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(POOL_INDEX_FILE)


def _fetch_usage_rows() -> List[Dict[str, str]]:
    rc_u, out_u, _ = _run_agy(["usage"], timeout=10.0)
    rows: List[Dict[str, str]] = []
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


def snapshot_current_account(label: Optional[str] = None) -> Dict[str, Any]:
    """Save the currently authenticated Google account's auth state into the pool."""
    email = get_current_signed_in_email()
    if not email:
        return {"ok": False, "error": "No Google account is currently signed in."}

    slug = _slug(email)
    acc_dir = POOL_DIR / slug
    acc_dir.mkdir(parents=True, exist_ok=True)

    copied = 0
    for src in AUTH_FILES:
        if src.is_file():
            shutil.copy2(src, acc_dir / src.name)
            copied += 1

    if copied == 0:
        return {"ok": False, "error": "Auth state files not found."}

    pool = _load_pool()
    quotas = _fetch_usage_rows()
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
    _save_pool(pool)
    return {"ok": True, "email": email, "pool": list_accounts()}


def refresh_all_quotas() -> Dict[str, Any]:
    """Query `agy usage` for each saved Google account in the pool and restore the active account."""
    pool = _load_pool()
    accounts = pool.get("accounts", [])
    if not accounts:
        return {"ok": True, "pool": list_accounts()}

    orig_email = get_current_signed_in_email() or pool.get("active_email", "")
    for acc in accounts:
        em = acc.get("email", "")
        if not em:
            continue
        if em != get_current_signed_in_email():
            switch_account(em)
        q = _fetch_usage_rows()
        pool = _load_pool()
        for a in pool["accounts"]:
            if a.get("email") == em:
                a["quotas"] = q
                a["quotas_updated_at"] = int(time.time())
                break
        _save_pool(pool)

    if orig_email and orig_email != get_current_signed_in_email():
        switch_account(orig_email)
    return {"ok": True, "pool": list_accounts()}


def switch_account(email: str) -> Dict[str, Any]:
    """Activate a saved Google account by restoring its auth state files."""
    pool = _load_pool()
    target = next((a for a in pool["accounts"] if a.get("email") == email), None)
    if not target:
        return {"ok": False, "error": f"Account '{email}' not found in pool."}

    acc_dir = POOL_DIR / target["slug"]
    if not acc_dir.is_dir():
        return {"ok": False, "error": f"Snapshot directory missing for '{email}'."}

    # Snapshot current first so we never lose refreshed tokens
    cur = get_current_signed_in_email()
    if cur and cur != email:
        cur_dir = POOL_DIR / _slug(cur)
        if cur_dir.is_dir():
            for src in AUTH_FILES:
                if src.is_file():
                    shutil.copy2(src, cur_dir / src.name)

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
    _save_pool(pool)
    logger.info(f"Switched active Google account to: {email}")
    return {"ok": True, "email": email, "pool": list_accounts()}


def mark_account_cooldown(email: Optional[str] = None, cooldown_seconds: int = 1800) -> None:
    pool = _load_pool()
    target_email = email or pool.get("active_email") or get_current_signed_in_email()
    if not target_email:
        return
    for a in pool["accounts"]:
        if a.get("email") == target_email:
            a["cooldown_until"] = int(time.time()) + max(60, int(cooldown_seconds))
            break
    _save_pool(pool)


def rotate_to_next_account(cooldown_seconds: int = 1800) -> Tuple[bool, Optional[str]]:
    """
    Mark current account as quota-exhausted and switch to the next available Google account.
    Returns (switched_ok, new_email).
    """
    pool = _load_pool()
    if not pool.get("auto_rotate", True):
        return False, None

    accounts = [a for a in pool.get("accounts", []) if a.get("enabled", True)]
    if len(accounts) < 2:
        return False, None

    cur_email = pool.get("active_email") or get_current_signed_in_email()
    if cur_email:
        mark_account_cooldown(cur_email, cooldown_seconds=cooldown_seconds)
        pool = _load_pool()

    now = time.time()
    candidates = [
        a for a in pool.get("accounts", [])
        if a.get("enabled", True) and a.get("email") != cur_email and a.get("cooldown_until", 0) <= now
    ]
    if not candidates:
        # Fallback: pick the one whose cooldown expires soonest
        others = [a for a in pool.get("accounts", []) if a.get("enabled", True) and a.get("email") != cur_email]
        if not others:
            return False, None
        others.sort(key=lambda x: x.get("cooldown_until", 0))
        candidates = [others[0]]

    next_acc = candidates[0]
    res = switch_account(next_acc["email"])
    if res.get("ok"):
        return True, next_acc["email"]
    return False, None


def remove_account(email: str) -> Dict[str, Any]:
    pool = _load_pool()
    target = next((a for a in pool["accounts"] if a.get("email") == email), None)
    if target:
        acc_dir = POOL_DIR / target["slug"]
        if acc_dir.is_dir():
            shutil.rmtree(acc_dir, ignore_errors=True)
        pool["accounts"] = [a for a in pool["accounts"] if a.get("email") != email]
        if pool.get("active_email") == email:
            pool["active_email"] = ""
        _save_pool(pool)
    return {"ok": True, "pool": list_accounts()}


def set_auto_rotate(enabled: bool) -> Dict[str, Any]:
    pool = _load_pool()
    pool["auto_rotate"] = bool(enabled)
    _save_pool(pool)
    return {"ok": True, "pool": list_accounts()}


_LOGIN_PROC: Optional[subprocess.Popen] = None
_LOGIN_LOCK_TS: float = 0.0


def start_add_account_login() -> Dict[str, Any]:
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
        snapshot_current_account()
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


def poll_login_status() -> Dict[str, Any]:
    """Check if Google OAuth completed; if so, auto-snapshot the account and return pool."""
    email = get_current_signed_in_email()
    if email:
        res = snapshot_current_account()
        return {"logged_in": True, "email": email, "pool": res.get("pool") or list_accounts()}
    running = (_LOGIN_PROC is not None and _LOGIN_PROC.poll() is None)
    return {"logged_in": False, "running": running}


def list_accounts() -> Dict[str, Any]:
    pool = _load_pool()
    cur = get_current_signed_in_email()
    # Auto-register currently signed in account if not in pool yet
    if cur and not any(a.get("email") == cur for a in pool.get("accounts", [])):
        snapshot_current_account()
        pool = _load_pool()

    now = int(time.time())
    accounts_out = []
    for a in pool.get("accounts", []):
        cd = max(0, int(a.get("cooldown_until", 0)) - now)
        accounts_out.append({
            **a,
            "is_active": (a.get("email") == (cur or pool.get("active_email"))),
            "cooldown_remaining": cd,
        })
    return {
        "active_email": cur or pool.get("active_email", ""),
        "auto_rotate": bool(pool.get("auto_rotate", True)),
        "accounts": accounts_out,
    }
