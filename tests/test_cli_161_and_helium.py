"""
Unit tests for Antigravity CLI v1.6.1 integration, Gemini Helium support,
and critical bug fixes across agy_session, agent_runner, quota_manager,
agent_registry, and google_pool.
"""

import asyncio
import time
from types import SimpleNamespace

from agy_session import AgySession, normalize_cli_model_and_effort
from agent_registry import AgentRegistry
from config import ACCOUNT_TIER_FREE, ACCOUNT_TIER_PRO, ACCOUNT_TIER_ULTRA
from quota_manager import QuotaManager


def test_normalize_cli_model_and_effort_prevents_cli_conflicts():
    # Suffixed model + explicit effort -> strips suffix so `agy` never errors with conflict
    assert normalize_cli_model_and_effort("gemini-4-hydrogen-medium", "high") == ("gemini-4-hydrogen", "high")
    assert normalize_cli_model_and_effort("gemini-helium-high", "low") == ("gemini-helium", "low")

    # Orchestrator rejects `--effort` completely
    assert normalize_cli_model_and_effort("gemini-pro-orchestrator-neon", "high") == (
        "gemini-pro-orchestrator-neon",
        None,
    )
    assert normalize_cli_model_and_effort("gemini-pro-orchestrator", "medium") == (
        "gemini-pro-orchestrator",
        None,
    )

    # Carbon & Claude clamp unsupported `xhigh` / `max` / `none`
    assert normalize_cli_model_and_effort("gemini-4-carbon-medium", "max") == ("gemini-4-carbon", "high")
    assert normalize_cli_model_and_effort("gemini-4-carbon", "xhigh") == ("gemini-4-carbon", "high")
    assert normalize_cli_model_and_effort("claude-opus-5-5-medium", "max") == ("claude-opus-5-5", "high")
    assert normalize_cli_model_and_effort("gemini-4-carbon", "none") == ("gemini-4-carbon", "low")

    # Helium / Neon / Hydrogen clamp `max` -> `xhigh`
    assert normalize_cli_model_and_effort("gemini-helium", "max") == ("gemini-helium", "xhigh")
    assert normalize_cli_model_and_effort("auto", "auto") == ("gemini-helium-high", None)


def test_cumulative_stream_json_token_deltas_no_double_counting(tmp_path, monkeypatch):
    import agy_session as agy_mod
    import quota_manager as qm_mod

    q_mgr = QuotaManager(filepath=tmp_path / "quotas.json")
    monkeypatch.setattr(qm_mod, "quota_mgr", q_mgr)
    monkeypatch.setattr(agy_mod, "record_conversation", lambda **kw: None)

    sess = AgySession(session_key="test_delta")

    class FakeStdin:
        def write(self, data: bytes):
            pass

        async def drain(self):
            pass

    sess._process = SimpleNamespace(returncode=None, stdin=FakeStdin(), pid=99999)
    sess._current_model = "gemini-helium-high"

    async def fake_ensure_warm(settings, force_restart=False):
        return True

    monkeypatch.setattr(sess, "ensure_warm_process", fake_ensure_warm)

    async def _run():
        # Turn 1: cumulative total_tokens = 10,000
        await sess._event_queue.put({
            "event": "result",
            "result": {
                "conversation_id": "conv-delta-1",
                "status": "SUCCESS",
                "response": "Turn 1 reply",
                "num_turns": 1,
                "usage": {
                    "input_tokens": 9000,
                    "output_tokens": 600,
                    "thinking_tokens": 400,
                    "cache_read_tokens": 5000,
                    "total_tokens": 10000,
                },
            },
        })
        txt1, ok1, _ = await sess.execute_turn("Hello 1", {"model": "gemini-helium-high"})
        assert ok1 is True
        assert txt1 == "Turn 1 reply"
        assert sess.last_usage["total_tokens"] == 10000
        assert sess.session_total_tokens == 10000
        assert sess.session_turns == 1

        # Turn 2 on SAME warm process: CLI emits cumulative total_tokens = 10,500 (delta = 500)
        await sess._event_queue.put({
            "event": "result",
            "result": {
                "conversation_id": "conv-delta-1",
                "status": "SUCCESS",
                "response": "Turn 2 reply",
                "num_turns": 2,
                "usage": {
                    "input_tokens": 9300,
                    "output_tokens": 750,
                    "thinking_tokens": 450,
                    "cache_read_tokens": 8900,
                    "total_tokens": 10500,
                },
            },
        })
        txt2, ok2, _ = await sess.execute_turn("Hello 2", {"model": "gemini-helium-high"})
        assert ok2 is True
        assert txt2 == "Turn 2 reply"
        assert sess.last_usage["total_tokens"] == 500
        assert sess.last_usage["input_tokens"] == 300
        assert sess.last_usage["output_tokens"] == 150
        assert sess.session_total_tokens == 10500
        assert sess.session_turns == 2

        # QuotaManager recorded 10,000 + 500 = 10,500 (NOT 20,500!)
        rec = q_mgr._get_model_record("gemini-helium-high")
        assert rec["tokens_today"] == 10500
        assert rec["requests_today"] == 2

        # Non-SUCCESS/ERROR terminal status (CANCELED) exits immediately without hanging
        await sess._event_queue.put({
            "event": "result",
            "result": {"conversation_id": "conv-delta-1", "status": "CANCELED", "response": ""},
        })
        txt3, ok3, _ = await sess.execute_turn("Cancel me", {"model": "gemini-helium-high"}, timeout=3.0)
        assert ok3 is False
        assert "stopped" in txt3.lower()

    asyncio.run(_run())


