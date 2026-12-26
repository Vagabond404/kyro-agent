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
from fastapi import Depends, FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import google_pool
import kyro_voice_engine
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


@app.on_event("startup")
async def _startup_prewarm_voice():
    import asyncio
    # Pre-warm the single lightweight voice session once at boot so calls have 0s cold-start
    asyncio.create_task(kyro_voice_engine.prewarm_voice_session("gemini-4-hydrogen-low"))

MOBILE_APP_DIR = BASE_DIR / "mobile_app"
if MOBILE_APP_DIR.is_dir():
    app.mount("/app", StaticFiles(directory=str(MOBILE_APP_DIR), html=True), name="mobile_app")

DOWNLOADS_DIR = BASE_DIR / "tmp" / "kyro_release"
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/downloads", StaticFiles(directory=str(DOWNLOADS_DIR)), name="downloads")


@app.get("/")
def root_redirect():
    return RedirectResponse(url="/app/")


class MobileAttachment(BaseModel):
    name: str
    mime_type: str = "application/octet-stream"
    data_b64: str


class MobileChatPayload(BaseModel):
    message: str = ""
    model: Optional[str] = None
    send_telegram: bool = False
    timeout: int = 120
    attachments: List[MobileAttachment] = []


class MobileTaskPayload(BaseModel):
    name: str = ""
    payload: str
    when: str = "in 15m"
    action_type: str = "prompt"


