"""
backends.py - Unified Multi-Backend Execution Engine for Antigravity Telegram Agent
Supports 5 interchangeable AI backends with capability adaptation:
  1. agy         : Google Antigravity CLI (persistent warm stream-json session)
  2. claude_code : Anthropic Claude Code CLI (`claude -p --output-format stream-json`)
  3. opencode    : OpenCode CLI (`opencode run --format json`, multi-provider)
  4. openai_api  : Direct OpenAI-compatible APIs (OpenRouter, Groq, Cerebras, Mistral, DeepSeek...)
  5. local       : Local LLM servers (Ollama, LM Studio, llama.cpp via OpenAI-compatible /v1)

Every backend exposes the same `execute_turn(...)`, `abort()`, and `reset()` interface
and emits normalized streaming callbacks (`on_update`, `on_tool_call`, `on_tool_result`).
"""

import os
import json
import shutil
import asyncio
import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

import httpx

import config
from config import BASE_DIR, WORKSPACE_DIR, IS_WINDOWS, is_path_safe_in_workspace
from agy_session import session_pool, is_quota_error, is_connection_error

logger = logging.getLogger("backends")

BACKEND_AGY = "agy"
BACKEND_CLAUDE_CODE = "claude_code"
BACKEND_OPENCODE = "opencode"
BACKEND_OPENAI_API = "openai_api"
BACKEND_LOCAL = "local"

VALID_BACKENDS = (
    BACKEND_AGY,
    BACKEND_CLAUDE_CODE,
    BACKEND_OPENCODE,
    BACKEND_OPENAI_API,
    BACKEND_LOCAL,
)


@dataclass(frozen=True)
class BackendCapabilities:
    name: str
    display_name: str
    native_streaming: bool
    native_tools: bool
    native_subagents: bool
    native_swarm: bool
    native_plan_mode: bool
    supports_effort: bool
    supports_quotas: bool


CAPABILITIES: Dict[str, BackendCapabilities] = {
    BACKEND_AGY: BackendCapabilities(
        name=BACKEND_AGY,
        display_name="🚀 Antigravity CLI (agy)",
        native_streaming=True,
        native_tools=True,
        native_subagents=True,
        native_swarm=True,
        native_plan_mode=True,
        supports_effort=True,
        supports_quotas=True,
    ),
    BACKEND_CLAUDE_CODE: BackendCapabilities(
        name=BACKEND_CLAUDE_CODE,
        display_name="📜 Claude Code CLI (claude)",
        native_streaming=True,
        native_tools=True,
        native_subagents=True,
        native_swarm=False,
        native_plan_mode=True,
        supports_effort=False,
        supports_quotas=False,
    ),
    BACKEND_OPENCODE: BackendCapabilities(
        name=BACKEND_OPENCODE,
        display_name="🧩 OpenCode CLI (opencode)",
        native_streaming=True,
        native_tools=True,
        native_subagents=False,
        native_swarm=False,
        native_plan_mode=False,
        supports_effort=False,
        supports_quotas=False,
    ),
    BACKEND_OPENAI_API: BackendCapabilities(
        name=BACKEND_OPENAI_API,
        display_name="🌐 OpenAI-Compatible API (OpenRouter/Groq...)",
        native_streaming=False,
        native_tools=True,
        native_subagents=False,
        native_swarm=False,
        native_plan_mode=False,
        supports_effort=False,
        supports_quotas=False,
    ),
    BACKEND_LOCAL: BackendCapabilities(
        name=BACKEND_LOCAL,
        display_name="🏠 Local LLM (Ollama / LM Studio)",
        native_streaming=False,
        native_tools=True,
        native_subagents=False,
        native_swarm=False,
        native_plan_mode=False,
        supports_effort=False,
        supports_quotas=False,
    ),
}


def get_backend_capabilities(backend_name: str) -> BackendCapabilities:
    return CAPABILITIES.get(backend_name, CAPABILITIES[BACKEND_AGY])


