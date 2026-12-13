#!/usr/bin/env python3
"""
remote_pc.py - Client CLI for X96-Agent to access paired PCs over Tailscale or LAN
Connects to Antigravity PC Manager & Bridge (`/api/bridge/*`) using Bearer token auth.
Strictly obeys the folder jail and permissions configured by the PC owner.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

import httpx

BASE_DIR = Path(__file__).resolve().parent
PEERS_FILE = BASE_DIR / "remote_pcs.json"


def _load_peers() -> Dict[str, Dict[str, str]]:
    if PEERS_FILE.is_file():
        try:
            data = json.loads(PEERS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_peers(peers: Dict[str, Dict[str, str]]) -> None:
    PEERS_FILE.write_text(json.dumps(peers, indent=2, ensure_ascii=False), encoding="utf-8")


def _get_peer(alias: str) -> Dict[str, str]:
    peers = _load_peers()
    if alias not in peers:
        print(json.dumps({"ok": False, "error": f"Unknown PC alias '{alias}'. Run `python remote_pc.py list`."}, indent=2))
        sys.exit(1)
    return peers[alias]


def _request(alias: str, method: str, endpoint: str, payload: Dict[str, Any] = None, timeout: float = 35.0) -> Dict[str, Any]:
    peer = _get_peer(alias)
    url = peer["url"].rstrip("/") + endpoint
    headers = {"Authorization": f"Bearer {peer['token']}"}
    try:
        with httpx.Client(timeout=timeout) as client:
            if method == "GET":
                r = client.get(url, headers=headers)
            else:
                r = client.post(url, headers=headers, json=payload or {})
            try:
                data = r.json()
            except Exception:
                data = {"ok": False, "status": r.status_code, "raw": r.text}
            if r.status_code >= 400:
                data["ok"] = False
                data["status_code"] = r.status_code
            return data
    except Exception as e:
        return {"ok": False, "error": str(e)}


def main():
    parser = argparse.ArgumentParser(description="Remote PC Bridge Client (Tailscale / LAN)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_pair = sub.add_parser("pair", help="Pair a remote PC running Antigravity PC Manager")
    p_pair.add_argument("alias")
    p_pair.add_argument("url")
    p_pair.add_argument("token")

    sub.add_parser("list", help="List paired PCs and check online status")

    p_info = sub.add_parser("info", help="Get PC permissions and allowed folders")
    p_info.add_argument("alias")

    p_sys = sub.add_parser("sysinfo", help="Get PC CPU/RAM/Disk stats")
    p_sys.add_argument("alias")

    p_ls = sub.add_parser("ls", help="List directory on remote PC")
    p_ls.add_argument("alias")
    p_ls.add_argument("path")

    p_read = sub.add_parser("read", help="Read file on remote PC")
    p_read.add_argument("alias")
    p_read.add_argument("path")

    p_write = sub.add_parser("write", help="Write file on remote PC")
    p_write.add_argument("alias")
    p_write.add_argument("path")
    p_write.add_argument("content")
    p_write.add_argument("--append", action="store_true")

    p_mkdir = sub.add_parser("mkdir", help="Create directory on remote PC")
    p_mkdir.add_argument("alias")
    p_mkdir.add_argument("path")

    p_del = sub.add_parser("delete", help="Delete file/folder on remote PC")
    p_del.add_argument("alias")
    p_del.add_argument("path")

    p_exec = sub.add_parser("exec", help="Execute command on remote PC")
    p_exec.add_argument("alias")
    p_exec.add_argument("command")
    p_exec.add_argument("--cwd", default=None)
    p_exec.add_argument("--timeout", type=int, default=30)

    args = parser.parse_args()

    if args.cmd == "pair":
        peers = _load_peers()
        peers[args.alias] = {"url": args.url.rstrip("/"), "token": args.token}
        _save_peers(peers)
        res = _request(args.alias, "GET", "/api/bridge/info", timeout=10.0)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    if args.cmd == "list":
        peers = _load_peers()
        out = {}
        for alias, p in peers.items():
            res = _request(alias, "GET", "/api/bridge/ping", timeout=4.0)
            out[alias] = {"url": p["url"], "online": bool(res.get("ok") and res.get("bridge_enabled"))}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return

    if args.cmd == "info":
        print(json.dumps(_request(args.alias, "GET", "/api/bridge/info"), indent=2, ensure_ascii=False))
    elif args.cmd == "sysinfo":
        print(json.dumps(_request(args.alias, "GET", "/api/bridge/sysinfo"), indent=2, ensure_ascii=False))
    elif args.cmd == "ls":
        print(json.dumps(_request(args.alias, "POST", "/api/bridge/fs/list", {"path": args.path}), indent=2, ensure_ascii=False))
    elif args.cmd == "read":
        print(json.dumps(_request(args.alias, "POST", "/api/bridge/fs/read", {"path": args.path}), indent=2, ensure_ascii=False))
    elif args.cmd == "write":
        content = args.content
        if content.startswith("@") and Path(content[1:]).is_file():
            content = Path(content[1:]).read_text(encoding="utf-8")
        print(json.dumps(_request(args.alias, "POST", "/api/bridge/fs/write", {"path": args.path, "content": content, "append": args.append}), indent=2, ensure_ascii=False))
    elif args.cmd == "mkdir":
        print(json.dumps(_request(args.alias, "POST", "/api/bridge/fs/mkdir", {"path": args.path}), indent=2, ensure_ascii=False))
    elif args.cmd == "delete":
        print(json.dumps(_request(args.alias, "POST", "/api/bridge/fs/delete", {"path": args.path}), indent=2, ensure_ascii=False))
    elif args.cmd == "exec":
        print(json.dumps(_request(args.alias, "POST", "/api/bridge/exec", {"command": args.command, "cwd": args.cwd, "timeout": args.timeout}, timeout=args.timeout + 10), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