def _load_paired_pcs_public() -> List[Dict[str, str]]:
    peers_file = BASE_DIR / "remote_pcs.json"
    if not peers_file.is_file():
        return []
    try:
        raw = json.loads(peers_file.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return [{"alias": k, "url": str(v.get("url", ""))} for k, v in raw.items() if isinstance(v, dict)]
    except Exception:
        pass
    return []


@app.get("/api/mobile/overview", dependencies=[Depends(_verify_token)])
def mobile_overview():
    import scheduler_manager
    mem = psutil.virtual_memory()
    return {
        "ok": True,
        "hostname": socket.gethostname(),
        "os": platform.platform(),
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "ram_used_percent": mem.percent,
        "agy": get_agy_status(),
        "agent": get_agent_status(),
        "tasks": scheduler_manager.list_tasks(),
        "pcs": _load_paired_pcs_public(),
    }


@app.get("/api/mobile/pcs", dependencies=[Depends(_verify_token)])
def mobile_pcs():
    return {"ok": True, "pcs": _load_paired_pcs_public()}


@app.get("/api/mobile/tasks", dependencies=[Depends(_verify_token)])
def mobile_list_tasks():
    import scheduler_manager
    return {"ok": True, "tasks": scheduler_manager.list_tasks()}


@app.post("/api/mobile/tasks", dependencies=[Depends(_verify_token)])
def mobile_create_task(body: MobileTaskPayload):
    import scheduler_manager
    tid = scheduler_manager.add_task(
        name=body.name or body.payload[:32],
        schedule_expr=body.when or "in 15m",
        payload=body.payload,
        action_type=body.action_type or "prompt",
    )
    if not tid:
        raise HTTPException(status_code=400, detail="Invalid task payload.")
    return {"ok": True, "id": tid, "tasks": scheduler_manager.list_tasks()}


@app.delete("/api/mobile/tasks/{task_id}", dependencies=[Depends(_verify_token)])
def mobile_delete_task(task_id: int):
    import scheduler_manager
    deleted = scheduler_manager.delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found.")
    return {"ok": True, "deleted": task_id}


@app.get("/api/mobile/models", dependencies=[Depends(_verify_token)])
def mobile_models():
    return {
        "ok": True,
        "models": [
            {"id": "gemini-helium-high", "label": "Gemini Helium", "subtitle": "Rapide & efficace"},
            {"id": "gemini-4-hydrogen-medium", "label": "Gemini 4 Hydrogen", "subtitle": "Équilibré"},
            {"id": "gemini-4-neon-medium", "label": "Gemini 4 Neon", "subtitle": "Raisonnement rapide"},
            {"id": "gemini-4-carbon-medium", "label": "Gemini 4 Carbon", "subtitle": "Flagship profond"},
            {"id": "gemini-pro-orchestrator", "label": "Orchestrator", "subtitle": "Planificateur + exécuteur"},
            {"id": "claude-sonnet-5-5-medium", "label": "Claude Sonnet 5.5", "subtitle": "Code & analyse"},
        ],
    }


@app.post("/api/mobile/chat", dependencies=[Depends(_verify_token)])
def mobile_chat(body: MobileChatPayload):
    import base64
    import re
    import subprocess
    import uuid
    from config import find_agy_binary, WORKSPACE_DIR

    prompt = (body.message or "").strip()
    saved_files: List[Dict[str, str]] = []

    if body.attachments:
        upload_dir = BASE_DIR / "tmp" / "mobile_uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        for att in body.attachments[:8]:
            try:
                raw_name = Path(att.name or "file").name
                safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", raw_name)[:80] or "file"
                dest = upload_dir / f"{uuid.uuid4().hex[:8]}_{safe_name}"
                raw_b64 = att.data_b64 or ""
                if "," in raw_b64 and raw_b64.strip().startswith("data:"):
                    raw_b64 = raw_b64.split(",", 1)[1]
                data = base64.b64decode(raw_b64)
                if len(data) > 25 * 1024 * 1024:
                    continue
                dest.write_bytes(data)
                saved_files.append({
                    "name": safe_name,
                    "mime_type": att.mime_type or "application/octet-stream",
                    "path": str(dest),
                })
            except Exception:
                continue

    if not prompt and not saved_files:
        raise HTTPException(status_code=400, detail="Empty message.")

    if saved_files:
        lines = ["[ATTACHED FILES FROM KYRO MOBILE]"]
        for sf in saved_files:
            kind = "IMAGE" if sf["mime_type"].startswith("image/") else "FILE"
            lines.append(f"- {kind}: {sf['name']} ({sf['mime_type']}) -> `{sf['path']}`")
        lines.append("Please read/inspect these attached file(s) using read_file before answering.")
        user_msg = prompt if prompt else "Analyze these attached file(s) and summarize or respond clearly."
        full_prompt = "\n".join(lines) + "\n\nUser message:\n" + user_msg
    else:
        full_prompt = (
            "[KYRO MOBILE CONTEXT] You can spawn subagents, schedule background research tasks "
            "(tasks.py / self_call.py), and send files or messages directly to Telegram (tg_send.py --file) when needed.\n\n"
            + kyro_voice_engine.PHONE_CONTROL_PROMPT
            + "\n\n"
            + prompt
        )

    bin_path = find_agy_binary()
    if not bin_path:
        return {"ok": False, "error": "Antigravity CLI (agy) introuvable sur le serveur."}

    cmd = [bin_path, "-p", full_prompt]
    if body.model:
        cmd.extend(["--model", body.model])

    timeout_sec = max(15, min(int(body.timeout or 120), 300))
    kwargs: Dict[str, Any] = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "cwd": str(WORKSPACE_DIR if WORKSPACE_DIR.exists() else BASE_DIR),
        "timeout": timeout_sec,
    }
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    try:
        res = subprocess.run(cmd, **kwargs)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"Timeout après {timeout_sec}s."}
    except Exception as e:
        return {"ok": False, "error": str(e)}

    raw_reply = (res.stdout or "").strip() or (res.stderr or "").strip()
    reply, phone_actions = kyro_voice_engine.extract_phone_actions(raw_reply)
    if not reply and phone_actions:
        reply = "C'est fait."
    sent_tg = False
    if body.send_telegram and reply:
        tg_res = send_telegram_webhook_message(message=reply[:3800], title="KYRO Mobile")
        sent_tg = bool(tg_res.get("ok"))

    return {
        "ok": res.returncode == 0,
        "reply": reply,
        "phone_actions": phone_actions,
        "returncode": res.returncode,
        "sent_telegram": sent_tg,
        "attachments": [{"name": sf["name"], "mime_type": sf["mime_type"]} for sf in saved_files],
    }


# --- Real-Time Approval Queue (for UIA / PC sensitive actions) ---
import threading as _threading
import time as _time

