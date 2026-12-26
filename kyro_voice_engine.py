#!/usr/bin/env python3
"""
kyro_voice_engine.py - Low-latency voice call, voice catalog, STT/TTS streaming,
and automatic end-of-call summary + exact transcript export for KYRO Agent.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "tmp" / "call_reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

VOICE_CATALOG: List[Dict[str, str]] = [
    {
        "id": "fr-FR-HenriNeural",
        "label": "Henri (FR)",
        "lang": "fr-FR",
        "gender": "M",
        "desc": "Naturel, clair et posé",
    },
    {
        "id": "fr-FR-DeniseNeural",
        "label": "Denise (FR)",
        "lang": "fr-FR",
        "gender": "F",
        "desc": "Chaleureuse et fluide",
    },
    {
        "id": "fr-FR-RemyMultilingualNeural",
        "label": "Rémy (FR/EN)",
        "lang": "fr-FR",
        "gender": "M",
        "desc": "Multilingue très naturel",
    },
    {
        "id": "fr-FR-VivienneMultilingualNeural",
        "label": "Vivienne (FR/EN)",
        "lang": "fr-FR",
        "gender": "F",
        "desc": "Multilingue expressive",
    },
    {
        "id": "fr-FR-EloiseNeural",
        "label": "Éloïse (FR)",
        "lang": "fr-FR",
        "gender": "F",
        "desc": "Jeune et dynamique",
    },
    {
        "id": "en-US-AndrewMultilingualNeural",
        "label": "Andrew (EN/FR)",
        "lang": "en-US",
        "gender": "M",
        "desc": "Warm multilingual",
    },
    {
        "id": "en-US-AvaMultilingualNeural",
        "label": "Ava (EN/FR)",
        "lang": "en-US",
        "gender": "F",
        "desc": "Crisp multilingual",
    },
    {
        "id": "en-US-BrianMultilingualNeural",
        "label": "Brian (EN/FR)",
        "lang": "en-US",
        "gender": "M",
        "desc": "Natural conversational",
    },
    {
        "id": "en-US-EmmaMultilingualNeural",
        "label": "Emma (EN/FR)",
        "lang": "en-US",
        "gender": "F",
        "desc": "Expressive & smooth",
    },
    {
        "id": "en-GB-RyanNeural",
        "label": "Ryan (EN-GB)",
        "lang": "en-GB",
        "gender": "M",
        "desc": "Calm British voice",
    },
]

DEFAULT_VOICE = "fr-FR-RemyMultilingualNeural"
_VALID_VOICES = {v["id"] for v in VOICE_CATALOG}


def resolve_voice(voice_id: Optional[str]) -> str:
    if voice_id and voice_id.strip() in _VALID_VOICES:
        return voice_id.strip()
    return DEFAULT_VOICE


PHONE_CONTROL_PROMPT = (
    "[ANDROID PHONE CONTROL]\n"
    "The user is on their Android phone with native phone control enabled.\n"
    "When they ask to control their phone, append one or more exact tags at the end of your reply:\n"
    "[[PHONE_ACTION:{\"type\":\"...\"}]]\n"
    "Supported actions:\n"
    "- Alarm: {\"type\":\"set_alarm\",\"hour\":7,\"minute\":30,\"label\":\"Réveil\"}\n"
    "- Timer: {\"type\":\"set_timer\",\"seconds\":300,\"label\":\"Pâtes\"}\n"
    "- Open app: {\"type\":\"open_app\",\"app_name\":\"YouTube\"}\n"
    "- Open URL/search: {\"type\":\"open_url\",\"url\":\"https://www.youtube.com/results?search_query=lofi\"}\n"
    "- Call/Dial: {\"type\":\"dial\",\"number\":\"0612345678\"}\n"
    "- SMS: {\"type\":\"send_sms\",\"number\":\"0612345678\",\"body\":\"Salut\"}\n"
    "- Media: {\"type\":\"media_control\",\"command\":\"play_pause|next|previous|stop\"}\n"
    "- Volume: {\"type\":\"set_volume\",\"level\":50} (or \"up\"/\"down\"/\"mute\")\n"
    "- Flashlight: {\"type\":\"flashlight\",\"on\":true}\n"
    "- Settings: {\"type\":\"open_settings\",\"panel\":\"wifi|bluetooth|display|sound|battery|accessibility|main\"}\n"
    "- UI control (Accessibility): {\"type\":\"click_text\",\"text\":\"Rechercher\"}, "
    "{\"type\":\"type_text\",\"text\":\"bonjour\"}, {\"type\":\"scroll\",\"direction\":\"down|up|left|right\"}, "
    "{\"type\":\"global_action\",\"action\":\"back|home|recents|notifications|screenshot\"}, {\"type\":\"wait\",\"ms\":1200}\n"
    "You can chain multiple [[PHONE_ACTION:...]] tags (e.g. open_app + wait + click_text + type_text).\n"
    "Keep your spoken/written confirmation brief and natural; NEVER mention the JSON tag in your prose."
)

_PHONE_ACTION_RE = re.compile(r"\[\[PHONE_ACTION:(\{.*?\})\]\]", re.DOTALL)


def extract_phone_actions(text: str) -> tuple[str, List[Dict[str, Any]]]:
    """Extract [[PHONE_ACTION:{...}]] directives and return (clean_text, actions_list)."""
    if not text:
        return "", []
    actions: List[Dict[str, Any]] = []
    for m in _PHONE_ACTION_RE.finditer(text):
        raw_json = m.group(1).strip()
        try:
            obj = json.loads(raw_json)
            if isinstance(obj, dict) and obj.get("type"):
                actions.append(obj)
        except Exception:
            continue
    cleaned = _PHONE_ACTION_RE.sub("", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned, actions


def clean_text_for_speech(text: str, max_chars: int = 900) -> str:
    """Strip markdown formatting, phone action tags, URLs, and code blocks for natural spoken output."""
    if not text:
        return ""
    s = _PHONE_ACTION_RE.sub(" ", text)
    s = re.sub(r"```[\s\S]*?```", " ", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"[*_~#>|•]+", " ", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_chars:
        cut = s[:max_chars]
        last_punct = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
        if last_punct > max_chars * 0.5:
            s = cut[: last_punct + 1]
        else:
            s = cut.rstrip() + "..."
    return s


def split_into_sentences(text: str, max_sentences: int = 8) -> List[str]:
    """Split spoken text into short chunks for fast streaming TTS playback."""
    cleaned = clean_text_for_speech(text, max_chars=1400)
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?…])\s+", cleaned)
    chunks: List[str] = []
    buf = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if len(buf) + len(p) + 1 <= 220:
            buf = f"{buf} {p}".strip()
        else:
            if buf:
                chunks.append(buf)
            buf = p
        if len(chunks) >= max_sentences:
            break
    if buf and len(chunks) < max_sentences:
        chunks.append(buf)
    return chunks


async def synthesize_mp3_bytes(
    text: str,
    voice: Optional[str] = None,
    rate: str = "+6%",
    pitch: str = "+0Hz",
) -> bytes:
    """Synthesize text to MP3 bytes via Microsoft Edge Neural TTS (low latency)."""
    import edge_tts

    spoken = clean_text_for_speech(text, max_chars=1200)
    if not spoken:
        return b""
    resolved = resolve_voice(voice)
    comm = edge_tts.Communicate(spoken, voice=resolved, rate=rate, pitch=pitch)
    out = bytearray()
    async for chunk in comm.stream():
        if chunk.get("type") == "audio":
            out.extend(chunk.get("data", b""))
    return bytes(out)


_WHISPER_LOCK = threading.Lock()
_WHISPER_MODEL = None


def _get_whisper_model():
    global _WHISPER_MODEL
    with _WHISPER_LOCK:
        if _WHISPER_MODEL is None:
            from faster_whisper import WhisperModel

            model_size = os.environ.get("KYRO_VOICE_WHISPER_MODEL", "base")
            _WHISPER_MODEL = WhisperModel(model_size, device="cpu", compute_type="int8")
        return _WHISPER_MODEL


def transcribe_audio_bytes(audio_bytes: bytes, suffix: str = ".ogg", language: Optional[str] = None) -> str:
    """Fast local transcription via faster-whisper with VAD silence filtering."""
    if not audio_bytes:
        return ""
    model = _get_whisper_model()
    lang_code = None
    if language:
        low = language.lower()
        if low.startswith("fr"):
            lang_code = "fr"
        elif low.startswith("en"):
            lang_code = "en"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tf:
        tf.write(audio_bytes)
        tmp_path = tf.name
    try:
        segments, _ = model.transcribe(
            tmp_path,
            language=lang_code,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 350},
            beam_size=1,
        )
        return " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


@dataclass
class CallTurn:
    index: int
    role: str  # "user" | "assistant"
    text: str
    ts: str
    elapsed_s: float


@dataclass
class CallSession:
    call_id: str
    agent_name: str
    model: str
    voice: str
    rate: str
    source: str
    started_at: float
    started_iso: str
    turns: List[CallTurn] = field(default_factory=list)
    ended: bool = False
    last_user_text: str = ""
    last_user_ts: float = 0.0

    def is_duplicate_user_turn(self, text: str, window_s: float = 4.0) -> bool:
        norm = re.sub(r"\s+", " ", (text or "").strip().lower())
        if not norm:
            return True
        now = time.time()
        if norm == self.last_user_text and (now - self.last_user_ts) <= window_s:
            return True
        self.last_user_text = norm
        self.last_user_ts = now
        return False

    def add_turn(self, role: str, text: str) -> CallTurn:
        t = CallTurn(
            index=len(self.turns) + 1,
            role=role,
            text=text.strip(),
            ts=datetime.now().strftime("%H:%M:%S"),
            elapsed_s=round(max(0.0, time.time() - self.started_at), 1),
        )
        self.turns.append(t)
        return t

    def build_history_snippet(self, max_turns: int = 8) -> str:
        recent = self.turns[-max_turns:]
        if not recent:
            return ""
        lines = []
        for t in recent:
            speaker = "User" if t.role == "user" else self.agent_name
            lines.append(f"{speaker}: {t.text}")
        return "\n".join(lines)

    def render_transcript(self) -> str:
        dur = int(max(0, time.time() - self.started_at))
        mins, secs = divmod(dur, 60)
        header = [
            f"=== TRANSCRIPTION EXACTE D'APPEL — {self.agent_name} ===",
            f"ID d'appel : {self.call_id}",
            f"Date       : {self.started_iso}",
            f"Source     : {self.source}",
            f"Modèle     : {self.model}",
            f"Voix       : {self.voice}",
            f"Durée      : {mins}m {secs:02d}s",
            f"Échanges   : {len(self.turns)}",
            "=" * 54,
            "",
        ]
        body = []
        for t in self.turns:
            speaker = "TOI" if t.role == "user" else self.agent_name.upper()
            body.append(f"[{t.ts}] {speaker}: {t.text}")
        if not body:
            body.append("(Aucun échange enregistré.)")
        return "\n".join(header + body) + "\n"


_SESSIONS_LOCK = threading.Lock()
_SESSIONS: Dict[str, CallSession] = {}


def start_call(
    agent_name: str = "KYRO",
    model: str = "gemini-helium-high",
    voice: Optional[str] = None,
    rate: str = "+6%",
    source: str = "mobile",
) -> CallSession:
    cid = f"call_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    sess = CallSession(
        call_id=cid,
        agent_name=(agent_name or "KYRO").strip()[:32],
        model=(model or "gemini-helium-high").strip(),
        voice=resolve_voice(voice),
        rate=(rate or "+6%").strip(),
        source=(source or "app").strip()[:24],
        started_at=time.time(),
        started_iso=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    with _SESSIONS_LOCK:
        # Prune sessions older than 6 hours
        now = time.time()
        for k, v in list(_SESSIONS.items()):
            if now - v.started_at > 21600:
                _SESSIONS.pop(k, None)
        _SESSIONS[cid] = sess
    return sess


def get_call(call_id: Optional[str]) -> Optional[CallSession]:
    if not call_id:
        return None
    with _SESSIONS_LOCK:
        return _SESSIONS.get(call_id)


import random

_PRO_ACK_FR = [
    "OK, c'est lancé, je regarde ça tout de suite.",
    "C'est parti, je cherche pour toi.",
    "Je m'en occupe, un instant.",
    "D'accord, je lance la recherche.",
]
_PRO_ACK_EN = [
    "Got it, checking that right now.",
    "On it, looking into it now.",
    "Sure, give me a second.",
]


def pick_pro_ack(user_text: str) -> str:
    """Return a short natural immediate spoken acknowledgement before a slower Pro tool turn."""
    low = (user_text or "").lower()
    en_hints = ("what", "show", "find", "search", "open", "create", "check", "send", "the ", "my ", "please")
    is_en = sum(1 for h in en_hints if h in low) >= 2 and not any(c in low for c in "éèêàùçôî")
    return random.choice(_PRO_ACK_EN if is_en else _PRO_ACK_FR)


def build_voice_prompt(user_text: str, session: Optional[CallSession]) -> str:
    agent_name = session.agent_name if session else "KYRO"
    history = session.build_history_snippet() if session else ""
    parts = [
        f"[LIVE VOICE CALL MODE — {agent_name}]",
        "You are speaking live on a voice call with the user.",
        "Reply ultra-fast and concisely: 1 to 2 short natural sentences max (~15-30 words) unless the user explicitly asks for a detailed explanation.",
        "Jump straight to the result — do NOT start with filler like 'OK je vais chercher' or 'Un instant' because the app already spoke an instant acknowledgement.",
        "No Markdown, no bullet lists, no emojis.",
        "Reply in the exact same language the user speaks (French or English).",
        "If the user asks you to run a tool, spawn a subagent, schedule a task, or send a file on Telegram, do it and confirm in 1 short sentence.",
        PHONE_CONTROL_PROMPT,
    ]
    if history:
        parts.append("\n[RECENT CALL CONTEXT]\n" + history)
    parts.append("\n[USER SPOKE]\n" + user_text.strip())
    return "\n".join(parts)


_WARM_SESSIONS_LOCK = threading.Lock()
_WARM_SESSIONS: Dict[str, Any] = {}
FAST_VOICE_WS = Path("/tmp/kyro_voice_fast_ws")
FAST_VOICE_WS.mkdir(parents=True, exist_ok=True)

_ACTION_RE = re.compile(
    r"\b("
    r"fichier|fichiers|file|files|envoie|envoyer|send|telegram|t[âa]che|t[âa]ches|task|tasks|"
    r"rappel|remind|programme|planifie|schedule|cron|sous-?agent|subagent|agent|swarm|"
    r"serveur|server|docker|pc|windows|clique|click|screenshot|[ée]cran|screen|"
    r"code|script|python|flutter|git|github|commit|push|build|apk|exe|compile|"
    r"recherche|cherche|search|web|internet|m[ée]t[ée]o|weather|news|actualit[ée]|"
    r"cr[ée]e|cr[ée]er|modifie|modifier|supprime|supprimer|lance|lancer|ex[ée]cute|red[ée]marre|"
    r"pdf|photo|image|vid[ée]o|audio|mp3|bilan|calendrier|calendar|mail|email|gmail|"
    r"taobao|vet|minecraft|chameleon|nugget|svarak|resolvepad|kit|becurious|solidtime|affine|jellyfin|kavita"
    r")\b",
    re.IGNORECASE,
)


def needs_pro_agent(user_text: str) -> bool:
    """Return True if the spoken request needs tools, files, subagents, web, or PC/Telegram actions."""
    return bool(_ACTION_RE.search(user_text or ""))


def _get_or_create_warm_session(session_key: str = "voice_fast", workspace: Optional[Path] = None):
    with _WARM_SESSIONS_LOCK:
        sess = _WARM_SESSIONS.get(session_key)
        if sess is None:
            from agy_session import AgySession
            from config import WORKSPACE_DIR
            ws = workspace or (WORKSPACE_DIR if WORKSPACE_DIR.exists() else BASE_DIR)
            sess = AgySession(session_key=session_key, default_workspace=ws)
            _WARM_SESSIONS[session_key] = sess
        return sess


async def prewarm_voice_session(model: str = "gemini-4-hydrogen-low") -> bool:
    """Pre-warm ONLY the single lightweight conversational lane so ARM CPU is never thrashed."""
    try:
        fast = _get_or_create_warm_session("voice_fast", FAST_VOICE_WS)
        return await fast.ensure_warm_process({"model": "gemini-4-hydrogen-low", "effort": "none", "auto_approve": True})
    except Exception:
        return False


async def _try_direct_gemini_fast(prompt: str) -> Optional[str]:
    """Optional sub-second direct Gemini Flash path when GEMINI_API_KEY is configured in .env."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        env_file = BASE_DIR / ".env"
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("GEMINI_API_KEY="):
                    api_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not api_key:
        return None
    try:
        import aiohttp
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 120, "temperature": 0.6, "thinkingConfig": {"thinkingBudget": 0}},
        }
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as http:
            async with http.post(url, json=payload) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                parts = data["candidates"][0]["content"]["parts"]
                txt = "".join(p.get("text", "") for p in parts).strip()
                return txt or None
    except Exception:
        return None


