import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pc_manager import config_store
from pc_manager.app import app


@pytest.fixture()
def isolated_bridge(tmp_path, monkeypatch):
    cfg_file = tmp_path / "pc_manager_test.json"
    allowed_dir = tmp_path / "allowed_ws"
    allowed_dir.mkdir(parents=True, exist_ok=True)
    outside_dir = tmp_path / "secret_outside"
    outside_dir.mkdir(parents=True, exist_ok=True)
    (outside_dir / "secret.txt").write_text("top-secret", encoding="utf-8")

    monkeypatch.setattr(config_store, "PC_MANAGER_CONFIG_FILE", cfg_file)
    cfg = config_store.load_pc_config()
    cfg["agent_workspace"] = str(allowed_dir.resolve())
    cfg["allowed_folders"] = [str(allowed_dir.resolve())]
    cfg["bridge_enabled"] = True
    cfg["allow_read"] = True
    cfg["allow_write"] = True
    cfg["allow_delete"] = False
    cfg["allow_exec"] = True
    cfg["exec_policy"] = "whitelist"
    cfg["exec_whitelist"] = ["python", "echo"]
    config_store.save_pc_config(cfg)

    return {
        "client": TestClient(app),
        "token": cfg["bridge_token"],
        "allowed_dir": allowed_dir,
        "outside_dir": outside_dir,
    }


def test_bridge_ping(isolated_bridge):
    r = isolated_bridge["client"].get("/api/bridge/ping")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_bridge_auth_required(isolated_bridge):
    c = isolated_bridge["client"]
    assert c.get("/api/bridge/info").status_code == 401
    assert c.get("/api/bridge/info", headers={"Authorization": "Bearer wrong"}).status_code == 401
    r = c.get("/api/bridge/info", headers={"Authorization": f"Bearer {isolated_bridge['token']}"})
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_bridge_folder_jail_and_write_read(isolated_bridge):
    c = isolated_bridge["client"]
    headers = {"Authorization": f"Bearer {isolated_bridge['token']}"}
    allowed_file = isolated_bridge["allowed_dir"] / "hello.txt"

    # Write inside allowed folder
    r_w = c.post("/api/bridge/fs/write", headers=headers, json={"path": str(allowed_file), "content": "bonjour"})
    assert r_w.status_code == 200

    # Read inside allowed folder
    r_r = c.post("/api/bridge/fs/read", headers=headers, json={"path": str(allowed_file)})
    assert r_r.status_code == 200
    assert r_r.json()["content"] == "bonjour"

    # Attempt path traversal outside allowed folder -> 403
    outside_file = isolated_bridge["outside_dir"] / "secret.txt"
    r_bad = c.post("/api/bridge/fs/read", headers=headers, json={"path": str(outside_file)})
    assert r_bad.status_code == 403

    traversal = str(isolated_bridge["allowed_dir"] / ".." / "secret_outside" / "secret.txt")
    r_trav = c.post("/api/bridge/fs/read", headers=headers, json={"path": traversal})
    assert r_trav.status_code == 403


def test_bridge_delete_disabled_by_default(isolated_bridge):
    c = isolated_bridge["client"]
    headers = {"Authorization": f"Bearer {isolated_bridge['token']}"}
    f = isolated_bridge["allowed_dir"] / "temp.txt"
    f.write_text("x", encoding="utf-8")
    r = c.post("/api/bridge/fs/delete", headers=headers, json={"path": str(f)})
    assert r.status_code == 403
    assert f.exists()


def test_bridge_exec_whitelist_policy(isolated_bridge):
    c = isolated_bridge["client"]
    headers = {"Authorization": f"Bearer {isolated_bridge['token']}"}

    # Allowed command
    r_ok = c.post("/api/bridge/exec", headers=headers, json={"command": "echo hello_bridge"})
    assert r_ok.status_code == 200
    assert "hello_bridge" in r_ok.json()["stdout"]

    # Blocked chaining
    r_chain = c.post("/api/bridge/exec", headers=headers, json={"command": "echo hi && whoami"})
    assert r_chain.status_code == 403

    # Blocked non-whitelisted command
    r_bad = c.post("/api/bridge/exec", headers=headers, json={"command": "whoami"})
    assert r_bad.status_code == 403