_APPROVAL_LOCK = _threading.Lock()
_APPROVALS: Dict[str, Dict[str, Any]] = {}


class ApprovalCreatePayload(BaseModel):
    source: str = "PC"
    window: str = ""
    action: str
    detail: str = ""
    ttl_seconds: int = 120


class ApprovalDecisionPayload(BaseModel):
    decision: str  # "allow" | "deny"


def _prune_approvals() -> None:
    now = _time.time()
    for aid, item in list(_APPROVALS.items()):
        if item["status"] == "pending" and now >= item["expires_at"]:
            item["status"] = "expired"
        if now - item["created_at"] > 3600:
            _APPROVALS.pop(aid, None)


@app.get("/api/mobile/approvals", dependencies=[Depends(_verify_token)])
def mobile_list_approvals(status: Optional[str] = "pending"):
    with _APPROVAL_LOCK:
        _prune_approvals()
        items = list(_APPROVALS.values())
        if status and status != "all":
            items = [x for x in items if x["status"] == status]
        items.sort(key=lambda x: x["created_at"], reverse=True)
    return {"ok": True, "approvals": items}


@app.post("/api/mobile/approvals", dependencies=[Depends(_verify_token)])
def mobile_create_approval(body: ApprovalCreatePayload):
    now = _time.time()
    ttl = max(15, min(int(body.ttl_seconds or 120), 600))
    aid = secrets.token_hex(6)
    item = {
        "id": aid,
        "source": (body.source or "PC")[:40],
        "window": (body.window or "")[:80],
        "action": (body.action or "")[:120],
        "detail": (body.detail or "")[:300],
        "status": "pending",
        "created_at": now,
        "expires_at": now + ttl,
        "decided_at": None,
    }
    with _APPROVAL_LOCK:
        _prune_approvals()
        _APPROVALS[aid] = item
    return {"ok": True, "approval": item}


@app.get("/api/mobile/approvals/{approval_id}", dependencies=[Depends(_verify_token)])
def mobile_get_approval(approval_id: str):
    with _APPROVAL_LOCK:
        _prune_approvals()
        item = _APPROVALS.get(approval_id)
        if not item:
            raise HTTPException(status_code=404, detail="Approval request not found.")
    return {"ok": True, "approval": item}


@app.post("/api/mobile/approvals/{approval_id}/decide", dependencies=[Depends(_verify_token)])
def mobile_decide_approval(approval_id: str, body: ApprovalDecisionPayload):
    dec = (body.decision or "").strip().lower()
    if dec not in ("allow", "deny"):
        raise HTTPException(status_code=400, detail="decision must be 'allow' or 'deny'.")
    with _APPROVAL_LOCK:
        _prune_approvals()
        item = _APPROVALS.get(approval_id)
        if not item:
            raise HTTPException(status_code=404, detail="Approval request not found.")
        if item["status"] != "pending":
            return {"ok": False, "error": f"Already {item['status']}.", "approval": item}
        item["status"] = dec
        item["decided_at"] = _time.time()
    return {"ok": True, "approval": item}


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


# --- Low-Latency Voice Call, Voice Selection & Call Report API ---
class VoicePreviewPayload(BaseModel):
    voice: str = kyro_voice_engine.DEFAULT_VOICE
    text: str = "Salut ! Je suis prêt, tu peux me parler quand tu veux."
    rate: str = "+6%"


class VoiceTranscribePayload(BaseModel):
    audio_b64: str
    ext: str = ".ogg"
    language: Optional[str] = "fr"


class VoiceCallStartPayload(BaseModel):
    agent_name: str = "KYRO"
    model: str = "gemini-helium-high"
    voice: Optional[str] = None
    rate: str = "+6%"
    source: str = "mobile"


class VoiceTurnPayload(BaseModel):
    call_id: Optional[str] = None
    text: Optional[str] = None
    audio_b64: Optional[str] = None
    audio_ext: str = ".wav"
    language: str = "fr"
    model: Optional[str] = None
    voice: Optional[str] = None
    rate: str = "+6%"
    return_audio: bool = True
    agent_name: str = "KYRO"
    source: str = "mobile"