async def run_voice_turn_smart(
    user_text: str,
    session: Optional[CallSession],
    pro_model: str = "gemini-helium-medium",
    timeout_sec: int = 90,
) -> tuple[bool, str, str]:
    """
    Dual-lane smart voice router:
    - 'fast' lane (Direct Gemini Flash if key set, else warm agy gemini-4-hydrogen-low in empty ws):
      ultra-low latency for natural conversation.
    - 'pro' lane (warm agy gemini-helium-medium in full workspace):
      automatically used whenever tools, subagents, tasks, Telegram, files, web, or PC control are needed.
    Returns (ok, reply_text, lane_name).
    """
    prompt = build_voice_prompt(user_text, session)
    if needs_pro_agent(user_text):
        try:
            pro = _get_or_create_warm_session("voice_pro")
            resolved_pro = pro_model if pro_model and "low" not in pro_model else "gemini-helium-medium"
            res_text, ok, _ = await pro.execute_turn(
                prompt,
                {"model": resolved_pro, "effort": "medium", "auto_approve": True},
                timeout=float(timeout_sec),
            )
            if res_text and res_text.strip():
                return ok, res_text.strip(), "pro"
        except Exception:
            pass
        ok, rep = await asyncio.to_thread(run_agy_turn, prompt, pro_model or "gemini-helium-medium", timeout_sec)
        return ok, rep, "pro"

    # Conversational Fast Lane
    direct = await _try_direct_gemini_fast(prompt)
    if direct:
        return True, direct, "flash"

    try:
        fast = _get_or_create_warm_session("voice_fast", FAST_VOICE_WS)
        res_text, ok, _ = await fast.execute_turn(
            prompt,
            {"model": "gemini-4-hydrogen-low", "effort": "none", "auto_approve": True},
            timeout=float(min(timeout_sec, 45)),
        )
        if res_text and res_text.strip():
            return ok, res_text.strip(), "fast"
    except Exception:
        pass

    ok, rep = await asyncio.to_thread(run_agy_turn, prompt, "gemini-4-hydrogen-low", 45)
    return ok, rep, "fast"


