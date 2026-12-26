"""
bridge_api.py - Secure Remote PC Antenna / Bridge Router (Tailscale & LAN)
Allows a remote Antigravity AI agent (running on a separate server) to connect
to this PC over Tailscale or LAN, access ONLY user-approved folders, and execute
ONLY user-approved actions/commands, with full real-time audit logging.
"""

import collections
import os
import platform
import secrets
import shutil
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional

import psutil
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel

from pc_manager.config_store import IS_WINDOWS, load_pc_config
from pc_manager.system_ops import get_network_status

router = APIRouter(prefix="/api/bridge", tags=["bridge"])

# In-memory ring buffer for live bridge audit log
_AUDIT_LOG: Deque[Dict[str, Any]] = collections.deque(maxlen=250)


def log_bridge_event(client_ip: str, action: str, target: str, status: str, detail: str = "") -> None:
    _AUDIT_LOG.appendleft({
        "ts": datetime.now().strftime("%H:%M:%S"),
        "epoch": time.time(),
        "client_ip": client_ip,
        "action": action,
        "target": target[:200],
        "status": status,  # "ALLOWED" | "DENIED" | "ERROR"
        "detail": detail[:200],
    })


def get_audit_log() -> List[Dict[str, Any]]:
    return list(_AUDIT_LOG)


def clear_audit_log() -> None:
    _AUDIT_LOG.clear()


# --- Auth & Policy Dependencies ---