class VoiceCallEndPayload(BaseModel):
    call_id: str
    send_telegram: bool = True


@app.get("/api/voice/voices", dependencies=[Depends(_verify_token)])
def voice_list_voices():
    return {
        "ok": True,
        "default_voice": kyro_voice_engine.DEFAULT_VOICE,
        "voices": kyro_voice_engine.VOICE_CATALOG,
    }


@app.post("/api/voice/preview", dependencies=[Depends(_verify_token)])
async def voice_preview(body: VoicePreviewPayload):
    import base64
    mp3 = await kyro_voice_engine.synthesize_mp3_bytes(body.text, voice=body.voice, rate=body.rate)
    return {
        "ok": bool(mp3),
        "voice": kyro_voice_engine.resolve_voice(body.voice),
        "audio_mime": "audio/mpeg",
        "audio_b64": base64.b64encode(mp3).decode("ascii") if mp3 else "",
    }


@app.post("/api/voice/transcribe", dependencies=[Depends(_verify_token)])
async def voice_transcribe(body: VoiceTranscribePayload):
    import asyncio
    import base64
    raw = body.audio_b64 or ""
    if "," in raw and raw.strip().startswith("data:"):
        raw = raw.split(",", 1)[1]
    data = base64.b64decode(raw)
    ext = body.ext if (body.ext or "").startswith(".") else f".{body.ext or 'ogg'}"
    text = await asyncio.to_thread(kyro_voice_engine.transcribe_audio_bytes, data, ext, body.language)
    return {"ok": True, "text": text}


@app.post("/api/voice/call/start", dependencies=[Depends(_verify_token)])
async def voice_call_start(body: VoiceCallStartPayload):
    import asyncio
    sess = kyro_voice_engine.start_call(
        agent_name=body.agent_name,
        model=body.model,
        voice=body.voice,
        rate=body.rate,
        source=body.source,
    )
    # Pre-warm persistent agy process in background so turn 1 is fast
    asyncio.create_task(kyro_voice_engine.prewarm_voice_session(sess.model))
    return {
        "ok": True,
        "call_id": sess.call_id,
        "agent_name": sess.agent_name,
        "model": sess.model,
        "voice": sess.voice,
        "rate": sess.rate,
    }


@app.post("/api/voice/turn", dependencies=[Depends(_verify_token)])
async def voice_call_turn(body: VoiceTurnPayload):
    import asyncio
    import base64
    t0 = _time.time()

    sess = kyro_voice_engine.get_call(body.call_id)
    if sess is None:
        sess = kyro_voice_engine.start_call(
            agent_name=body.agent_name,
            model=body.model or "gemini-helium-high",
            voice=body.voice,
            rate=body.rate,
            source=body.source,
        )
    if body.model:
        sess.model = body.model
    if body.voice:
        sess.voice = kyro_voice_engine.resolve_voice(body.voice)
    if body.rate:
        sess.rate = body.rate

    user_text = (body.text or "").strip()
    if not user_text and body.audio_b64:
        raw = body.audio_b64
        if "," in raw and raw.strip().startswith("data:"):
            raw = raw.split(",", 1)[1]
        audio_bytes = base64.b64decode(raw)
        ext = body.audio_ext if body.audio_ext.startswith(".") else f".{body.audio_ext}"
        user_text = await asyncio.to_thread(
            kyro_voice_engine.transcribe_audio_bytes, audio_bytes, ext, body.language
        )

    if not user_text:
        return {"ok": False, "error": "Aucun audio ou texte détecté.", "call_id": sess.call_id}

    if sess.is_duplicate_user_turn(user_text, window_s=4.0):
        return {
            "ok": True,
            "duplicate": True,
            "call_id": sess.call_id,
            "user_text": user_text,
            "reply": "",
            "spoken_text": "",
            "audio_mime": "audio/mpeg",
            "audio_b64": "",
            "voice": sess.voice,
            "latency_ms": 0,
            "turns_count": len(sess.turns),
        }

    sess.add_turn("user", user_text)
    ok, raw_reply, lane = await kyro_voice_engine.run_voice_turn_smart(
        user_text, sess, pro_model=sess.model or "gemini-helium-medium", timeout_sec=180
    )
    reply, phone_actions = kyro_voice_engine.extract_phone_actions(raw_reply)
    if not reply and phone_actions:
        reply = "C'est fait."
    sess.add_turn("assistant", reply)

    spoken = kyro_voice_engine.clean_text_for_speech(reply, max_chars=550)
    audio_b64 = ""
    if body.return_audio and spoken:
        mp3 = await kyro_voice_engine.synthesize_mp3_bytes(spoken, voice=sess.voice, rate=sess.rate or "+10%")
        if mp3:
            audio_b64 = base64.b64encode(mp3).decode("ascii")

    latency_ms = int((_time.time() - t0) * 1000)
    return {
        "ok": ok,
        "call_id": sess.call_id,
        "lane": lane,
        "user_text": user_text,
        "reply": reply,
        "phone_actions": phone_actions,
        "spoken_text": spoken,
        "audio_mime": "audio/mpeg",
        "audio_b64": audio_b64,
        "voice": sess.voice,
        "latency_ms": latency_ms,
        "turns_count": len(sess.turns),
    }


