import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx

from backends import (
    BACKEND_AGY,
    BACKEND_CLAUDE_CODE,
    BACKEND_OPENCODE,
    BACKEND_OPENAI_API,
    BACKEND_LOCAL,
    OpenAICompatibleBackend,
    adapt_prompt_for_backend,
    backend_pool,
    detect_available_backends,
    get_backend_capabilities,
    _execute_local_tool,
)
from command_manager import CommandManager


def test_backend_capabilities_and_prompt_adaptation():
    agy_caps = get_backend_capabilities(BACKEND_AGY)
    assert agy_caps.native_swarm is True
    assert agy_caps.native_plan_mode is True

    local_caps = get_backend_capabilities(BACKEND_LOCAL)
    assert local_caps.native_tools is True
    assert local_caps.native_swarm is False
    assert local_caps.native_plan_mode is False

    # Plan mode + swarm + double_check adapted cleanly for local/API backends
    raw = "[MAKER-CHECKER] invoke_subagent(TypeName='self') and swarm(action='add')"
    adapted = adapt_prompt_for_backend(raw, BACKEND_LOCAL, {"mode": "plan"})
    assert "[PLAN MODE - READ-ONLY ADAPTATION]" in adapted
    assert "[BACKEND ADAPTATION: SINGLE-AGENT SEQUENTIAL EXECUTION]" in adapted
    assert "[BACKEND ADAPTATION: SELF-CRITIQUE VERIFICATION]" in adapted

    # Antigravity keeps native instructions untouched
    assert adapt_prompt_for_backend(raw, BACKEND_AGY, {"mode": "plan"}) == raw


def test_local_tool_execution_and_sandbox(tmp_path: Path):
    ws = tmp_path / "ws"
    ws.mkdir()

    # Write & read inside workspace
    res_w = _execute_local_tool("write_file", {"path": "hello.txt", "content": "world\nline2"}, ws, allow_write=True)
    assert res_w.startswith("OK:")
    res_r = _execute_local_tool("read_file", {"path": "hello.txt"}, ws, allow_write=False)
    assert "1: world" in res_r

    # Plan mode blocks write_file & run_command
    res_blocked = _execute_local_tool("write_file", {"path": "hello.txt", "content": "x"}, ws, allow_write=False)
    assert "disabled in plan/read-only mode" in res_blocked
    res_cmd_blocked = _execute_local_tool("run_command", {"command": "echo hi"}, ws, allow_write=False)
    assert "disabled in plan/read-only mode" in res_cmd_blocked

    # Path traversal outside workspace is blocked
    outside = tmp_path.parent / "secret.txt"
    res_escape = _execute_local_tool("write_file", {"path": str(outside), "content": "hack"}, ws, allow_write=True)
    assert "outside workspace" in res_escape


def test_openai_compatible_and_local_tool_calling_loop(tmp_path: Path):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "sample.py").write_text("VALUE = 42\n", encoding="utf-8")

    backend = OpenAICompatibleBackend(session_key="test_local", is_local=True)
    tool_events = []

    async def on_tool_call(name, args):
        tool_events.append(("call", name, args))

    async def on_tool_result(name, res):
        tool_events.append(("result", name, res))

    # First HTTP response requests read_file tool; second returns final answer
    responses = [
        httpx.Response(
            200,
            json={
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "read_file",
                                "arguments": json.dumps({"path": "sample.py"}),
                            },
                        }],
                    }
                }],
                "usage": {"total_tokens": 50},
            },
        ),
        httpx.Response(
            200,
            json={
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": "VALUE is 42.",
                    }
                }],
                "usage": {"total_tokens": 80},
            },
        ),
    ]

    async def fake_post(self, url, headers=None, json=None):
        return responses.pop(0)

    async def _run():
        with patch.object(httpx.AsyncClient, "post", new=fake_post):
            text, ok, is_quota = await backend.execute_turn(
                prompt="What is VALUE in sample.py?",
                settings={"workspace_dir": str(ws), "mode": "auto-approve", "local_model": "qwen2.5-coder:7b"},
                on_tool_call=on_tool_call,
                on_tool_result=on_tool_result,
            )
        assert ok is True
        assert is_quota is False
        assert "42" in text
        assert tool_events[0] == ("call", "read_file", {"path": "sample.py"})
        assert tool_events[1][0] == "result"
        assert "VALUE = 42" in tool_events[1][2]

    asyncio.run(_run())


def test_backend_presets_and_pool(tmp_path: Path):
    mgr = CommandManager(filepath=tmp_path / "cmds.json")
    cmds, prompt = mgr.extract_all_inline_commands("/opencode /plan analyse ce projet")
    assert cmds == ["opencode", "plan"]
    text, ov = mgr.format_combined_commands_prompt(cmds, prompt)
    assert ov["backend"] == "opencode"
    assert ov["mode"] == "plan"
    assert "analyse ce projet" in text

    avail = detect_available_backends({})
    assert set(avail.keys()) == {
        BACKEND_AGY, BACKEND_CLAUDE_CODE, BACKEND_OPENCODE, BACKEND_OPENAI_API, BACKEND_LOCAL
    }
    assert backend_pool.get_backend(BACKEND_LOCAL, "s1").name == BACKEND_LOCAL