def detect_available_backends(settings: Optional[Dict[str, Any]] = None) -> Dict[str, Dict[str, Any]]:
    """Probe which backends are installed or configured on this host."""
    st = settings or {}
    agy_bin = config.find_agy_binary(st.get("agy_bin_path"))
    claude_bin = shutil.which("claude")
    opencode_bin = shutil.which("opencode")
    api_key = (st.get("api_key") or os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY") or "").strip()
    api_base = (st.get("api_base_url") or os.getenv("OPENAI_BASE_URL") or "").strip()
    local_base = (st.get("local_base_url") or os.getenv("LOCAL_LLM_BASE_URL") or "http://localhost:11434/v1").strip()

    return {
        BACKEND_AGY: {"available": bool(agy_bin), "detail": agy_bin or "not found"},
        BACKEND_CLAUDE_CODE: {"available": bool(claude_bin), "detail": claude_bin or "not found"},
        BACKEND_OPENCODE: {"available": bool(opencode_bin), "detail": opencode_bin or "not found"},
        BACKEND_OPENAI_API: {
            "available": bool(api_key or api_base),
            "detail": api_base or ("key configured" if api_key else "no API key/URL"),
        },
        BACKEND_LOCAL: {
            "available": bool(local_base),
            "detail": local_base,
        },
    }


def adapt_prompt_for_backend(prompt: str, backend_name: str, settings: Dict[str, Any]) -> str:
    """
    Adapt Antigravity-specific workflow instructions (subagents, swarm, plan mode)
    so every provider delivers consistent behavior within its native capabilities.
    """
    caps = get_backend_capabilities(backend_name)
    mode = (settings.get("mode") or "auto-approve").lower()
    notes: List[str] = []

    if not caps.native_plan_mode and mode == "plan":
        notes.append(
            "[PLAN MODE - READ-ONLY ADAPTATION]\n"
            "You are in READ-ONLY / PLAN mode. Do NOT modify, create, or delete files, "
            "and do NOT run state-changing shell commands. Analyze and output a clear plan only."
        )

    if not caps.native_swarm and ("swarm(" in prompt or "SWARM MODE" in prompt):
        notes.append(
            "[BACKEND ADAPTATION: SINGLE-AGENT SEQUENTIAL EXECUTION]\n"
            "This backend does not support the native `swarm` board tool. "
            "Decompose the mission into clear phases and execute each phase sequentially yourself, "
            "verifying each step before moving to the next."
        )

    if not caps.native_subagents and ("invoke_subagent(" in prompt or "MAKER-CHECKER" in prompt):
        notes.append(
            "[BACKEND ADAPTATION: SELF-CRITIQUE VERIFICATION]\n"
            "This backend does not support `invoke_subagent`. After completing your implementation, "
            "perform a dedicated, adversarial second-pass review of all modified files and test outputs, "
            "fix any issues found, and report the final verification status."
        )

    if not notes:
        return prompt
    return "\n\n".join(notes) + "\n\n" + prompt


class BaseBackend:
    """Common interface for all AI execution backends."""

    name: str = BACKEND_AGY

    def __init__(self, session_key: str = "default"):
        self.session_key = session_key
        self.last_usage: Dict[str, Any] = {}
        self.has_active_session: bool = False

    async def execute_turn(
        self,
        prompt: str,
        settings: Dict[str, Any],
        on_update: Optional[Callable[[str, str], Awaitable[None]]] = None,
        on_tool_call: Optional[Callable[[str, Dict[str, Any]], Awaitable[None]]] = None,
        on_tool_result: Optional[Callable[[str, str], Awaitable[None]]] = None,
        timeout: float = 600.0,
    ) -> Tuple[str, bool, bool]:
        raise NotImplementedError

    async def abort(self) -> None:
        pass

    async def reset(self) -> None:
        self.has_active_session = False
        self.last_usage = {}


class AntigravityBackend(BaseBackend):
    """Native Google Antigravity CLI backend backed by persistent agy_session."""

    name = BACKEND_AGY

    def __init__(self, session_key: str = "default", default_workspace: Optional[Path] = None):
        super().__init__(session_key)
        self._default_workspace = default_workspace

    def _get_session(self, settings: Dict[str, Any]):
        ws = Path(settings.get("workspace_dir", str(self._default_workspace or WORKSPACE_DIR)))
        return session_pool.get_session(self.session_key, default_workspace=ws)

    async def execute_turn(
        self,
        prompt: str,
        settings: Dict[str, Any],
        on_update: Optional[Callable[[str, str], Awaitable[None]]] = None,
        on_tool_call: Optional[Callable[[str, Dict[str, Any]], Awaitable[None]]] = None,
        on_tool_result: Optional[Callable[[str, str], Awaitable[None]]] = None,
        timeout: float = 600.0,
    ) -> Tuple[str, bool, bool]:
        sess = self._get_session(settings)
        res, ok, quota = await sess.execute_turn(
            prompt=prompt,
            settings=settings,
            on_update=on_update,
            on_tool_call=on_tool_call,
            on_tool_result=on_tool_result,
            timeout=timeout,
        )
        self.last_usage = dict(sess.last_usage)
        self.has_active_session = sess.has_active_session
        return res, ok, quota

    async def abort(self) -> None:
        sess = session_pool.get_session(self.session_key)
        await sess.abort()

    async def reset(self) -> None:
        sess = session_pool.get_session(self.session_key)
        await sess.reset()
        await super().reset()


class ClaudeCodeBackend(BaseBackend):
    """Anthropic Claude Code CLI (`claude -p --output-format stream-json --verbose`)."""

    name = BACKEND_CLAUDE_CODE

    def __init__(self, session_key: str = "default"):
        super().__init__(session_key)
        self._proc: Optional[asyncio.subprocess.Process] = None

    async def execute_turn(
        self,
        prompt: str,
        settings: Dict[str, Any],
        on_update: Optional[Callable[[str, str], Awaitable[None]]] = None,
        on_tool_call: Optional[Callable[[str, Dict[str, Any]], Awaitable[None]]] = None,
        on_tool_result: Optional[Callable[[str, str], Awaitable[None]]] = None,
        timeout: float = 600.0,
    ) -> Tuple[str, bool, bool]:
        bin_path = shutil.which("claude")
        if not bin_path:
            return "❌ Claude Code CLI (`claude`) not found in PATH.", False, False

        adapted = adapt_prompt_for_backend(prompt, self.name, settings)
        ws_dir = Path(settings.get("workspace_dir", str(WORKSPACE_DIR)))
        mode = (settings.get("mode") or "auto-approve").lower()
        cc_model = (settings.get("claude_code_model") or "").strip()

        cmd = [bin_path, "-p", adapted, "--output-format", "stream-json", "--verbose"]
        if self.has_active_session:
            cmd.append("--continue")
        if cc_model:
            cmd.extend(["--model", cc_model])
        if mode == "auto-approve":
            cmd.append("--dangerously-skip-permissions")
        elif mode == "plan":
            cmd.extend(["--permission-mode", "plan"])
        else:
            cmd.extend(["--permission-mode", "acceptEdits"])

        try:
            self._proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(ws_dir),
            )
            final_text_parts: List[str] = []
            result_text = ""

            async def _read_stream():
                nonlocal result_text
                assert self._proc and self._proc.stdout
                while True:
                    line_b = await self._proc.stdout.readline()
                    if not line_b:
                        break
                    line = line_b.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    ev_type = ev.get("type", "")
                    if ev_type == "assistant":
                        msg = ev.get("message") or {}
                        for block in msg.get("content", []):
                            btype = block.get("type")
                            if btype == "text" and block.get("text"):
                                final_text_parts.append(block["text"])
                                if on_update:
                                    await on_update("text", "".join(final_text_parts))
                            elif btype == "tool_use" and on_tool_call:
                                await on_tool_call(block.get("name", "tool"), block.get("input") or {})
                    elif ev_type == "user":
                        msg = ev.get("message") or {}
                        for block in msg.get("content", []):
                            if block.get("type") == "tool_result" and on_tool_result:
                                await on_tool_result("tool", str(block.get("content", ""))[:400])
                    elif ev_type == "result":
                        if ev.get("result"):
                            result_text = str(ev["result"])
                        usage = ev.get("usage") or {}
                        if usage:
                            total = int(usage.get("input_tokens", 0)) + int(usage.get("output_tokens", 0))
                            self.last_usage = {"total_tokens": total, **usage}

            if timeout and timeout > 0:
                await asyncio.wait_for(_read_stream(), timeout=timeout)
                rc = await asyncio.wait_for(self._proc.wait(), timeout=10.0)
            else:
                await _read_stream()
                rc = await self._proc.wait()

            stderr_txt = ""
            if self._proc.stderr:
                stderr_txt = (await self._proc.stderr.read()).decode("utf-8", errors="replace").strip()

            out = result_text or "\n".join(final_text_parts).strip()
            if rc == 0 and out:
                self.has_active_session = True
                return out, True, False
            err = out or stderr_txt or f"Claude Code exited with code {rc}"
            return err, False, is_quota_error(err)
        except asyncio.TimeoutError:
            await self.abort()
            return f"⏱️ Claude Code timed out after {int(timeout)}s.", False, False
        except Exception as e:
            return f"❌ Claude Code error: {e}", False, False
        finally:
            self._proc = None

    async def abort(self) -> None:
        if self._proc and self._proc.returncode is None:
            try:
                self._proc.terminate()
            except Exception:
                pass