async def run_agy_turn_warm(prompt: str, model: str, timeout_sec: int = 90) -> tuple[bool, str]:
    """Backwards-compatible warm turn helper."""
    try:
        warm = _get_or_create_warm_session("voice_pro")
        settings = {"model": model or "gemini-helium-medium", "effort": "none", "auto_approve": True}
        res_text, ok, _ = await warm.execute_turn(prompt, settings, timeout=float(timeout_sec))
        if res_text and res_text.strip():
            return ok, res_text.strip()
    except Exception:
        pass
    return await asyncio.to_thread(run_agy_turn, prompt, model, timeout_sec)


def run_agy_turn(prompt: str, model: str, timeout_sec: int = 120) -> tuple[bool, str]:
    from config import WORKSPACE_DIR, find_agy_binary

    bin_path = find_agy_binary()
    if not bin_path:
        return False, "Antigravity CLI (agy) introuvable sur le serveur."

    cmd = [bin_path, "-p", prompt]
    if model:
        cmd.extend(["--model", model])

    kwargs: Dict[str, Any] = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "cwd": str(WORKSPACE_DIR if WORKSPACE_DIR.exists() else BASE_DIR),
        "timeout": max(15, min(int(timeout_sec), 240)),
    }
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    try:
        res = subprocess.run(cmd, **kwargs)
    except subprocess.TimeoutExpired:
        return False, f"Timeout après {timeout_sec}s."
    except Exception as e:
        return False, str(e)

    reply = (res.stdout or "").strip() or (res.stderr or "").strip() or "C'est fait."
    return res.returncode == 0, reply