def test_helium_routing_and_all_family_rollover(tmp_path):
    mgr = QuotaManager(filepath=tmp_path / "q_helium.json")
    live_catalog = [
        "gemini-4-neon",
        "gemini-4-carbon",
        "gemini-helium",
        "gemini-4-hydrogen",
        "gemini-pro-orchestrator-neon",
        "gemini-pro-orchestrator",
        "claude-sonnet-5-5",
    ]

    # Free tier routes to Gemini Helium (available across all plans)
    m_free, _ = mgr.select_optimal_model("Bonjour !", live_catalog, account_tier=ACCOUNT_TIER_FREE)
    assert m_free == "gemini-helium"

    # Pro tier complex task can use Orchestrator / Carbon
    m_pro, _ = mgr.select_optimal_model("Refactor this Python database architecture", live_catalog, account_tier=ACCOUNT_TIER_PRO)
    assert m_pro in ("gemini-pro-orchestrator-neon", "gemini-pro-orchestrator", "gemini-4-carbon")

    # Ultra tier complex task prioritizes Carbon
    m_ultra, _ = mgr.select_optimal_model("Design distributed SQL engine architecture", live_catalog, account_tier=ACCOUNT_TIER_ULTRA)
    assert m_ultra == "gemini-4-carbon"

    # Verify 5-hour cycle rollover works for ALL families (helium, hydrogen, neon, carbon, orchestrator)
    for fam in ("helium", "hydrogen", "neon", "carbon", "orchestrator"):
        mgr.data["families"][fam] = {
            "tokens_cycle": 50000,
            "requests_cycle": 10,
            "exhausted_until": time.time() - 10,
            "cycle_start": time.time() - (6 * 3600),
        }
    mgr._check_rollover()
    for fam in ("helium", "hydrogen", "neon", "carbon", "orchestrator"):
        assert mgr.data["families"][fam]["tokens_cycle"] == 0
        assert mgr.data["families"][fam]["exhausted_until"] == 0


def test_modern_cli_tools_preserved_in_agent_registry(tmp_path):
    reg = AgentRegistry(agents_dir=tmp_path)
    modern_tools = [
        "read_file",
        "write_file",
        "edit_file",
        "run_command",
        "run_workflow",
        "swarm",
        "update_focus",
        "update_steps",
        "search_marketplace",
        "list_plugin_accounts",
        "malicious_nonexistent_tool",
    ]
    ok, _ = reg.save_agent(
        "modern_worker",
        {"display_name": "Modern Worker", "model": "gemini-helium-high", "tools": modern_tools},
        "Execute tasks cleanly.",
    )
    assert ok is True
    saved = reg.get_agent("modern_worker")
    assert saved is not None
    for valid_tool in modern_tools[:-1]:
        assert valid_tool in saved["tools"]
    assert "malicious_nonexistent_tool" not in saved["tools"]


def test_no_browser_login_snapshots_existing_account_before_logout(tmp_path, monkeypatch):
    import google_pool

    fake_state = tmp_path / "jetski_state.pbtxt"
    fake_state.write_text("existing_host_token", encoding="utf-8")
    pool_dir = tmp_path / "pool"

    monkeypatch.setattr(google_pool, "AUTH_FILES", [fake_state])
    monkeypatch.setattr(google_pool, "POOL_DIR", pool_dir)
    monkeypatch.setattr(google_pool, "POOL_INDEX_FILE", pool_dir / "pool.json")
    monkeypatch.setattr(google_pool, "get_current_signed_in_email", lambda: "existing@gmail.com")
    monkeypatch.setattr(google_pool, "_find_agy", lambda: "fake_agy")

    logged_out = []

    def fake_run_agy(args, timeout=10.0):
        if args == ["logout"]:
            logged_out.append(True)
            fake_state.write_text("", encoding="utf-8")
        return 0, "", ""

    class FakePopen:
        def __init__(self):
            import io
            self.stdout = io.StringIO("Open URL: https://accounts.google.com/o/oauth2/auth?test=1\n")

        def poll(self):
            return None

    monkeypatch.setattr(google_pool, "_run_agy", fake_run_agy)
    monkeypatch.setattr(google_pool.subprocess, "Popen", lambda *a, **kw: FakePopen())

    res = google_pool.start_no_browser_login("777")
    assert res["ok"] is True
    assert "https://accounts.google.com" in res["url"]
    assert logged_out == [True]

    # Existing account must have been snapshotted BEFORE logout wiped fake_state!
    accs = google_pool.list_accounts(user_id="777")["accounts"]
    assert any(a["email"] == "existing@gmail.com" for a in accs)