class OpenCodeBackend(BaseBackend):
    """OpenCode CLI (`opencode run --format json`) supporting multi-provider models."""

    name = BACKEND_OPENCODE

    def __init__(self, session_key: str = "default"):
        super().__init__(session_key)
        self._proc: Optional[asyncio.subprocess.Process] = None

    async def execute_turn(
        self,
        prompt: str,
        settings: Dict[str, Any],
        on_update: Optional[Callable[[str, str], Awaitable[None]]] = None,
        on_tool_call: Optional[Callable[[str, Dict[str, Any]], Awaitable[None]]] = None,
        on_tool_result: Optional[Callable[[str, str], Awaitable[None]]] = None,
        timeout: float = 600.0,
    ) -> Tuple[str, bool, bool]:
        bin_path = shutil.which("opencode")
        if not bin_path:
            return "❌ OpenCode CLI (`opencode`) not found in PATH.", False, False

        adapted = adapt_prompt_for_backend(prompt, self.name, settings)
        ws_dir = Path(settings.get("workspace_dir", str(WORKSPACE_DIR)))
        oc_model = (settings.get("opencode_model") or "").strip()

        cmd = [bin_path, "run", "--format", "json"]
        if oc_model:
            cmd.extend(["--model", oc_model])
        if self.has_active_session:
            cmd.append("--continue")
        cmd.append(adapted)

        try:
            self._proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(ws_dir),
            )
            text_parts: List[str] = []

            async def _read_stream():
                assert self._proc and self._proc.stdout
                while True:
                    line_b = await self._proc.stdout.readline()
                    if not line_b:
                        break
                    line = line_b.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        text_parts.append(line)
                        continue

                    ev_type = ev.get("type", "")
                    part = ev.get("part") or ev
                    if ev_type == "text" or part.get("type") == "text":
                        txt = part.get("text") or ev.get("text") or ""
                        if txt:
                            text_parts.append(txt)
                            if on_update:
                                await on_update("text", "".join(text_parts))
                    elif ev_type == "tool_use" and on_tool_call:
                        tool_name = part.get("tool") or part.get("name") or "tool"
                        await on_tool_call(tool_name, part.get("state", {}).get("input") or {})
                    elif ev_type == "step_finish":
                        tokens = part.get("tokens") or {}
                        if tokens:
                            total = int(tokens.get("input", 0)) + int(tokens.get("output", 0))
                            self.last_usage = {"total_tokens": total, **tokens}

            if timeout and timeout > 0:
                await asyncio.wait_for(_read_stream(), timeout=timeout)
                rc = await asyncio.wait_for(self._proc.wait(), timeout=10.0)
            else:
                await _read_stream()
                rc = await self._proc.wait()

            stderr_txt = ""
            if self._proc.stderr:
                stderr_txt = (await self._proc.stderr.read()).decode("utf-8", errors="replace").strip()

            out = "\n".join(text_parts).strip()
            if rc == 0 and out:
                self.has_active_session = True
                return out, True, False
            err = out or stderr_txt or f"OpenCode exited with code {rc}"
            return err, False, is_quota_error(err)
        except asyncio.TimeoutError:
            await self.abort()
            return f"⏱️ OpenCode timed out after {int(timeout)}s.", False, False
        except Exception as e:
            return f"❌ OpenCode error: {e}", False, False
        finally:
            self._proc = None

    async def abort(self) -> None:
        if self._proc and self._proc.returncode is None:
            try:
                self._proc.terminate()
            except Exception:
                pass