def generate_call_summary(session: CallSession) -> str:
    """Create a structured markdown summary of the call."""
    dur = int(max(0, time.time() - session.started_at))
    mins, secs = divmod(dur, 60)
    transcript = session.render_transcript()

    if not session.turns:
        return (
            f"# Bilan d'appel — {session.agent_name}\n\n"
            f"- **Date** : {session.started_iso}\n"
            f"- **Durée** : {mins}m {secs:02d}s\n"
            f"- **Source** : {session.source}\n\n"
            "Aucun échange vocal n'a été enregistré pendant cet appel.\n"
        )

    summary_prompt = (
        "Produce a concise, well-structured French Markdown call summary ('Bilan d'appel') "
        "from the exact transcript below. Do NOT use Markdown tables. Use bold headers and bullet points:\n"
        "- **Résumé global** (2-3 sentences)\n"
        "- **Points clés abordés**\n"
        "- **Décisions / Actions lancées** (subagents, tâches, fichiers envoyés, etc.)\n"
        "- **Suite / À faire**\n\n"
        f"{transcript[:12000]}"
    )
    ok, ai_summary = run_agy_turn(summary_prompt, model="gemini-helium-medium", timeout_sec=60)
    header = (
        f"# Bilan d'appel — {session.agent_name}\n\n"
        f"- **ID** : `{session.call_id}`\n"
        f"- **Date** : {session.started_iso}\n"
        f"- **Durée** : {mins}m {secs:02d}s\n"
        f"- **Échanges** : {len(session.turns)}\n"
        f"- **Source** : {session.source} | **Modèle** : `{session.model}` | **Voix** : `{session.voice}`\n\n"
    )
    if ok and ai_summary.strip():
        return header + ai_summary.strip() + "\n"

    # Deterministic fallback if AI summary timed out
    bullets = []
    for t in session.turns:
        who = "Toi" if t.role == "user" else session.agent_name
        snippet = t.text[:220] + ("..." if len(t.text) > 220 else "")
        bullets.append(f"- **[{t.ts}] {who}** : {snippet}")
    return header + "## Points échangés\n\n" + "\n".join(bullets) + "\n"


