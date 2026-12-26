"""Tests for KYRO Mobile PWA API (/app, /api/mobile/*), PC screenshot bridge gate, and kyro_companion syntax."""

import py_compile
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient


def test_mobile_pwa_and_auth_endpoints(tmp_path, monkeypatch):
    import kyro_server_api as api
    import scheduler_manager as sm

    conf_file = tmp_path / ".kyro_server.json"
    conf_file.write_text('{"token": "test-tok-123", "port": 8766}', encoding="utf-8")
    monkeypatch.setattr(api, "SERVER_CONF_FILE", conf_file)

    test_db = str(tmp_path / "tasks.db")
    orig_add = sm.add_task
    orig_list = sm.list_tasks
    orig_del = sm.delete_task
    monkeypatch.setattr(sm, "add_task", lambda **kw: orig_add(db_path=test_db, **kw))
    monkeypatch.setattr(sm, "list_tasks", lambda **kw: orig_list(db_path=test_db, **kw))
    monkeypatch.setattr(sm, "delete_task", lambda tid: orig_del(tid, db_path=test_db))

    client = TestClient(api.app)

    # Static PWA assets load without auth
    assert client.get("/app/").status_code == 200
    assert "KYRO" in client.get("/app/").text
    assert client.get("/app/manifest.json").status_code == 200
    assert client.get("/app/icon.svg").status_code == 200

    # Protected API rejects missing token
    assert client.get("/api/mobile/overview").status_code == 401
    assert client.get("/api/mobile/tasks").status_code == 401

    headers = {"Authorization": "Bearer test-tok-123"}

    # Task CRUD works with auth
    r_create = client.post("/api/mobile/tasks", headers=headers, json={"name": "Demo", "payload": "Check logs", "when": "in 10m"})
    assert r_create.status_code == 200
    tid = r_create.json()["id"]
    assert tid > 0

    r_list = client.get("/api/mobile/tasks", headers=headers)
    assert r_list.status_code == 200
    assert any(t["id"] == tid for t in r_list.json()["tasks"])

    r_del = client.delete(f"/api/mobile/tasks/{tid}", headers=headers)
    assert r_del.status_code == 200

    # Overview returns expected keys
    r_ov = client.get("/api/mobile/overview", headers=headers)
    assert r_ov.status_code == 200
    data = r_ov.json()
    assert data["ok"] is True
    assert "agy" in data and "agent" in data and "tasks" in data and "pcs" in data


def test_bridge_screenshot_permission_gate(monkeypatch):
    from fastapi import FastAPI
    from pc_manager import bridge_api

    app = FastAPI()
    app.include_router(bridge_api.router)
    client = TestClient(app)

    cfg = {
        "bridge_enabled": True,
        "bridge_token": "bridge-tok",
        "allowed_remote_ips": [],
        "allow_screenshot": False,
    }
    monkeypatch.setattr(bridge_api, "load_pc_config", lambda: cfg)

    headers = {"Authorization": "Bearer bridge-tok"}
    # Denied by default
    r_denied = client.post("/api/bridge/screenshot", headers=headers, json={"monitor": 1})
    assert r_denied.status_code == 403

    # Allowed when toggled ON (mock mss grab for headless reliability)
    cfg["allow_screenshot"] = True

    class FakeShot:
        size = (64, 48)
        rgb = b"\x10\x20\x30" * (64 * 48)

    class FakeMSS:
        monitors = [{"left": 0, "top": 0, "width": 64, "height": 48}, {"left": 0, "top": 0, "width": 64, "height": 48}]
        def __enter__(self):
            return self
        def __exit__(self, *a):
            pass
        def grab(self, mon):
            return FakeShot()

    import sys
    monkeypatch.setitem(sys.modules, "mss", SimpleNamespace(mss=lambda: FakeMSS()))
    r_ok = client.post("/api/bridge/screenshot", headers=headers, json={"monitor": 1, "max_width": 64})
    assert r_ok.status_code == 200
    payload = r_ok.json()
    assert payload["ok"] is True
    assert payload["mime"] == "image/jpeg"
    assert len(payload["data_b64"]) > 20


