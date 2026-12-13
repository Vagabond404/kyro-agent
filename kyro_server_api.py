#!/usr/bin/env python3
"""
kyro_server_api.py - Remote Server Control Daemon for KYRO Agent
Run this on your Linux/Windows server (e.g. over Tailscale) so KYRO Control
on your PC can monitor, start/stop/restart, update, configure, and view logs
of your remote AI agent.
"""

import argparse
import json
import os
import platform
import secrets
import socket
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import google_pool
from pc_manager.system_ops import (
    check_agent_updates,
    fs_explorer_delete,
    fs_explorer_list,
    fs_explorer_mkdir,
    fs_explorer_read_b64,
    fs_explorer_write_b64,
    get_agent_status,
    get_agy_status,
    install_or_update_agent,
    restart_agent,
    save_agent_config,
    send_telegram_webhook_message,
    start_agent,
    stop_agent,
)

SERVER_CONF_FILE = BASE_DIR / ".kyro_server.json"


def _load_server_conf() -> Dict[str, Any]:
    if SERVER_CONF_FILE.is_file():
        try:
            data = json.loads(SERVER_CONF_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("token"):
                return data
        except Exception:
            pass
    conf = {"token": secrets.token_urlsafe(32), "port": 8766}
    SERVER_CONF_FILE.write_text(json.dumps(conf, indent=2), encoding="utf-8")
    return conf


def _verify_token(authorization: Optional[str] = Header(default=None)) -> None:
    conf = _load_server_conf()
    expected = conf.get("token", "")
    provided = ""
    if authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing server Bearer token.")


app = FastAPI(title="KYRO Remote Server Control API", version="1.0.0")


class PairPcPayload(BaseModel):
    alias: str
    url: str
    token: str


@app.get("/api/server/ping")
def server_ping():
    return {"ok": True, "service": "kyro-server-control", "hostname": socket.gethostname()}


@app.get("/api/server/status", dependencies=[Depends(_verify_token)])
def server_status():
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(str(BASE_DIR))
    return {
        "ok": True,
        "hostname": socket.gethostname(),
        "os": platform.platform(),
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "ram_used_percent": mem.percent,
        "disk_used_percent": disk.percent,
        "agy": get_agy_status(),
        "agent": get_agent_status(),
        "google_pool": google_pool.list_accounts(),
    }


@app.post("/api/server/agent/start", dependencies=[Depends(_verify_token)])
def server_agent_start():
    return start_agent()


@app.post("/api/server/agent/stop", dependencies=[Depends(_verify_token)])
def server_agent_stop():
    return stop_agent()


@app.post("/api/server/agent/restart", dependencies=[Depends(_verify_token)])
def server_agent_restart():
    return restart_agent()


@app.get("/api/server/agent/check-updates", dependencies=[Depends(_verify_token)])
def server_check_updates():
    return check_agent_updates()


@app.post("/api/server/agent/update", dependencies=[Depends(_verify_token)])
def server_update():
    res = install_or_update_agent()
    restart_agent()
    return res


@app.post("/api/server/agent/config", dependencies=[Depends(_verify_token)])
def server_config(payload: Dict[str, Any]):
    return save_agent_config(payload)


@app.post("/api/server/google/rotate", dependencies=[Depends(_verify_token)])
def server_google_rotate():
    ok, email = google_pool.rotate_to_next_account()
    return {"ok": ok, "active_email": email, "pool": google_pool.list_accounts()}


@app.post("/api/server/google/switch", dependencies=[Depends(_verify_token)])
def server_google_switch(payload: Dict[str, str]):
    return google_pool.switch_account(payload.get("email", ""))


@app.post("/api/server/google/refresh-quotas", dependencies=[Depends(_verify_token)])
def server_google_refresh_quotas():
    return google_pool.refresh_all_quotas()


# --- Remote Server Agent Workspace File Explorer ---
def _server_ws_root() -> Path:
    st = get_agent_status()
    return Path(st.get("workspace_dir") or str(BASE_DIR / "workspace")).resolve()


@app.post("/api/server/files/list", dependencies=[Depends(_verify_token)])
def server_files_list(payload: Dict[str, str]):
    return fs_explorer_list(_server_ws_root(), payload.get("rel_path", ""))


@app.post("/api/server/files/read", dependencies=[Depends(_verify_token)])
def server_files_read(payload: Dict[str, str]):
    return fs_explorer_read_b64(_server_ws_root(), payload.get("rel_path", ""))


@app.post("/api/server/files/upload", dependencies=[Depends(_verify_token)])
def server_files_upload(payload: Dict[str, str]):
    return fs_explorer_write_b64(_server_ws_root(), payload.get("rel_path", ""), payload.get("data_b64", ""))


@app.post("/api/server/files/mkdir", dependencies=[Depends(_verify_token)])
def server_files_mkdir(payload: Dict[str, str]):
    return fs_explorer_mkdir(_server_ws_root(), payload.get("rel_path", ""))


@app.post("/api/server/files/delete", dependencies=[Depends(_verify_token)])
def server_files_delete(payload: Dict[str, str]):
    return fs_explorer_delete(_server_ws_root(), payload.get("rel_path", ""))


# --- Direct Telegram Notification Webhook (No AI tokens used) ---
@app.post("/api/webhook/telegram")
def server_webhook_telegram(
    payload: Dict[str, Any],
    authorization: Optional[str] = Header(default=None),
    x_webhook_token: Optional[str] = Header(default=None),
):
    conf = _load_server_conf()
    if not conf.get("webhook_enabled", True):
        raise HTTPException(status_code=503, detail="Webhook is disabled.")
    expected = conf.get("webhook_token") or conf.get("token", "")
    provided = (x_webhook_token or "").strip()
    if not provided and authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid webhook token.")
    return send_telegram_webhook_message(
        message=str(payload.get("message", "")),
        title=str(payload.get("title", "")),
        chat_id=payload.get("chat_id"),
        parse_mode=str(payload.get("parse_mode", "HTML")),
    )


@app.get("/api/server/logs", dependencies=[Depends(_verify_token)])
def server_logs(lines: int = 80):
    for candidate in (BASE_DIR / "bot.log", BASE_DIR / "tmp" / "bot.log"):
        if candidate.is_file():
            all_lines = candidate.read_text(encoding="utf-8", errors="replace").splitlines()
            return {"ok": True, "file": str(candidate), "lines": all_lines[-lines:]}
    return {"ok": True, "file": "", "lines": ["No log file found yet."]}


@app.post("/api/server/pair-pc", dependencies=[Depends(_verify_token)])
def server_pair_pc(payload: PairPcPayload):
    peers_file = BASE_DIR / "remote_pcs.json"
    peers: Dict[str, Dict[str, str]] = {}
    if peers_file.is_file():
        try:
            peers = json.loads(peers_file.read_text(encoding="utf-8"))
        except Exception:
            peers = {}
    peers[payload.alias] = {"url": payload.url.rstrip("/"), "token": payload.token}
    peers_file.write_text(json.dumps(peers, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "paired": payload.alias}


def main():
    parser = argparse.ArgumentParser(description="KYRO Remote Server Control Daemon")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--show-token", action="store_true")
    args = parser.parse_args()

    conf = _load_server_conf()
    if args.show_token:
        print(conf["token"])
        return

    print(f"KYRO Server Control API listening on http://{args.host}:{args.port}")
    print(f"Pairing Token: {conf['token']}")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