def _send_file_to_telegram(file_path: Path, caption: str) -> bool:
    tg_script = BASE_DIR / "tg_send.py"
    if not tg_script.is_file() or not file_path.is_file():
        return False
    venv_py = BASE_DIR / ".venv" / "bin" / "python"
    py = str(venv_py) if venv_py.is_file() else "python3"
    try:
        res = subprocess.run(
            [py, str(tg_script), "--document", str(file_path), "--caption", caption[:950]],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
        )
        return res.returncode == 0
    except Exception:
        return False


def finalize_call(session: CallSession, send_telegram: bool = True) -> Dict[str, Any]:
    with _SESSIONS_LOCK:
        if session.ended:
            return {
                "ok": True,
                "call_id": session.call_id,
                "already_finalized": True,
                "turns_count": len(session.turns),
                "sent_telegram": False,
            }
        session.ended = True
    dur = int(max(0, time.time() - session.started_at))
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    transcript_text = session.render_transcript()
    transcript_path = REPORTS_DIR / f"call_{stamp}_transcript.txt"
    transcript_path.write_text(transcript_text, encoding="utf-8")

    bilan_text = generate_call_summary(session)
    bilan_path = REPORTS_DIR / f"call_{stamp}_bilan.md"
    bilan_path.write_text(bilan_text, encoding="utf-8")

    sent_bilan = False
    sent_transcript = False
    if send_telegram and session.turns:
        sent_bilan = _send_file_to_telegram(
            bilan_path,
            f"📋 Bilan d'appel {session.agent_name} ({dur // 60}m{dur % 60:02d}s — {len(session.turns)} échanges)",
        )
        sent_transcript = _send_file_to_telegram(
            transcript_path,
            f"📝 Transcription exacte — {session.agent_name} ({session.call_id})",
        )

    return {
        "ok": True,
        "call_id": session.call_id,
        "duration_s": dur,
        "turns_count": len(session.turns),
        "bilan_path": str(bilan_path),
        "bilan_text": bilan_text,
        "transcript_path": str(transcript_path),
        "transcript_text": transcript_text,
        "sent_telegram": bool(sent_bilan or sent_transcript),
    }