def test_bridge_exec_workspace_vs_pc_isolation(isolated_bridge, tmp_path):
    c = isolated_bridge["client"]
    headers = {"Authorization": f"Bearer {isolated_bridge['token']}"}

    pc_dir = tmp_path / "user_pc_docs"
    pc_dir.mkdir(parents=True, exist_ok=True)

    # Configure agent_workspace vs pc_folders with allow_exec_workspace=True, allow_exec_pc=False
    cfg = config_store.load_pc_config()
    cfg["agent_workspace"] = str(isolated_bridge["allowed_dir"].resolve())
    cfg["pc_access_enabled"] = True
    cfg["pc_folders"] = [str(pc_dir.resolve())]
    cfg["allowed_folders"] = [cfg["agent_workspace"], str(pc_dir.resolve())]
    cfg["allow_exec_workspace"] = True
    cfg["allow_exec_pc"] = False
    config_store.save_pc_config(cfg)

    # Running in agent's own workspace -> ALLOWED
    r_ws = c.post("/api/bridge/exec", headers=headers, json={
        "command": "echo ws_ok",
        "cwd": cfg["agent_workspace"],
    })
    assert r_ws.status_code == 200

    # Running in user's PC folder -> DENIED (allow_exec_pc=False)
    r_pc_denied = c.post("/api/bridge/exec", headers=headers, json={
        "command": "echo pc_no",
        "cwd": str(pc_dir.resolve()),
    })
    assert r_pc_denied.status_code == 403

    # Authorize allow_exec_pc=True -> ALLOWED
    cfg["allow_exec_pc"] = True
    config_store.save_pc_config(cfg)
    r_pc_ok = c.post("/api/bridge/exec", headers=headers, json={
        "command": "echo pc_yes",
        "cwd": str(pc_dir.resolve()),
    })
    assert r_pc_ok.status_code == 200
    assert "pc_yes" in r_pc_ok.json()["stdout"]


def test_google_pool_snapshot_and_rotation(tmp_path, monkeypatch):
    import google_pool

    fake_cli_state = tmp_path / "jetski_state.pbtxt"
    fake_cli_state.write_text("token_account_A", encoding="utf-8")
    pool_dir = tmp_path / "pool"

    monkeypatch.setattr(google_pool, "AUTH_FILES", [fake_cli_state])
    monkeypatch.setattr(google_pool, "POOL_DIR", pool_dir)
    monkeypatch.setattr(google_pool, "POOL_INDEX_FILE", pool_dir / "pool.json")

    # 1. Snapshot Account A
    monkeypatch.setattr(google_pool, "get_current_signed_in_email", lambda: "alice@gmail.com")
    r1 = google_pool.snapshot_current_account()
    assert r1["ok"] is True

    # 2. Simulate login to Account B and snapshot
    fake_cli_state.write_text("token_account_B", encoding="utf-8")
    monkeypatch.setattr(google_pool, "get_current_signed_in_email", lambda: "bob@gmail.com")
    r2 = google_pool.snapshot_current_account()
    assert r2["ok"] is True

    # 3. Simulate quota exhaustion on Account B -> rotates to Alice seamlessly!
    rotated, new_email = google_pool.rotate_to_next_account(cooldown_seconds=600)
    assert rotated is True
    assert new_email == "alice@gmail.com"
    assert fake_cli_state.read_text(encoding="utf-8") == "token_account_A"


def test_kyro_server_api_auth(tmp_path, monkeypatch):
    import kyro_server_api

    conf_file = tmp_path / ".kyro_server.json"
    conf_file.write_text('{"token": "srv-secret-123", "port": 8766}', encoding="utf-8")
    monkeypatch.setattr(kyro_server_api, "SERVER_CONF_FILE", conf_file)

    c = TestClient(kyro_server_api.app)
    assert c.get("/api/server/ping").status_code == 200
    assert c.get("/api/server/status").status_code == 401
    r_ok = c.get("/api/server/status", headers={"Authorization": "Bearer srv-secret-123"})
    assert r_ok.status_code == 200
    assert r_ok.json()["ok"] is True


def test_local_tasks_and_usage_endpoints():
    c = TestClient(app)
    r_t = c.get("/api/local/tasks")
    assert r_t.status_code == 200
    assert "scheduled" in r_t.json()
    assert "processes" in r_t.json()

    r_u = c.get("/api/local/usage")
    assert r_u.status_code == 200
    assert "live_usage" in r_u.json()
    assert "models" in r_u.json()


