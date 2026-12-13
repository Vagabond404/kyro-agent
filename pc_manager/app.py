"""
app.py - Antigravity PC Manager & Remote Bridge Desktop Application
Combines:
  1. Localhost-only Management API (`/api/local/*`) for the Desktop UI
  2. Remote PC Antenna / Bridge API (`/api/bridge/*`) for Tailscale / LAN AI Agents
  3. Native Desktop Window via pywebview (Edge WebView2) with native folder picker
  4. Optional `--headless` mode for background antenna operation
"""

import argparse
import os
import secrets
import socket
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Ensure parent X96-Agent directory is importable
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pc_manager.bridge_api import clear_audit_log, get_audit_log, router as bridge_router
import google_pool
import httpx
from pc_manager.config_store import (
    get_startup_enabled,
    load_pc_config,
    regenerate_token,
    save_pc_config,
    set_startup_enabled,
)
from pc_manager.system_ops import (
    add_allowed_folder,
    add_mcp_server,
    check_agent_updates,
    delete_scheduled_task,
    detect_telegram_chat_id,
    diagnose_and_fix_agent,
    fs_explorer_delete,
    fs_explorer_list,
    fs_explorer_mkdir,
    fs_explorer_read_b64,
    fs_explorer_write_b64,
    get_agent_status,
    get_agy_status,
    get_background_processes,
    get_bot_logs,
    get_folders_state,
    get_network_status,
    get_runtime_task_status,
    get_scheduled_tasks,
    get_usage_analytics,
    install_agy_cli,
    install_or_update_agent,
    launch_google_login,
    list_mcp_servers,
    list_skills,
    logout_google,
    remove_allowed_folder,
    remove_mcp_server,
    restart_agent,
    save_agent_config,
    send_telegram_webhook_message,
    set_primary_workspace,
    start_agent,
    stop_agent,
    test_telegram_token,
    toggle_mcp_server,
    toggle_scheduled_task,
    toggle_skill,
    update_agy_cli,
    update_isolation_settings,
)

UI_DIR = Path(__file__).resolve().parent / "ui"

app = FastAPI(title="KYRO — Agent & Mesh Control Center", version="1.0.0")
app.include_router(bridge_router)


# --- Localhost-only guard for /api/local/* ---
def _require_localhost(request: Request) -> None:
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1", "localhost", "testclient"):
        raise HTTPException(
            status_code=403,
            detail="Management endpoints are restricted to localhost.",
        )


# --- Local API Models ---
class FolderPayload(BaseModel):
    path: str


class McpTogglePayload(BaseModel):
    name: str
    enable: bool


class McpAddPayload(BaseModel):
    name: str
    command_or_url: str
    args: List[str] = []
    srv_type: str = "stdio"


class SkillTogglePayload(BaseModel):
    path: str
    enable: bool


class StartupPayload(BaseModel):
    enabled: bool
    headless: bool = False


class BridgeConfigPayload(BaseModel):
    language: Optional[str] = None
    setup_completed: Optional[bool] = None
    active_target: Optional[str] = None
    bridge_enabled: Optional[bool] = None
    bridge_port: Optional[int] = None
    bind_mode: Optional[str] = None
    webhook_enabled: Optional[bool] = None
    allow_read: Optional[bool] = None
    allow_write: Optional[bool] = None
    allow_delete: Optional[bool] = None
    allow_exec: Optional[bool] = None
    allow_exec_workspace: Optional[bool] = None
    allow_exec_pc: Optional[bool] = None
    exec_policy: Optional[str] = None
    exec_whitelist: Optional[List[str]] = None
    exec_blocklist: Optional[List[str]] = None
    allowed_remote_ips: Optional[List[str]] = None


class IsolationPayload(BaseModel):
    pc_access_enabled: Optional[bool] = None
    allow_exec_workspace: Optional[bool] = None
    allow_exec_pc: Optional[bool] = None
    agent_workspace: Optional[str] = None