@app.post("/api/voice/call/end", dependencies=[Depends(_verify_token)])
async def voice_call_end(body: VoiceCallEndPayload):
    import asyncio
    sess = kyro_voice_engine.get_call(body.call_id)
    if sess is None:
        return {"ok": True, "call_id": body.call_id, "turns_count": 0}
    # Run summary + Telegram delivery asynchronously so Hangup is instant (0ms wait)
    asyncio.create_task(asyncio.to_thread(kyro_voice_engine.finalize_call, sess, body.send_telegram))
    return {
        "ok": True,
        "call_id": sess.call_id,
        "turns_count": len(sess.turns),
        "queued": True,
    }


@app.websocket("/ws/voice")
async def ws_voice_stream(ws: WebSocket):
    """Low-latency streaming voice WebSocket (sentence-by-sentence MP3 streaming)."""
    import asyncio
    import base64

    conf = _load_server_conf()
    expected = conf.get("token", "")
    token = (ws.query_params.get("token") or "").strip()
    if not token:
        auth = ws.headers.get("authorization") or ""
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
    if not expected or not token or not secrets.compare_digest(token, expected):
        await ws.close(code=1008)
        return

    await ws.accept()
    sess = None
    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            mtype = (msg.get("type") or "").lower()

            if mtype == "start":
                sess = kyro_voice_engine.start_call(
                    agent_name=str(msg.get("agent_name") or "KYRO"),
                    model=str(msg.get("model") or "gemini-helium-high"),
                    voice=msg.get("voice"),
                    rate=str(msg.get("rate") or "+6%"),
                    source=str(msg.get("source") or "ws"),
                )
                await ws.send_json({
                    "type": "started",
                    "call_id": sess.call_id,
                    "voice": sess.voice,
                    "model": sess.model,
                })

            elif mtype == "turn":
                if sess is None:
                    sess = kyro_voice_engine.start_call(
                        agent_name=str(msg.get("agent_name") or "KYRO"),
                        model=str(msg.get("model") or "gemini-helium-high"),
                        voice=msg.get("voice"),
                        rate=str(msg.get("rate") or "+6%"),
                        source=str(msg.get("source") or "ws"),
                    )
                if msg.get("voice"):
                    sess.voice = kyro_voice_engine.resolve_voice(msg.get("voice"))
                if msg.get("model"):
                    sess.model = str(msg.get("model"))

                user_text = str(msg.get("text") or "").strip()
                if not user_text and msg.get("audio_b64"):
                    await ws.send_json({"type": "status", "state": "transcribing"})
                    ab = base64.b64decode(msg["audio_b64"])
                    ext = str(msg.get("audio_ext") or ".wav")
                    user_text = await asyncio.to_thread(
                        kyro_voice_engine.transcribe_audio_bytes, ab, ext, msg.get("language") or "fr"
                    )
                if not user_text:
                    await ws.send_json({"type": "error", "error": "Empty voice turn."})
                    continue

                if sess.is_duplicate_user_turn(user_text, window_s=3.5):
                    await ws.send_json({"type": "turn_done", "call_id": sess.call_id, "duplicate": True})
                    continue

                t0 = _time.time()
                await ws.send_json({"type": "user_transcript", "text": user_text})
                await ws.send_json({"type": "status", "state": "thinking"})
                sess.add_turn("user", user_text)

                # Instant progressive feedback: if this turn needs the slower Pro agent/tools,
                # speak a short natural ack IMMEDIATELY instead of leaving dead silence!
                rate = str(msg.get("rate") or sess.rate or "+10%")
                lane_mode = str(msg.get("lane_mode") or "smart").lower()
                turn_timeout = max(30, min(int(msg.get("timeout_sec") or 180), 300))
                is_pro = (lane_mode == "pro") or (lane_mode != "fast" and kyro_voice_engine.needs_pro_agent(user_text))

                await ws.send_json({
                    "type": "activity",
                    "phase": "pro" if is_pro else "fast",
                    "label": "Analyse & outils..." if is_pro else "Réponse rapide...",
                })

                if is_pro:
                    ack_text = kyro_voice_engine.pick_pro_ack(user_text)
                    await ws.send_json({
                        "type": "progress_note",
                        "text": ack_text,
                        "call_id": sess.call_id,
                    })
                    try:
                        ack_mp3 = await kyro_voice_engine.synthesize_mp3_bytes(
                            ack_text, voice=sess.voice, rate=rate
                        )
                        if ack_mp3:
                            await ws.send_json({
                                "type": "audio_chunk",
                                "index": -1,
                                "total": 1,
                                "is_ack": True,
                                "text": ack_text,
                                "audio_mime": "audio/mpeg",
                                "data_b64": base64.b64encode(ack_mp3).decode("ascii"),
                            })
                    except Exception:
                        pass

                ok, raw_reply, lane = await kyro_voice_engine.run_voice_turn_smart(
                    user_text, sess, pro_model=sess.model or "gemini-helium-medium", timeout_sec=turn_timeout
                )
                reply, phone_actions = kyro_voice_engine.extract_phone_actions(raw_reply)
                if not reply and phone_actions:
                    reply = "C'est fait."
                sess.add_turn("assistant", reply)
                llm_ms = int((_time.time() - t0) * 1000)

                await ws.send_json({
                    "type": "reply",
                    "ok": ok,
                    "text": reply,
                    "phone_actions": phone_actions,
                    "call_id": sess.call_id,
                    "lane": lane,
                    "latency_ms": llm_ms,
                })
                sentences = kyro_voice_engine.split_into_sentences(reply)
                await ws.send_json({"type": "status", "state": "speaking", "chunks": len(sentences)})
                if sentences:
                    # Prefetch ALL sentences concurrently so chunk 2, 3... are ready BEFORE chunk 1 finishes playing (gapless!)
                    tasks = [
                        asyncio.create_task(
                            kyro_voice_engine.synthesize_mp3_bytes(sent, voice=sess.voice, rate=rate)
                        )
                        for sent in sentences
                    ]
                    for idx, (sent, task) in enumerate(zip(sentences, tasks)):
                        mp3 = await task
                        if mp3:
                            await ws.send_json({
                                "type": "audio_chunk",
                                "index": idx,
                                "total": len(sentences),
                                "text": sent,
                                "audio_mime": "audio/mpeg",
                                "data_b64": base64.b64encode(mp3).decode("ascii"),
                            })
                await ws.send_json({"type": "turn_done", "call_id": sess.call_id})

            elif mtype == "end":
                if sess is not None:
                    await ws.send_json({"type": "status", "state": "summarizing"})
                    report = await asyncio.to_thread(
                        kyro_voice_engine.finalize_call, sess, bool(msg.get("send_telegram", True))
                    )
                    await ws.send_json({"type": "call_report", **report})
                    sess = None
                else:
                    await ws.send_json({"type": "call_report", "ok": True, "turns_count": 0})
    except WebSocketDisconnect:
        if sess is not None and not sess.ended and sess.turns:
            try:
                await asyncio.to_thread(kyro_voice_engine.finalize_call, sess, True)
            except Exception:
                pass
    except Exception:
        pass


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