def test_webhook_and_file_explorer(isolated_bridge, monkeypatch):
    import base64
    from pc_manager import app as pc_app

    c = isolated_bridge["client"]
    cfg = config_store.load_pc_config()
    cfg["webhook_enabled"] = False
    cfg["webhook_token"] = "wh-secret-999"
    config_store.save_pc_config(cfg)

    # Disabled webhook -> 503
    r_dis = c.post("/api/webhook/telegram", headers={"Authorization": "Bearer wh-secret-999"}, json={"message": "hi"})
    assert r_dis.status_code == 503

    # Enable webhook, wrong token -> 401
    cfg["webhook_enabled"] = True
    config_store.save_pc_config(cfg)
    r_unauth = c.post("/api/webhook/telegram", headers={"Authorization": "Bearer bad"}, json={"message": "hi"})
    assert r_unauth.status_code == 401

    # Valid webhook call (mock Telegram send)
    monkeypatch.setattr(pc_app, "send_telegram_webhook_message", lambda **kw: {"ok": True, "message_id": 42})
    r_ok = c.post("/api/webhook/telegram", headers={"X-Webhook-Token": "wh-secret-999"}, json={"message": "Done!"})
    assert r_ok.status_code == 200
    assert r_ok.json()["ok"] is True

    # File explorer: upload, list, read, delete
    b64 = base64.b64encode(b"hello_explorer").decode("ascii")
    r_up = c.post("/api/local/files/upload", json={"rel_path": "sub/test.txt", "data_b64": b64})
    assert r_up.status_code == 200

    r_ls = c.post("/api/local/files/list", json={"rel_path": "sub"})
    assert r_ls.status_code == 200
    assert any(it["name"] == "test.txt" for it in r_ls.json()["items"])

    r_rd = c.post("/api/local/files/read", json={"rel_path": "sub/test.txt"})
    assert r_rd.status_code == 200
    assert r_rd.json()["text"] == "hello_explorer"

    r_del = c.post("/api/local/files/delete", json={"rel_path": "sub/test.txt"})
    assert r_del.status_code == 200


def test_find_python_when_frozen_and_google_login_lock(tmp_path, monkeypatch):
    import sys
    from pc_manager import system_ops
    import google_pool

    # Simulate frozen executable: _find_python_exe must NOT return Kyro_Control.exe
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Kyro_Control.exe"))
    py = system_ops._find_python_exe(tmp_path)
    assert py is None or "Kyro_Control.exe" not in py

    # Test single-instance lock on start_add_account_login
    class DummyProc:
        def poll(self):
            return None

    monkeypatch.setattr(google_pool, "_LOGIN_PROC", DummyProc())
    r_lock = google_pool.start_add_account_login()
    assert r_lock["ok"] is True
    assert r_lock.get("already_running") is True


def test_per_user_google_pool_isolation(tmp_path, monkeypatch):
    import google_pool

    fake_cli_state = tmp_path / "jetski_state.pbtxt"
    pool_dir = tmp_path / "pool"
    monkeypatch.setattr(google_pool, "AUTH_FILES", [fake_cli_state])
    monkeypatch.setattr(google_pool, "POOL_DIR", pool_dir)
    monkeypatch.setattr(google_pool, "POOL_INDEX_FILE", pool_dir / "pool.json")

    # User 111 connects two accounts
    fake_cli_state.write_text("u1_acc1", encoding="utf-8")
    monkeypatch.setattr(google_pool, "get_current_signed_in_email", lambda: "u1a@gmail.com")
    google_pool.snapshot_current_account(user_id="111")

    fake_cli_state.write_text("u1_acc2", encoding="utf-8")
    monkeypatch.setattr(google_pool, "get_current_signed_in_email", lambda: "u1b@gmail.com")
    google_pool.snapshot_current_account(user_id="111")

    # User 222 connects their own account
    fake_cli_state.write_text("u2_acc1", encoding="utf-8")
    monkeypatch.setattr(google_pool, "get_current_signed_in_email", lambda: "u2a@gmail.com")
    google_pool.snapshot_current_account(user_id="222")

    # Pools are strictly isolated
    assert len(google_pool.list_accounts(user_id="111")["accounts"]) == 2
    assert len(google_pool.list_accounts(user_id="222")["accounts"]) == 1
    assert google_pool.list_accounts(user_id="222")["active_email"] == "u2a@gmail.com"

    # Rotating user 111 switches to u1a@gmail.com without touching user 222
    rot, new_em = google_pool.rotate_to_next_account(user_id="111")
    assert rot is True
    assert new_em == "u1a@gmail.com"
    assert google_pool.list_accounts(user_id="222")["active_email"] == "u2a@gmail.com"