# --- Local Management Endpoints ---

@app.get("/api/local/overview")
def local_overview(request: Request, refresh: bool = False):
    _require_localhost(request)
    cfg = load_pc_config()
    target = cfg.get("active_target") or ""
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_net = pool.submit(get_network_status, refresh)
        f_folders = pool.submit(get_folders_state)
        f_startup = pool.submit(get_startup_enabled)
        # Only probe local agy/agent if user actually chose local mode
        if target == "local":
            f_agy = pool.submit(get_agy_status, refresh)
            f_agent = pool.submit(get_agent_status)
            f_gpool = pool.submit(google_pool.list_accounts)
        else:
            f_agy = f_agent = f_gpool = None

    return {
        "config": cfg,
        "active_target": target,
        "startup_enabled": f_startup.result(),
        "agy": f_agy.result() if f_agy else {"installed": False, "path": "", "version": "", "logged_in": False, "usage": []},
        "agent": f_agent.result() if f_agent else {},
        "network": f_net.result(),
        "folders": f_folders.result(),
        "google_pool": f_gpool.result() if f_gpool else {"accounts": [], "auto_rotate": True},
        "audit_log": get_audit_log()[:40],
    }


@app.post("/api/local/config")
def local_save_config(payload: BridgeConfigPayload, request: Request):
    _require_localhost(request)
    cfg = load_pc_config()
    updates = payload.model_dump(exclude_none=True)
    cfg.update(updates)
    save_pc_config(cfg)
    return {"ok": True, "config": cfg}


@app.post("/api/local/token/regenerate")
def local_regen_token(request: Request):
    _require_localhost(request)
    return {"ok": True, "bridge_token": regenerate_token()}


@app.post("/api/local/startup")
def local_startup(payload: StartupPayload, request: Request):
    _require_localhost(request)
    return set_startup_enabled(payload.enabled, headless=payload.headless)


@app.post("/api/local/agy/install")
def local_agy_install(request: Request):
    _require_localhost(request)
    return install_agy_cli()


@app.post("/api/local/agy/update")
def local_agy_update(request: Request):
    _require_localhost(request)
    return update_agy_cli()


@app.post("/api/local/agy/login")
def local_agy_login(request: Request):
    _require_localhost(request)
    return launch_google_login()


@app.post("/api/local/agy/logout")
def local_agy_logout(request: Request):
    _require_localhost(request)
    return logout_google()