def _verify_bridge_access(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    cfg = load_pc_config()
    client_ip = request.client.host if request.client else "unknown"

    if not cfg.get("bridge_enabled", True):
        log_bridge_event(client_ip, "AUTH", "-", "DENIED", "Bridge disabled")
        raise HTTPException(status_code=503, detail="PC Bridge is disabled by the user.")

    allowed_ips = [ip.strip() for ip in (cfg.get("allowed_remote_ips") or []) if ip.strip()]
    if allowed_ips and client_ip not in allowed_ips:
        log_bridge_event(client_ip, "AUTH", "-", "DENIED", "IP not in allowed_remote_ips")
        raise HTTPException(status_code=403, detail="Client IP not authorized.")

    expected_token = cfg.get("bridge_token", "")
    provided = ""
    if authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()

    if not expected_token or not provided or not secrets.compare_digest(provided, expected_token):
        log_bridge_event(client_ip, "AUTH", "-", "DENIED", "Invalid Bearer token")
        raise HTTPException(status_code=401, detail="Invalid or missing bridge Bearer token.")

    return {"cfg": cfg, "client_ip": client_ip}


def _resolve_allowed_path(raw_path: str, cfg: Dict[str, Any], client_ip: str, action: str) -> Path:
    allowed_folders = cfg.get("allowed_folders") or []
    if not allowed_folders:
        log_bridge_event(client_ip, action, raw_path, "DENIED", "No allowed folders configured")
        raise HTTPException(status_code=403, detail="No allowed folders configured on this PC.")

    try:
        target = Path(raw_path).expanduser().resolve()
    except Exception as e:
        log_bridge_event(client_ip, action, raw_path, "ERROR", str(e))
        raise HTTPException(status_code=400, detail=f"Invalid path: {e}")

    for folder in allowed_folders:
        try:
            root = Path(folder).resolve()
            if target == root or root in target.parents:
                return target
        except Exception:
            continue

    log_bridge_event(client_ip, action, str(target), "DENIED", "Outside allowed folders")
    raise HTTPException(status_code=403, detail=f"Access denied: '{target}' is outside allowed folders.")


def _check_command_policy(command: str, cfg: Dict[str, Any], client_ip: str) -> None:
    policy = (cfg.get("exec_policy") or "blocklist").lower()
    cmd_lower = command.strip().lower()
    if not cmd_lower:
        raise HTTPException(status_code=400, detail="Empty command.")

    if policy == "whitelist":
        # Reject shell chaining operators in strict whitelist mode
        for op in ("&&", "||", ";", "|", "`", "$(", ">", "<"):
            if op in command:
                log_bridge_event(client_ip, "EXEC", command, "DENIED", f"Operator '{op}' blocked in whitelist mode")
                raise HTTPException(status_code=403, detail=f"Shell operator '{op}' is not allowed in whitelist mode.")
        first_tok = cmd_lower.split()[0]
        base_exe = Path(first_tok).name.removesuffix(".exe")
        whitelist = [w.strip().lower().removesuffix(".exe") for w in (cfg.get("exec_whitelist") or []) if w.strip()]
        if base_exe not in whitelist:
            log_bridge_event(client_ip, "EXEC", command, "DENIED", f"'{base_exe}' not in whitelist")
            raise HTTPException(status_code=403, detail=f"Command '{base_exe}' is not in the allowed whitelist.")
    elif policy == "blocklist":
        blocklist = [b.strip().lower() for b in (cfg.get("exec_blocklist") or []) if b.strip()]
        for blocked in blocklist:
            if blocked in cmd_lower:
                log_bridge_event(client_ip, "EXEC", command, "DENIED", f"Matched blocklist pattern '{blocked}'")
                raise HTTPException(status_code=403, detail=f"Command blocked by security policy ('{blocked}').")


# --- Request Models ---

class PathReq(BaseModel):
    path: str


class ReadReq(BaseModel):
    path: str
    max_bytes: int = 512_000


class WriteReq(BaseModel):
    path: str
    content: str
    append: bool = False


class ExecReq(BaseModel):
    command: str
    cwd: Optional[str] = None
    timeout: int = 30


# --- Endpoints ---

@router.get("/ping")
def bridge_ping():
    cfg = load_pc_config()
    return {
        "ok": True,
        "service": "antigravity-pc-bridge",
        "bridge_enabled": bool(cfg.get("bridge_enabled", True)),
        "hostname": socket.gethostname(),
    }


@router.get("/info")
def bridge_info(ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    net = get_network_status()
    log_bridge_event(ctx["client_ip"], "INFO", "-", "ALLOWED")
    return {
        "ok": True,
        "hostname": net["hostname"],
        "os": platform.platform(),
        "lan_ip": net["lan_ip"],
        "tailscale_ip": net["tailscale"].get("tailscale_ip", ""),
        "tailscale_dns": net["tailscale"].get("dns_name", ""),
        "permissions": {
            "allow_read": bool(cfg.get("allow_read", True)),
            "allow_write": bool(cfg.get("allow_write", True)),
            "allow_delete": bool(cfg.get("allow_delete", False)),
            "allow_exec": bool(cfg.get("allow_exec", True)),
            "exec_policy": cfg.get("exec_policy", "blocklist"),
        },
        "allowed_folders": cfg.get("allowed_folders", []),
    }


@router.get("/sysinfo")
def bridge_sysinfo(ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(str(Path.home().anchor or "/"))
    log_bridge_event(ctx["client_ip"], "SYSINFO", "-", "ALLOWED")
    return {
        "ok": True,
        "hostname": socket.gethostname(),
        "os": platform.platform(),
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "cpu_count": psutil.cpu_count(),
        "ram_total_gb": round(mem.total / (1024 ** 3), 2),
        "ram_used_percent": mem.percent,
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "disk_used_percent": disk.percent,
    }


@router.post("/fs/list")
def bridge_fs_list(req: PathReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    if not cfg.get("allow_read", True):
        log_bridge_event(ctx["client_ip"], "FS_LIST", req.path, "DENIED", "allow_read=False")
        raise HTTPException(status_code=403, detail="File read permission is disabled.")

    target = _resolve_allowed_path(req.path, cfg, ctx["client_ip"], "FS_LIST")
    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=404, detail="Directory not found.")

    items = []
    for entry in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        try:
            st = entry.stat()
            items.append({
                "name": entry.name,
                "path": str(entry),
                "is_dir": entry.is_dir(),
                "size": st.st_size if entry.is_file() else 0,
            })
        except Exception:
            continue

    log_bridge_event(ctx["client_ip"], "FS_LIST", str(target), "ALLOWED", f"{len(items)} items")
    return {"ok": True, "path": str(target), "items": items}


@router.post("/fs/read")
def bridge_fs_read(req: ReadReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    if not cfg.get("allow_read", True):
        log_bridge_event(ctx["client_ip"], "FS_READ", req.path, "DENIED", "allow_read=False")
        raise HTTPException(status_code=403, detail="File read permission is disabled.")

    target = _resolve_allowed_path(req.path, cfg, ctx["client_ip"], "FS_READ")
    if not target.is_file():
        raise HTTPException(status_code=404, detail="File not found.")

    raw = target.read_bytes()
    truncated = len(raw) > req.max_bytes
    content = raw[: req.max_bytes].decode("utf-8", errors="replace")
    log_bridge_event(ctx["client_ip"], "FS_READ", str(target), "ALLOWED", f"{len(raw)} bytes")
    return {"ok": True, "path": str(target), "content": content, "truncated": truncated, "size": len(raw)}


@router.post("/fs/write")
def bridge_fs_write(req: WriteReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    if not cfg.get("allow_write", True):
        log_bridge_event(ctx["client_ip"], "FS_WRITE", req.path, "DENIED", "allow_write=False")
        raise HTTPException(status_code=403, detail="File write permission is disabled.")

    target = _resolve_allowed_path(req.path, cfg, ctx["client_ip"], "FS_WRITE")
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if req.append else "w"
    with open(target, mode, encoding="utf-8") as f:
        f.write(req.content)

    log_bridge_event(ctx["client_ip"], "FS_WRITE", str(target), "ALLOWED", f"{len(req.content)} chars")
    return {"ok": True, "path": str(target), "bytes_written": len(req.content.encode("utf-8"))}


@router.post("/fs/mkdir")
def bridge_fs_mkdir(req: PathReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    if not cfg.get("allow_write", True):
        log_bridge_event(ctx["client_ip"], "FS_MKDIR", req.path, "DENIED", "allow_write=False")
        raise HTTPException(status_code=403, detail="File write permission is disabled.")

    target = _resolve_allowed_path(req.path, cfg, ctx["client_ip"], "FS_MKDIR")
    target.mkdir(parents=True, exist_ok=True)
    log_bridge_event(ctx["client_ip"], "FS_MKDIR", str(target), "ALLOWED")
    return {"ok": True, "path": str(target)}


@router.post("/fs/delete")
def bridge_fs_delete(req: PathReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    if not cfg.get("allow_delete", False):
        log_bridge_event(ctx["client_ip"], "FS_DELETE", req.path, "DENIED", "allow_delete=False")
        raise HTTPException(status_code=403, detail="File delete permission is disabled.")

    target = _resolve_allowed_path(req.path, cfg, ctx["client_ip"], "FS_DELETE")
    # Never allow deleting a root allowed folder itself
    for folder in cfg.get("allowed_folders", []):
        if target == Path(folder).resolve():
            log_bridge_event(ctx["client_ip"], "FS_DELETE", str(target), "DENIED", "Cannot delete root allowed folder")
            raise HTTPException(status_code=403, detail="Cannot delete an allowed root folder.")

    if target.is_dir():
        shutil.rmtree(target)
    elif target.is_file():
        target.unlink()
    else:
        raise HTTPException(status_code=404, detail="Target not found.")

    log_bridge_event(ctx["client_ip"], "FS_DELETE", str(target), "ALLOWED")
    return {"ok": True, "deleted": str(target)}


@router.post("/exec")
def bridge_exec(req: ExecReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    if not cfg.get("allow_exec", True):
        log_bridge_event(ctx["client_ip"], "EXEC", req.command, "DENIED", "allow_exec=False")
        raise HTTPException(status_code=403, detail="Command execution permission is disabled.")

    _check_command_policy(req.command, cfg, ctx["client_ip"])

    allowed_folders = cfg.get("allowed_folders") or []
    cwd_raw = req.cwd or (allowed_folders[0] if allowed_folders else "")
    cwd_path = _resolve_allowed_path(cwd_raw, cfg, ctx["client_ip"], "EXEC_CWD")
    if not cwd_path.is_dir():
        raise HTTPException(status_code=400, detail="Working directory does not exist.")

    # Enforce separate execution permission: Agent's isolated workspace vs User's PC folders
    agent_ws_raw = cfg.get("agent_workspace") or (allowed_folders[0] if allowed_folders else "")
    in_agent_ws = False
    if agent_ws_raw:
        try:
            ws_root = Path(agent_ws_raw).resolve()
            in_agent_ws = (cwd_path == ws_root or ws_root in cwd_path.parents)
        except Exception:
            in_agent_ws = False

    if in_agent_ws and not cfg.get("allow_exec_workspace", True):
        log_bridge_event(ctx["client_ip"], "EXEC", req.command, "DENIED", "allow_exec_workspace=False")
        raise HTTPException(status_code=403, detail="Command execution inside Agent Workspace is disabled.")
    if not in_agent_ws and not cfg.get("allow_exec_pc", False):
        log_bridge_event(ctx["client_ip"], "EXEC", req.command, "DENIED", "allow_exec_pc=False")
        raise HTTPException(status_code=403, detail="Command execution on PC folders is not authorized.")

    timeout_sec = max(1, min(int(req.timeout or 30), 300))
    try:
        kwargs: Dict[str, Any] = {
            "shell": True,
            "cwd": str(cwd_path),
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "timeout": timeout_sec,
        }
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        res = subprocess.run(req.command, **kwargs)
        log_bridge_event(ctx["client_ip"], "EXEC", req.command, "ALLOWED", f"rc={res.returncode}")
        return {
            "ok": True,
            "returncode": res.returncode,
            "stdout": (res.stdout or "")[:200_000],
            "stderr": (res.stderr or "")[:100_000],
            "cwd": str(cwd_path),
        }
    except subprocess.TimeoutExpired:
        log_bridge_event(ctx["client_ip"], "EXEC", req.command, "ERROR", f"Timeout {timeout_sec}s")
        raise HTTPException(status_code=408, detail=f"Command timed out after {timeout_sec}s.")
    except Exception as e:
        log_bridge_event(ctx["client_ip"], "EXEC", req.command, "ERROR", str(e))
        raise HTTPException(status_code=500, detail=str(e))


class ScreenshotReq(BaseModel):
    monitor: int = 1
    max_width: int = 1600
    quality: int = 80


@router.post("/screenshot")
def bridge_screenshot(req: ScreenshotReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    cfg = ctx["cfg"]
    if not cfg.get("allow_screenshot", False):
        log_bridge_event(ctx["client_ip"], "SCREENSHOT", f"monitor={req.monitor}", "DENIED", "allow_screenshot=False")
        raise HTTPException(status_code=403, detail="Screen viewing permission is disabled on this PC.")

    import base64
    import io
    try:
        import mss
        from PIL import Image
    except ImportError as e:
        log_bridge_event(ctx["client_ip"], "SCREENSHOT", f"monitor={req.monitor}", "ERROR", str(e))
        raise HTTPException(status_code=501, detail=f"Screenshot dependencies missing: {e}")

    try:
        with mss.mss() as sct:
            idx = max(0, min(int(req.monitor), len(sct.monitors) - 1))
            shot = sct.grab(sct.monitors[idx])
            img = Image.frombytes("RGB", shot.size, shot.rgb)

        max_w = max(320, min(int(req.max_width or 1600), 3840))
        if img.width > max_w:
            ratio = max_w / float(img.width)
            img = img.resize((max_w, max(1, int(img.height * ratio))), Image.LANCZOS)

        quality = max(30, min(int(req.quality or 80), 95))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        log_bridge_event(ctx["client_ip"], "SCREENSHOT", f"monitor={idx}", "ALLOWED", f"{img.width}x{img.height}")
        return {
            "ok": True,
            "monitor": idx,
            "width": img.width,
            "height": img.height,
            "mime": "image/jpeg",
            "data_b64": b64,
        }
    except Exception as e:
        log_bridge_event(ctx["client_ip"], "SCREENSHOT", f"monitor={req.monitor}", "ERROR", str(e))
        raise HTTPException(status_code=500, detail=str(e))


# --- Native Windows UI Automation (UIA / Zero-Screenshot GUI Control) ---

def _require_gui_control(ctx: Dict[str, Any], action: str, target: str) -> None:
    if not ctx["cfg"].get("allow_gui_control", False):
        log_bridge_event(ctx["client_ip"], action, target, "DENIED", "allow_gui_control=False")
        raise HTTPException(status_code=403, detail="GUI control (UIA) permission is disabled on this PC.")


class GuiSnapshotReq(BaseModel):
    window_title: Optional[str] = None
    max_elements: int = 80
    max_depth: int = 5


class GuiClickReq(BaseModel):
    x: Optional[int] = None
    y: Optional[int] = None
    button: str = "left"
    clicks: int = 1
    element_name: Optional[str] = None
    automation_id: Optional[str] = None
    window_title: Optional[str] = None


class GuiDragReq(BaseModel):
    from_x: int
    from_y: int
    to_x: int
    to_y: int
    duration: float = 0.25
    button: str = "left"


class GuiTypeReq(BaseModel):
    text: str
    press_enter: bool = False


class GuiHotkeyReq(BaseModel):
    keys: List[str]


class GuiScrollReq(BaseModel):
    dx: int = 0
    dy: int = -3
    x: Optional[int] = None
    y: Optional[int] = None


class GuiFocusReq(BaseModel):
    title: str


@router.get("/gui/windows")
def bridge_gui_windows(ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    _require_gui_control(ctx, "GUI_WINDOWS", "list")
    from pc_manager import ui_automation as uia
    wins = uia.list_windows()
    log_bridge_event(ctx["client_ip"], "GUI_WINDOWS", "list", "ALLOWED", f"{len(wins)} windows")
    return {"ok": True, "windows": wins}


@router.post("/gui/focus")
def bridge_gui_focus(req: GuiFocusReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    _require_gui_control(ctx, "GUI_FOCUS", req.title)
    from pc_manager import ui_automation as uia
    res = uia.focus_window(req.title)
    log_bridge_event(ctx["client_ip"], "GUI_FOCUS", req.title, "ALLOWED" if res.get("ok") else "ERROR")
    return res


@router.post("/gui/snapshot")
def bridge_gui_snapshot(req: GuiSnapshotReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    _require_gui_control(ctx, "GUI_SNAPSHOT", req.window_title or "active")
    from pc_manager import ui_automation as uia
    res = uia.snapshot_ui_tree(window_title=req.window_title, max_elements=req.max_elements, max_depth=req.max_depth)
    log_bridge_event(ctx["client_ip"], "GUI_SNAPSHOT", str(res.get("window", "active")), "ALLOWED" if res.get("ok") else "ERROR", f"{res.get('count', 0)} els")
    return res


@router.post("/gui/click")
def bridge_gui_click(req: GuiClickReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    target = req.element_name or req.automation_id or f"({req.x},{req.y})"
    _require_gui_control(ctx, "GUI_CLICK", target)
    from pc_manager import ui_automation as uia
    res = uia.click(
        x=req.x, y=req.y, button=req.button, clicks=req.clicks,
        element_name=req.element_name, automation_id=req.automation_id, window_title=req.window_title,
    )
    log_bridge_event(ctx["client_ip"], "GUI_CLICK", target, "ALLOWED" if res.get("ok") else "ERROR")
    return res


@router.post("/gui/drag")
def bridge_gui_drag(req: GuiDragReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    target = f"({req.from_x},{req.from_y})->({req.to_x},{req.to_y})"
    _require_gui_control(ctx, "GUI_DRAG", target)
    from pc_manager import ui_automation as uia
    res = uia.drag(req.from_x, req.from_y, req.to_x, req.to_y, duration=req.duration, button=req.button)
    log_bridge_event(ctx["client_ip"], "GUI_DRAG", target, "ALLOWED" if res.get("ok") else "ERROR")
    return res


@router.post("/gui/type")
def bridge_gui_type(req: GuiTypeReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    _require_gui_control(ctx, "GUI_TYPE", f"{len(req.text)} chars")
    from pc_manager import ui_automation as uia
    res = uia.type_text(req.text, press_enter=req.press_enter)
    log_bridge_event(ctx["client_ip"], "GUI_TYPE", f"{len(req.text)} chars", "ALLOWED")
    return res


@router.post("/gui/hotkey")
def bridge_gui_hotkey(req: GuiHotkeyReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    _require_gui_control(ctx, "GUI_HOTKEY", "+".join(req.keys))
    from pc_manager import ui_automation as uia
    res = uia.hotkey(req.keys)
    log_bridge_event(ctx["client_ip"], "GUI_HOTKEY", "+".join(req.keys), "ALLOWED" if res.get("ok") else "ERROR")
    return res


@router.post("/gui/scroll")
def bridge_gui_scroll(req: GuiScrollReq, ctx: Dict[str, Any] = Depends(_verify_bridge_access)):
    _require_gui_control(ctx, "GUI_SCROLL", f"dx={req.dx},dy={req.dy}")
    from pc_manager import ui_automation as uia
    res = uia.scroll(dx=req.dx, dy=req.dy, x=req.x, y=req.y)
    log_bridge_event(ctx["client_ip"], "GUI_SCROLL", f"dx={req.dx},dy={req.dy}", "ALLOWED")
    return res