def test_bridge_gui_uia_permission_gate(monkeypatch):
    from fastapi import FastAPI
    from pc_manager import bridge_api, ui_automation

    app = FastAPI()
    app.include_router(bridge_api.router)
    client = TestClient(app)

    cfg = {
        "bridge_enabled": True,
        "bridge_token": "bridge-tok",
        "allowed_remote_ips": [],
        "allow_gui_control": False,
    }
    monkeypatch.setattr(bridge_api, "load_pc_config", lambda: cfg)
    headers = {"Authorization": "Bearer bridge-tok"}

    # Denied by default
    assert client.post("/api/bridge/gui/snapshot", headers=headers, json={}).status_code == 403
    assert client.post("/api/bridge/gui/click", headers=headers, json={"x": 10, "y": 10}).status_code == 403
    assert client.post("/api/bridge/gui/drag", headers=headers, json={"from_x": 0, "from_y": 0, "to_x": 10, "to_y": 10}).status_code == 403

    # Allowed when toggled ON (mock UIA hardware actions)
    cfg["allow_gui_control"] = True
    monkeypatch.setattr(ui_automation, "snapshot_ui_tree", lambda **kw: {"ok": True, "window": "Demo", "count": 1, "elements": [{"role": "Button", "name": "OK", "center": [50, 50]}]})
    monkeypatch.setattr(ui_automation, "click", lambda **kw: {"ok": True, "x": 50, "y": 50})
    monkeypatch.setattr(ui_automation, "drag", lambda *a, **kw: {"ok": True, "from": [0, 0], "to": [10, 10]})

    assert client.post("/api/bridge/gui/snapshot", headers=headers, json={}).json()["count"] == 1
    assert client.post("/api/bridge/gui/click", headers=headers, json={"element_name": "OK"}).json()["ok"] is True
    assert client.post("/api/bridge/gui/drag", headers=headers, json={"from_x": 0, "from_y": 0, "to_x": 10, "to_y": 10}).json()["ok"] is True


def test_mobile_approval_queue_lifecycle(tmp_path, monkeypatch):
    import kyro_server_api as api

    conf_file = tmp_path / ".kyro_server.json"
    conf_file.write_text('{"token": "app-tok", "port": 8766}', encoding="utf-8")
    monkeypatch.setattr(api, "SERVER_CONF_FILE", conf_file)

    client = TestClient(api.app)
    headers = {"Authorization": "Bearer app-tok"}

    assert client.get("/api/mobile/approvals").status_code == 401
    r_new = client.post("/api/mobile/approvals", headers=headers, json={
        "source": "Desktop-PC", "window": "Outlook", "action": "Click Send"
    })
    assert r_new.status_code == 200
    aid = r_new.json()["approval"]["id"]

    r_list = client.get("/api/mobile/approvals?status=pending", headers=headers)
    assert any(a["id"] == aid for a in r_list.json()["approvals"])

    r_dec = client.post(f"/api/mobile/approvals/{aid}/decide", headers=headers, json={"decision": "allow"})
    assert r_dec.status_code == 200
    assert r_dec.json()["approval"]["status"] == "allow"

    # Second decision rejected cleanly
    assert client.post(f"/api/mobile/approvals/{aid}/decide", headers=headers, json={"decision": "deny"}).json()["ok"] is False


def test_companion_and_remote_pc_compile():
    base = Path(__file__).resolve().parent.parent
    py_compile.compile(str(base / "kyro_companion.pyw"), doraise=True)
    py_compile.compile(str(base / "remote_pc.py"), doraise=True)
    py_compile.compile(str(base / "kyro_server_api.py"), doraise=True)
    py_compile.compile(str(base / "pc_manager" / "ui_automation.py"), doraise=True)