@app.post("/api/local/telegram/test")
def local_telegram_test(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return test_telegram_token(payload.get("token", ""))


@app.post("/api/local/telegram/detect-id")
def local_telegram_detect_id(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return detect_telegram_chat_id(payload.get("token", ""))


@app.get("/api/local/task-status")
def local_task_status(request: Request):
    _require_localhost(request)
    return get_runtime_task_status()


@app.get("/api/local/bot/logs")
def local_bot_logs(request: Request, lines: int = 80):
    _require_localhost(request)
    return get_bot_logs(lines=lines)


@app.post("/api/local/bot/autofix")
def local_bot_autofix(request: Request):
    _require_localhost(request)
    return diagnose_and_fix_agent()


@app.post("/api/local/isolation")
def local_isolation_update(payload: IsolationPayload, request: Request):
    _require_localhost(request)
    return update_isolation_settings(
        pc_access_enabled=payload.pc_access_enabled,
        allow_exec_workspace=payload.allow_exec_workspace,
        allow_exec_pc=payload.allow_exec_pc,
        agent_workspace=payload.agent_workspace,
    )


@app.get("/api/local/agent/check-updates")
def local_agent_check_updates(request: Request):
    _require_localhost(request)
    return check_agent_updates()


@app.post("/api/local/agent/install-update")
def local_agent_install_update(request: Request):
    _require_localhost(request)
    return install_or_update_agent()


@app.post("/api/local/agent/config")
def local_agent_config(payload: Dict[str, Any], request: Request):
    _require_localhost(request)
    return save_agent_config(payload)


@app.post("/api/local/agent/start")
def local_agent_start(request: Request):
    _require_localhost(request)
    return start_agent()


@app.post("/api/local/agent/stop")
def local_agent_stop(request: Request):
    _require_localhost(request)
    return stop_agent()


@app.post("/api/local/agent/restart")
def local_agent_restart(request: Request):
    _require_localhost(request)
    return restart_agent()


@app.get("/api/local/folders")
def local_folders(request: Request):
    _require_localhost(request)
    return get_folders_state()


@app.post("/api/local/folders/add")
def local_folders_add(payload: FolderPayload, request: Request):
    _require_localhost(request)
    return add_allowed_folder(payload.path)


@app.post("/api/local/folders/remove")
def local_folders_remove(payload: FolderPayload, request: Request):
    _require_localhost(request)
    return remove_allowed_folder(payload.path)


@app.post("/api/local/folders/primary")
def local_folders_primary(payload: FolderPayload, request: Request):
    _require_localhost(request)
    return set_primary_workspace(payload.path)


@app.get("/api/local/mcp")
def local_mcp_list(request: Request):
    _require_localhost(request)
    return list_mcp_servers()


@app.post("/api/local/mcp/toggle")
def local_mcp_toggle(payload: McpTogglePayload, request: Request):
    _require_localhost(request)
    return toggle_mcp_server(payload.name, payload.enable)


@app.post("/api/local/mcp/add")
def local_mcp_add(payload: McpAddPayload, request: Request):
    _require_localhost(request)
    return add_mcp_server(payload.name, payload.command_or_url, payload.args, payload.srv_type)


@app.post("/api/local/mcp/remove")
def local_mcp_remove(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return remove_mcp_server(payload.get("name", ""))


@app.get("/api/local/skills")
def local_skills_list(request: Request):
    _require_localhost(request)
    return list_skills()


@app.post("/api/local/skills/toggle")
def local_skills_toggle(payload: SkillTogglePayload, request: Request):
    _require_localhost(request)
    return toggle_skill(payload.path, payload.enable)


@app.get("/api/local/audit")
def local_audit_list(request: Request):
    _require_localhost(request)
    return {"audit_log": get_audit_log()}


@app.post("/api/local/audit/clear")
def local_audit_clear(request: Request):
    _require_localhost(request)
    clear_audit_log()
    return {"ok": True}


# --- Scheduled Tasks, Background Processes & Usage Endpoints ---
@app.get("/api/local/tasks")
def local_tasks_list(request: Request):
    _require_localhost(request)
    return {
        "scheduled": get_scheduled_tasks(),
        "processes": get_background_processes(),
    }


@app.post("/api/local/tasks/toggle")
def local_tasks_toggle(payload: Dict[str, Any], request: Request):
    _require_localhost(request)
    return toggle_scheduled_task(int(payload.get("id", 0)), bool(payload.get("pause", True)))


@app.post("/api/local/tasks/delete")
def local_tasks_delete(payload: Dict[str, Any], request: Request):
    _require_localhost(request)
    return delete_scheduled_task(int(payload.get("id", 0)))


@app.get("/api/local/usage")
def local_usage_get(request: Request):
    _require_localhost(request)
    return get_usage_analytics()


# --- Google Multi-Account Pool Endpoints ---
@app.get("/api/local/google/pool")
def local_google_pool(request: Request):
    _require_localhost(request)
    return google_pool.list_accounts()


@app.post("/api/local/google/add-login")
def local_google_add_login(request: Request):
    _require_localhost(request)
    return google_pool.start_add_account_login()


@app.get("/api/local/google/poll-login")
def local_google_poll_login(request: Request):
    _require_localhost(request)
    return google_pool.poll_login_status()


@app.post("/api/local/google/capture")
def local_google_capture(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return google_pool.snapshot_current_account(label=payload.get("label") or None)


@app.post("/api/local/google/switch")
def local_google_switch(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return google_pool.switch_account(payload.get("email", ""))


@app.post("/api/local/google/remove")
def local_google_remove(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return google_pool.remove_account(payload.get("email", ""))


@app.post("/api/local/google/auto-rotate")
def local_google_auto_rotate(payload: Dict[str, bool], request: Request):
    _require_localhost(request)
    return google_pool.set_auto_rotate(bool(payload.get("enabled", True)))


@app.post("/api/local/google/refresh-quotas")
def local_google_refresh_quotas(request: Request):
    _require_localhost(request)
    return google_pool.refresh_all_quotas()


# --- Local Agent File Explorer Endpoints ---
def _local_ws_root() -> Path:
    cfg = load_pc_config()
    return Path(cfg.get("agent_workspace") or str(ROOT_DIR / "workspace")).resolve()


@app.post("/api/local/files/list")
def local_files_list(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return fs_explorer_list(_local_ws_root(), payload.get("rel_path", ""))


@app.post("/api/local/files/read")
def local_files_read(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return fs_explorer_read_b64(_local_ws_root(), payload.get("rel_path", ""))


@app.post("/api/local/files/upload")
def local_files_upload(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return fs_explorer_write_b64(_local_ws_root(), payload.get("rel_path", ""), payload.get("data_b64", ""))


@app.post("/api/local/files/mkdir")
def local_files_mkdir(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return fs_explorer_mkdir(_local_ws_root(), payload.get("rel_path", ""))


@app.post("/api/local/files/delete")
def local_files_delete(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return fs_explorer_delete(_local_ws_root(), payload.get("rel_path", ""))


# --- Telegram Notification Webhook (No AI tokens used) ---
@app.post("/api/local/webhook/regenerate")
def local_webhook_regen(request: Request):
    _require_localhost(request)
    cfg = load_pc_config()
    cfg["webhook_token"] = secrets.token_urlsafe(24)
    save_pc_config(cfg)
    return {"ok": True, "webhook_token": cfg["webhook_token"]}


@app.post("/api/local/webhook/test")
def local_webhook_test(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    return send_telegram_webhook_message(
        message=payload.get("message") or "Test notification from KYRO Webhook!",
        title="KYRO Webhook",
    )


@app.post("/api/webhook/telegram")
def public_webhook_telegram(
    payload: Dict[str, Any],
    authorization: Optional[str] = Header(default=None),
    x_webhook_token: Optional[str] = Header(default=None),
):
    cfg = load_pc_config()
    if not cfg.get("webhook_enabled", False):
        raise HTTPException(status_code=503, detail="Telegram Webhook is disabled.")
    expected = cfg.get("webhook_token", "")
    provided = (x_webhook_token or "").strip()
    if not provided and authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing webhook token.")
    return send_telegram_webhook_message(
        message=str(payload.get("message", "")),
        title=str(payload.get("title", "")),
        chat_id=payload.get("chat_id"),
        parse_mode=str(payload.get("parse_mode", "HTML")),
    )


# --- Remote Server Agent Management Endpoints ---
@app.get("/api/local/servers")
def local_servers_list(request: Request):
    _require_localhost(request)
    cfg = load_pc_config()
    return {"servers": cfg.get("remote_servers", [])}


@app.post("/api/local/servers/add")
def local_servers_add(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    alias = (payload.get("alias") or "").strip()
    url = (payload.get("url") or "").strip().rstrip("/")
    token = (payload.get("token") or "").strip()
    if not alias or not url or not token:
        return {"ok": False, "error": "Alias, URL, and Token are required."}
    cfg = load_pc_config()
    servers = [s for s in (cfg.get("remote_servers") or []) if s.get("alias") != alias]
    servers.append({"alias": alias, "url": url, "token": token})
    cfg["remote_servers"] = servers
    save_pc_config(cfg)
    return {"ok": True, "servers": servers}


@app.post("/api/local/servers/remove")
def local_servers_remove(payload: Dict[str, str], request: Request):
    _require_localhost(request)
    alias = (payload.get("alias") or "").strip()
    cfg = load_pc_config()
    cfg["remote_servers"] = [s for s in (cfg.get("remote_servers") or []) if s.get("alias") != alias]
    save_pc_config(cfg)
    return {"ok": True, "servers": cfg["remote_servers"]}


@app.post("/api/local/servers/proxy")
def local_servers_proxy(payload: Dict[str, Any], request: Request):
    _require_localhost(request)
    alias = (payload.get("alias") or "").strip()
    method = (payload.get("method") or "GET").upper()
    endpoint = payload.get("endpoint") or "/api/server/status"
    body = payload.get("body")

    cfg = load_pc_config()
    srv = next((s for s in (cfg.get("remote_servers") or []) if s.get("alias") == alias), None)
    if not srv:
        return {"ok": False, "error": f"Unknown server '{alias}'"}

    url = srv["url"].rstrip("/") + endpoint
    headers = {"Authorization": f"Bearer {srv['token']}"}
    try:
        with httpx.Client(timeout=20.0) as client:
            if method == "GET":
                r = client.get(url, headers=headers)
            else:
                r = client.post(url, headers=headers, json=body or {})
            return r.json()
    except Exception as e:
        return {"ok": False, "error": str(e)}


# --- Static UI ---
if UI_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(UI_DIR)), name="static")


@app.get("/")
def serve_index(request: Request):
    _require_localhost(request)
    return FileResponse(str(UI_DIR / "index.html"))


# --- Native Desktop Bridge (pywebview) ---
class DesktopJsApi:
    def __init__(self):
        self._window = None

    def set_window(self, window):
        self._window = window

    def pick_folder(self) -> Optional[str]:
        if not self._window:
            return None
        import webview
        result = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if result and len(result) > 0:
            return result[0]
        return None


def _resolve_bind_host(cfg: Dict[str, Any]) -> str:
    mode = (cfg.get("bind_mode") or "all").lower()
    if mode == "tailscale":
        net = get_network_status()
        ts_ip = net.get("tailscale", {}).get("tailscale_ip")
        if ts_ip:
            return ts_ip
    elif mode == "lan":
        net = get_network_status()
        if net.get("lan_ip"):
            return net["lan_ip"]
    return "0.0.0.0"


def main():
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    parser = argparse.ArgumentParser(description="KYRO — Agent & Mesh Control Center")
    parser.add_argument("--headless", action="store_true", help="Run only the background Bridge server without GUI")
    parser.add_argument("--port", type=int, default=0, help="Override bridge port")
    args = parser.parse_args()

    cfg = load_pc_config()
    port = args.port or int(cfg.get("bridge_port", 8765))
    bind_host = _resolve_bind_host(cfg)

    if args.headless:
        uvicorn.run(app, host=bind_host, port=port, log_level="warning", log_config=None)
        return

    # Start Uvicorn in background thread
    server_config = uvicorn.Config(app, host=bind_host, port=port, log_level="warning", log_config=None)
    server = uvicorn.Server(server_config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()

    # Poll briefly until uvicorn binds (typically ~80ms)
    for _ in range(40):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.05):
                break
        except OSError:
            time.sleep(0.05)

    import webview
    js_api = DesktopJsApi()
    window = webview.create_window(
        "KYRO — Control Center",
        f"http://127.0.0.1:{port}/",
        width=1240,
        height=820,
        min_size=(980, 660),
        background_color="#0f1117",
        js_api=js_api,
    )
    js_api.set_window(window)
    webview.start(debug=False)

    # Shutdown server when window closes
    server.should_exit = True


if __name__ == "__main__":
    main()
