# ⚡ KYRO Agent v1.0 (V1 Official Release) — Autonomous AI Agent & Mesh Control Center

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Antigravity CLI](https://img.shields.io/badge/antigravity--cli-v1.5.30%2B-orange.svg)](https://antigravity.google)
[![Tests Status](https://img.shields.io/badge/tests-52%20passed-brightgreen.svg)](#running-tests)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](#installation--quick-start)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> **KYRO** is a complete autonomous AI agent ecosystem powered by **Antigravity CLI (`agy`)**, **Claude Code**, **OpenCode**, **OpenAI-compatible APIs**, and **Local LLMs (Ollama / LM Studio)**.  
> Default agent name: **`KYRO`** (fully customizable per user in `settings.json` or **KYRO Control**).

---

## ✨ What's Included

1. **🤖 KYRO Agent (`bot.py` & `agy_session.py`)**
   - Persistent zero-cold-start `stream-json` engine with live thinking/tool-call streaming on Telegram.
   - Multi-backend support (`agy`, `claude_code`, `opencode`, `openai_api`, `local`) and smart quota-aware model routing (`Gemini 4 Neon / Hydrogen / Carbon`, `Orchestrator`, `Claude 5.5`).
   - Long-term semantic memory (`mem.py`), autonomous scheduler (`tasks.py` / `self_call.py`), multi-agent swarm (`agent_registry.py`), and zero-data-loss self-updater (`updater.py` -> `Vagabond404/kyro-agent`).

2. **🔄 Multi-Account Google Pool (`google_pool.py`)**
   - Connect multiple Google accounts (`agy login` snapshots).
   - Automatic, transparent failover when one account hits its quota limit — keeping **100% of the same workspace, `memory.db`, MCP servers, skills, and conversation context**.

3. **🖥️ KYRO Control — Windows Desktop App & Bridge (`pc_manager/` & `Kyro_Control.exe`)**
   - **Bilingual UI (FR / EN)** with no chat clutter — pure visual control center.
   - **Guided Setup Wizard**: Prerequisites, Google Account Pool, Telegram Bot Token live tester (`getMe`), API keys, and Windows Startup toggle.
   - **Strict Workspace Isolation & PC Access**: The agent works in its own isolated `workspace` by default (`allow_exec_workspace=True`, `allow_exec_pc=False`). You choose which specific PC folders (`pc_folders`) and command policies (`whitelist` / `blocklist` / `full`) to authorize.
   - **MCP & Skills Manager**: Enable/disable MCP servers and skills visually.
   - **Network Bridge (Tailscale / LAN Antenna)**: Lets your remote server AI securely access approved PC files and commands (`remote_pc.py`) with Bearer token auth and live audit logging.
   - **Remote Server Manager (`kyro_server_api.py`)**: Monitor, start, stop, restart, update, view logs, and pair PCs with your remote Linux/Windows agent servers over Tailscale/LAN.

---

## 🚀 Installation & Quick Start

### Windows 10 / 11 (Universal Installer or Standalone `.exe`)
- **Option A (Full Installer — installs Python, Git, Node.js, `agy`, `.venv`, shortcuts & launches Setup Wizard):**
  Double-click `installer\Install_Antigravity_PC.bat` or run:
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File installer\install_windows.ps1
  ```
- **Option B (Standalone Desktop App):**
  Run `dist\Kyro_Control.exe`.

### Linux / macOS / Cloud VPS
```bash
curl -fsSL https://raw.githubusercontent.com/Vagabond404/kyro-agent/main/install.sh | bash
```

To enable remote management of your server from **KYRO Control**, run on the server:
```bash
python kyro_server_api.py --port 8766
```

---

## 🧪 Running Tests
```bash
python -m pytest -q tests
```

## 📄 License
MIT — see [LICENSE](LICENSE).