# Tool definitions for OpenAI-compatible API & Local LLM backends
_AGENT_TOOLS_READONLY: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file from the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative or absolute path inside workspace"},
                    "start_line": {"type": "integer", "description": "1-based start line (optional)"},
                    "end_line": {"type": "integer", "description": "1-based end line (optional)"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List files and folders in a workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path (default '.')"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a text substring across files in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Text to search for"},
                    "path": {"type": "string", "description": "Subdirectory to search (default '.')"},
                },
                "required": ["query"],
            },
        },
    },
]

_AGENT_TOOLS_WRITE: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a text file inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path inside workspace"},
                    "content": {"type": "string", "description": "Full file content"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Execute a shell command inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to run"},
                },
                "required": ["command"],
            },
        },
    },
]


def _resolve_ws_path(raw_path: str, ws_dir: Path) -> Optional[Path]:
    p = Path(raw_path or ".")
    target = p if p.is_absolute() else (ws_dir / p)
    if is_path_safe_in_workspace(target, workspace_dir=ws_dir, extra_dirs=[BASE_DIR]):
        return target.resolve()
    return None


def _execute_local_tool(name: str, args: Dict[str, Any], ws_dir: Path, allow_write: bool) -> str:
    try:
        if name == "read_file":
            target = _resolve_ws_path(args.get("path", ""), ws_dir)
            if not target or not target.is_file():
                return f"Error: File not found or outside workspace: {args.get('path')}"
            lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
            start = max(1, int(args.get("start_line") or 1))
            end = min(len(lines), int(args.get("end_line") or min(len(lines), start + 250)))
            snippet = "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))
            return snippet[:12000]

        if name == "list_dir":
            target = _resolve_ws_path(args.get("path", "."), ws_dir)
            if not target or not target.is_dir():
                return f"Error: Directory not found or outside workspace: {args.get('path')}"
            entries = sorted(p.name + ("/" if p.is_dir() else "") for p in target.iterdir())
            return "\n".join(entries[:200]) or "(empty directory)"

        if name == "search_files":
            target = _resolve_ws_path(args.get("path", "."), ws_dir)
            query = str(args.get("query", ""))
            if not target or not target.is_dir() or not query:
                return "Error: Invalid search path or empty query."
            hits: List[str] = []
            for root, dirs, files in os.walk(target):
                dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "__pycache__")]
                for fn in files:
                    fp = Path(root) / fn
                    if fp.stat().st_size > 512_000:
                        continue
                    try:
                        for idx, ln in enumerate(fp.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                            if query in ln:
                                hits.append(f"{fp.relative_to(ws_dir)}:{idx}: {ln.strip()[:120]}")
                                if len(hits) >= 40:
                                    return "\n".join(hits)
                    except Exception:
                        continue
            return "\n".join(hits) or "No matches found."

        if name == "write_file":
            if not allow_write:
                return "Error: write_file is disabled in plan/read-only mode."
            target = _resolve_ws_path(args.get("path", ""), ws_dir)
            if not target:
                return f"Error: Path outside workspace: {args.get('path')}"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(str(args.get("content", "")), encoding="utf-8")
            return f"OK: Wrote {target}"

        if name == "run_command":
            if not allow_write:
                return "Error: run_command is disabled in plan/read-only mode."
            cmd = str(args.get("command", "")).strip()
            if not cmd:
                return "Error: Empty command."
            proc = subprocess.run(
                cmd,
                shell=True,
                cwd=str(ws_dir),
                capture_output=True,
                text=True,
                timeout=60,
            )
            out = (proc.stdout + "\n" + proc.stderr).strip()
            return f"[exit={proc.returncode}]\n{out[:8000]}"

        return f"Error: Unknown tool '{name}'"
    except Exception as e:
        return f"Tool error ({name}): {e}"


class OpenAICompatibleBackend(BaseBackend):
    """
    Agentic tool-calling backend for OpenAI-compatible APIs (OpenRouter, Groq,
    Cerebras, Mistral, DeepSeek...) and Local LLM servers (Ollama, LM Studio, llama.cpp).
    """

    def __init__(self, session_key: str = "default", is_local: bool = False):
        super().__init__(session_key)
        self.is_local = is_local
        self.name = BACKEND_LOCAL if is_local else BACKEND_OPENAI_API
        self._history: List[Dict[str, Any]] = []
        self._aborted = False

    async def execute_turn(
        self,
        prompt: str,
        settings: Dict[str, Any],
        on_update: Optional[Callable[[str, str], Awaitable[None]]] = None,
        on_tool_call: Optional[Callable[[str, Dict[str, Any]], Awaitable[None]]] = None,
        on_tool_result: Optional[Callable[[str, str], Awaitable[None]]] = None,
        timeout: float = 600.0,
    ) -> Tuple[str, bool, bool]:
        self._aborted = False
        if self.is_local:
            base_url = (settings.get("local_base_url") or os.getenv("LOCAL_LLM_BASE_URL") or "http://localhost:11434/v1").rstrip("/")
            api_key = (settings.get("local_api_key") or "ollama").strip()
            model = (settings.get("local_model") or os.getenv("LOCAL_LLM_MODEL") or "qwen2.5-coder:7b").strip()
        else:
            base_url = (settings.get("api_base_url") or os.getenv("OPENAI_BASE_URL") or "https://openrouter.ai/api/v1").rstrip("/")
            api_key = (settings.get("api_key") or os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
            model = (settings.get("api_model") or os.getenv("OPENAI_MODEL") or "deepseek/deepseek-chat-v3-0324:free").strip()
            if not api_key:
                return "❌ No API key configured for OpenAI-compatible backend (`api_key` / `OPENROUTER_API_KEY` / `OPENAI_API_KEY`).", False, False

        ws_dir = Path(settings.get("workspace_dir", str(WORKSPACE_DIR)))
        mode = (settings.get("mode") or "auto-approve").lower()
        allow_write = (mode != "plan")
        tools = list(_AGENT_TOOLS_READONLY) + (list(_AGENT_TOOLS_WRITE) if allow_write else [])

        adapted_prompt = adapt_prompt_for_backend(prompt, self.name, settings)
        self._history.append({"role": "user", "content": adapted_prompt})
        if len(self._history) > 30:
            self._history = self._history[-30:]

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        endpoint = f"{base_url}/chat/completions"
        req_timeout = min(float(timeout or 120.0), 180.0)

        try:
            async with httpx.AsyncClient(timeout=req_timeout) as client:
                for _ in range(12):  # Max 12 tool-calling iterations per turn
                    if self._aborted:
                        return "🛑 Execution stopped by user.", False, False

                    payload: Dict[str, Any] = {
                        "model": model,
                        "messages": self._history,
                        "tools": tools,
                        "tool_choice": "auto",
                    }
                    resp = await client.post(endpoint, headers=headers, json=payload)

                    # Some local models/endpoints reject `tools`; retry once without tools
                    if resp.status_code in (400, 422) and "tool" in resp.text.lower():
                        payload.pop("tools", None)
                        payload.pop("tool_choice", None)
                        resp = await client.post(endpoint, headers=headers, json=payload)

                    if resp.status_code >= 400:
                        err_msg = f"HTTP {resp.status_code}: {resp.text[:400]}"
                        return err_msg, False, is_quota_error(err_msg) or resp.status_code == 429

                    data = resp.json()
                    usage = data.get("usage") or {}
                    if usage:
                        self.last_usage = {
                            "total_tokens": int(usage.get("total_tokens", 0)),
                            **usage,
                        }

                    choice = (data.get("choices") or [{}])[0]
                    msg = choice.get("message") or {}
                    content = msg.get("content") or ""
                    tool_calls = msg.get("tool_calls") or []

                    self._history.append(msg)

                    if not tool_calls:
                        self.has_active_session = True
                        if on_update and content:
                            await on_update("text", content)
                        return content.strip() or "(empty response)", True, False

                    for tc in tool_calls:
                        fn = tc.get("function") or {}
                        t_name = fn.get("name", "")
                        try:
                            t_args = json.loads(fn.get("arguments") or "{}")
                        except json.JSONDecodeError:
                            t_args = {}

                        if on_tool_call:
                            await on_tool_call(t_name, t_args)

                        result_str = await asyncio.get_event_loop().run_in_executor(
                            None, _execute_local_tool, t_name, t_args, ws_dir, allow_write
                        )
                        if on_tool_result:
                            await on_tool_result(t_name, result_str[:400])

                        self._history.append({
                            "role": "tool",
                            "tool_call_id": tc.get("id", t_name),
                            "content": result_str,
                        })

                return "⚠️ Reached maximum tool-calling iterations (12).", True, False
        except Exception as e:
            err = f"❌ {self.name} error: {e}"
            return err, False, is_connection_error(err)

    async def abort(self) -> None:
        self._aborted = True

    async def reset(self) -> None:
        self._history.clear()
        await super().reset()


class BackendPool:
    """Per-session pool managing backend instances across all 5 providers."""

    def __init__(self):
        self._backends: Dict[Tuple[str, str], BaseBackend] = {}

    def get_backend(
        self,
        backend_name: str,
        session_key: str = "default",
        default_workspace: Optional[Path] = None,
    ) -> BaseBackend:
        b_name = backend_name if backend_name in VALID_BACKENDS else BACKEND_AGY
        key = (b_name, session_key)
        if key not in self._backends:
            if b_name == BACKEND_AGY:
                self._backends[key] = AntigravityBackend(session_key, default_workspace)
            elif b_name == BACKEND_CLAUDE_CODE:
                self._backends[key] = ClaudeCodeBackend(session_key)
            elif b_name == BACKEND_OPENCODE:
                self._backends[key] = OpenCodeBackend(session_key)
            elif b_name == BACKEND_OPENAI_API:
                self._backends[key] = OpenAICompatibleBackend(session_key, is_local=False)
            elif b_name == BACKEND_LOCAL:
                self._backends[key] = OpenAICompatibleBackend(session_key, is_local=True)
        return self._backends[key]

    async def reset_session(self, session_key: str) -> None:
        for (b_name, s_key), backend in list(self._backends.items()):
            if s_key == session_key:
                await backend.reset()

    async def abort_session(self, session_key: str) -> None:
        for (b_name, s_key), backend in list(self._backends.items()):
            if s_key == session_key:
                await backend.abort()


backend_pool = BackendPool()
