const I18N = {
  fr: {
    app_subtitle: "Control Center",
    lbl_active_agent: "Agent Actif",
    btn_switch: "Changer",
    nav_overview: "Vue d'ensemble",
    nav_cli: "CLI & Google",
    nav_agent: "Agent IA",
    nav_bot: "Bot Telegram",
    nav_bridge: "Antenne Réseau",
    nav_servers: "Serveurs Distants",
    nav_tasks: "Tâches & Usage",
    nav_files: "Explorateur",
    nav_settings: "Paramètres",
    pill_bridge: "Antenne",
    btn_wizard: "Assistant Setup",
    btn_refresh: "Actualiser",
    btn_manage: "Gérer CLI",
    card_local_agent: "Agent & Bot Telegram",
    btn_start: "Démarrer",
    btn_stop: "Arrêter",
    btn_restart: "Redémarrer",
    btn_autofix: "Réparer",
    btn_autofix_full: "Diagnostiquer & Réparer",
    card_bridge: "Antenne Réseau",
    btn_configure: "Configurer",
    quotas_title: "Quotas en temps réel",
    recent_audit_title: "Activité récente de l'antenne",
    btn_view_all: "Tout voir",
    btn_install_agy: "Installer / Réparer CLI",
    btn_update_cli: "Mettre à jour CLI",
    wiz_google_title: "Comptes Google (Rotation Auto)",
    lbl_auto_rotate: "Rotation automatique sur quota épuisé",
    btn_google_add: "+ Connecter un compte Google",
    btn_refresh_quotas: "Actualiser Quotas",
    agent_config_title: "Paramètres de l'Agent IA",
    btn_check_updates: "Mises à jour",
    btn_install_update_bot: "Installer / Mettre à jour",
    lbl_agent_name: "Nom de l'agent",
    lbl_model: "Modèle par défaut",
    lbl_mode: "Mode",
    lbl_effort: "Effort",
    lbl_sandbox: "Mode Sandbox CLI",
    btn_save: "Enregistrer",
    iso_ws_title: "Espace Isolé & Dossiers PC",
    btn_change_ws: "Changer l'espace",
    lbl_pc_access: "Accès aux dossiers PC choisis",
    lbl_exec_ws: "Commandes dans l'espace Agent",
    lbl_exec_pc: "Commandes sur le PC (hors espace)",
    btn_add: "Ajouter",
    mcp_title: "Serveurs MCP",
    skills_title: "Skills",
    lbl_tg_token: "Token Bot Telegram (@BotFather)",
    btn_test: "Tester",
    lbl_admin_id: "Votre ID Telegram (Admin)",
    btn_detect_id: "Détecter mon ID",
    bot_diag_title: "Diagnostic & Logs en direct",
    bridge_conn_title: "Connexion Antenne (Tailscale / LAN)",
    lbl_active: "Actif",
    bridge_perms_title: "Permissions Antenne",
    perm_read: "Lire fichiers",
    perm_write: "Écrire fichiers",
    perm_delete: "Supprimer fichiers",
    perm_exec: "Exécuter commandes",
    lbl_exec_policy: "Politique commandes",
    lbl_cmd_list: "Commandes",
    wh_title: "Webhook Notifications Telegram (Sans IA)",
    wh_desc: "Permet à vos scripts externes d'envoyer des alertes Telegram sans consommer de tokens.",
    audit_title: "Journal d'audit",
    btn_clear: "Vider",
    srv_add_title: "Connecter un Serveur Agent",
    srv_list_title: "Serveurs enregistrés",
    tasks_sched_title: "Tâches automatiques",
    tasks_bg_title: "Processus actifs",
    usage_accounts_title: "Quotas par Compte Google",
    usage_models_title: "Consommation par Modèle",
    files_title: "Explorateur de Fichiers",
    sys_settings_title: "Démarrage & Réseau",
    lbl_startup: "Lancer au démarrage de Windows",
    lbl_startup_headless: "Démarrer en mode silencieux",
    lbl_bind_mode: "Interface réseau",
    lbl_port: "Port",
    lbl_allowed_ips: "IPs autorisées (optionnel)",
    pick_title: "Choisir votre Agent KYRO",
    pick_sub: "Connectez un agent sur serveur distant ou configurez un agent local sur ce PC.",
    pick_remote_title: "🌐 Agent sur Serveur Distant",
    pick_remote_desc: "Votre agent tourne sur un serveur (Tailscale / LAN). Ce PC sert de contrôle et de pont.",
    pick_btn_remote: "Connecter le serveur",
    pick_local_title: "💻 Agent Local (Ce PC)",
    pick_local_desc: "Assistant guidé étape par étape pour installer CLI, compte Google, Agent IA et Bot Telegram sur ce PC.",
    pick_btn_local: "Configurer l'Agent Local ➔",
    status_installed: "Installé",
    status_missing: "Non installé",
    status_running: "En cours",
    status_stopped: "Arrêté",
    status_active: "Actif",
    status_inactive: "Inactif",
    saved_toast: "Enregistré !",
    copied_toast: "Copié !",
  },
  en: {
    app_subtitle: "Control Center",
    lbl_active_agent: "Active Agent",
    btn_switch: "Switch",
    nav_overview: "Overview",
    nav_cli: "CLI & Google",
    nav_agent: "AI Agent",
    nav_bot: "Telegram Bot",
    nav_bridge: "Network Bridge",
    nav_servers: "Remote Servers",
    nav_tasks: "Tasks & Usage",
    nav_files: "Explorer",
    nav_settings: "Settings",
    pill_bridge: "Bridge",
    btn_wizard: "Setup Wizard",
    btn_refresh: "Refresh",
    btn_manage: "Manage CLI",
    card_local_agent: "Agent & Telegram Bot",
    btn_start: "Start",
    btn_stop: "Stop",
    btn_restart: "Restart",
    btn_autofix: "Auto-Fix",
    btn_autofix_full: "Diagnose & Auto-Fix",
    card_bridge: "Network Bridge",
    btn_configure: "Configure",
    quotas_title: "Real-Time Quotas",
    recent_audit_title: "Recent Bridge Activity",
    btn_view_all: "View all",
    btn_install_agy: "Install / Repair CLI",
    btn_update_cli: "Update CLI",
    wiz_google_title: "Google Accounts (Auto-Rotate)",
    lbl_auto_rotate: "Auto-rotate on quota exhausted",
    btn_google_add: "+ Connect Google Account",
    btn_refresh_quotas: "Refresh Quotas",
    agent_config_title: "AI Agent Settings",
    btn_check_updates: "Check Updates",
    btn_install_update_bot: "Install / Update",
    lbl_agent_name: "Agent Name",
    lbl_model: "Default Model",
    lbl_mode: "Mode",
    lbl_effort: "Effort",
    lbl_sandbox: "CLI Sandbox Mode",
    btn_save: "Save",
    iso_ws_title: "Isolated Space & PC Folders",
    btn_change_ws: "Change space",
    lbl_pc_access: "Access selected PC folders",
    lbl_exec_ws: "Commands in Agent Space",
    lbl_exec_pc: "Commands on PC (outside space)",
    btn_add: "Add",
    mcp_title: "MCP Servers",
    skills_title: "Skills",
    lbl_tg_token: "Telegram Bot Token (@BotFather)",
    btn_test: "Test",
    lbl_admin_id: "Your Telegram ID (Admin)",
    btn_detect_id: "Detect My ID",
    bot_diag_title: "Diagnostics & Live Logs",
    bridge_conn_title: "Bridge Connection (Tailscale / LAN)",
    lbl_active: "Enabled",
    bridge_perms_title: "Bridge Permissions",
    perm_read: "Read files",
    perm_write: "Write files",
    perm_delete: "Delete files",
    perm_exec: "Execute commands",
    lbl_exec_policy: "Command Policy",
    lbl_cmd_list: "Commands",
    wh_title: "Telegram Notification Webhook (No AI)",
    wh_desc: "Allows external scripts to send Telegram alerts without using AI tokens.",
    audit_title: "Audit Log",
    btn_clear: "Clear",
    srv_add_title: "Connect Remote Agent Server",
    srv_list_title: "Saved Servers",
    tasks_sched_title: "Scheduled Tasks",
    tasks_bg_title: "Active Processes",
    usage_accounts_title: "Quotas per Google Account",
    usage_models_title: "Per-Model Usage",
    files_title: "File Explorer",
    sys_settings_title: "Startup & Network",
    lbl_startup: "Launch on Windows Startup",
    lbl_startup_headless: "Start in Silent Mode",
    lbl_bind_mode: "Network Interface",
    lbl_port: "Port",
    lbl_allowed_ips: "Allowed IPs (optional)",
    pick_title: "Choose Your KYRO Agent",
    pick_sub: "Connect to a remote server agent or set up a local agent on this PC.",
    pick_remote_title: "🌐 Remote Server Agent",
    pick_remote_desc: "Your agent runs on a server (Tailscale / LAN). This PC acts as control center & bridge.",
    pick_btn_remote: "Connect Server",
    pick_local_title: "💻 Local Agent (This PC)",
    pick_local_desc: "Step-by-step guided wizard to install CLI, Google account, AI Agent & Telegram Bot on this PC.",
    pick_btn_local: "Setup Local Agent ➔",
    status_installed: "Installed",
    status_missing: "Not installed",
    status_running: "Running",
    status_stopped: "Stopped",
    status_active: "Active",
    status_inactive: "Inactive",
    saved_toast: "Saved!",
    copied_toast: "Copied!",
  }
};

let currentLang = "fr";
let state = {};
let skillsCache = [];
let _wizStep = 1;
let _googlePollTimer = null;
let _lastToast = { msg: "", ts: 0 };

function t(key) {
  return (I18N[currentLang] && I18N[currentLang][key]) || key;
}

function applyLang(lang) {
  currentLang = lang === "en" ? "en" : "fr";
  document.querySelectorAll(".lang-btn").forEach(b => b.classList.toggle("active", b.dataset.lang === currentLang));
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  const activeNav = document.querySelector(".nav-item.active");
  if (activeNav) document.getElementById("page-title").textContent = t(`nav_${activeNav.dataset.tab}`);
}

function toast(msg) {
  const now = Date.now();
  if (_lastToast.msg === msg && (now - _lastToast.ts) < 1200) return;
  _lastToast = { msg, ts: now };
  const c = document.getElementById("toast-container");
  c.innerHTML = "";
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  c.appendChild(el);
  setTimeout(() => el.remove(), 2400);
}

async function api(url, method = "GET", body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  return await res.json();
}

function switchTab(tab) {
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.toggle("active", p.id === `tab-${tab}`));
  document.getElementById("page-title").textContent = t(`nav_${tab}`);
  if (tab === "agent") { loadMcp(); loadSkills(); }
  else if (tab === "bot") { loadBotLogs(); }
  else if (tab === "bridge") { loadAudit(); }
  else if (tab === "servers") { loadServers(); }
  else if (tab === "tasks") { loadTasksAndUsage(); }
  else if (tab === "files") { loadFileExplorerTargets(); loadFiles(""); }
}
window.switchTab = switchTab;

window.copyText = (elId) => {
  navigator.clipboard.writeText(document.getElementById(elId).textContent);
  toast(t("copied_toast"));
};

async function loadOverview(forceRefresh = false) {
  const data = await api(`/api/local/overview${forceRefresh ? "?refresh=true" : ""}`);
  state = data;
  const cfg = data.config || {};
  if (cfg.language && cfg.language !== currentLang) applyLang(cfg.language);

  const target = data.active_target || "";
  const pickerModal = document.getElementById("target-picker-modal");
  if (!target) {
    renderPickerServers(cfg.remote_servers || []);
    pickerModal.classList.remove("hidden");
    document.getElementById("btn-close-picker").classList.add("hidden");
  } else {
    pickerModal.classList.add("hidden");
  }
  document.getElementById("sidebar-active-target").textContent = target.startsWith("remote:") ? `🌐 ${target.slice(7)}` : (target === "local" ? "💻 Local PC" : "—");

  const agy = data.agy || {};
  const agent = data.agent || {};
  const net = data.network || {};
  const ts = net.tailscale || {};
  document.getElementById("host-summary").textContent = `${net.hostname || "PC"} • LAN: ${net.lan_ip || "—"} • Tailscale: ${ts.tailscale_ip || "—"}`;
  document.getElementById("pill-bridge").classList.toggle("online", !!cfg.bridge_enabled);
  document.getElementById("pill-ts").classList.toggle("online", !!ts.running);

  // CLI status
  const agyBadge = document.getElementById("ov-agy-badge");
  agyBadge.textContent = agy.installed ? t("status_installed") : t("status_missing");
  agyBadge.className = `badge ${agy.installed ? "ok" : "err"}`;
  document.getElementById("cli-status-badge").textContent = agyBadge.textContent;
  document.getElementById("cli-status-badge").className = agyBadge.className;
  document.getElementById("ov-agy-ver").textContent = agy.installed ? `v${agy.version}` : "—";
  document.getElementById("ag-cli-ver").textContent = agy.installed ? `v${agy.version}` : t("status_missing");
  document.getElementById("ov-agy-path").textContent = agy.path || "—";
  document.getElementById("cli-path-txt").textContent = agy.path || "—";

  // Agent & Bot status
  const agBadge = document.getElementById("ov-agent-badge");
  agBadge.textContent = agent.running ? t("status_running") : t("status_stopped");
  agBadge.className = `badge ${agent.running ? "ok" : "warn"}`;
  document.getElementById("ov-agent-ver").textContent = `${agent.agent_name || "KYRO"} v${agent.bot_version || "1.0.0"}`;
  document.getElementById("ov-agent-model").textContent = `Python: ${agent.python_installed ? "OK" : "Auto-install"} • Model: ${agent.model || "auto"}`;

  // Bridge status
  const port = cfg.bridge_port || 8765;
  const brBadge = document.getElementById("ov-bridge-badge");
  brBadge.textContent = cfg.bridge_enabled ? t("status_active") : t("status_inactive");
  brBadge.className = `badge ${cfg.bridge_enabled ? "ok" : "err"}`;
  document.getElementById("ov-ts-ip").textContent = ts.tailscale_ip ? `${ts.tailscale_ip}:${port}` : `LAN:${port}`;
  document.getElementById("ov-lan-ip").textContent = `LAN: ${net.lan_ip}:${port}`;

  // Quotas
  document.getElementById("quotas-list").innerHTML = (agy.usage || []).map(u => {
    const pct = parseInt(u.remaining, 10) || 0;
    return `<div class="quota-item"><div class="info-row"><strong>${u.group}</strong><span class="badge ok">${u.remaining}</span></div><div class="muted small mt-12">${u.bucket}</div><div class="progress-bar"><div class="progress-fill" style="width:${pct}%"></div></div></div>`;
  }).join("");

  // Google Pool
  const gBadge = document.getElementById("wiz-google-badge");
  gBadge.textContent = agy.logged_in ? "Connecté" : "Non connecté";
  gBadge.className = `badge ${agy.logged_in ? "ok" : "warn"}`;
  renderGooglePool(data.google_pool || {});

  // Agent & Bot forms
  document.getElementById("cfg-agent-name").value = agent.agent_name || "KYRO";
  document.getElementById("cfg-admin-id").value = agent.allowed_user_id || "";
  document.getElementById("cfg-model").value = agent.model || "auto";
  document.getElementById("cfg-mode").value = agent.mode || "auto-approve";
  document.getElementById("cfg-effort").value = agent.effort || "auto";
  document.getElementById("cfg-sandbox").checked = !!agent.sandbox;

  renderFolders(data.folders || {});

  // Bridge & Webhook
  document.getElementById("br-enabled").checked = !!cfg.bridge_enabled;
  const tsUrl = ts.tailscale_ip ? `http://${ts.tailscale_ip}:${port}` : `http://127.0.0.1:${port}`;
  const lanUrl = `http://${net.lan_ip || "127.0.0.1"}:${port}`;
  document.getElementById("br-ts-url").textContent = tsUrl;
  document.getElementById("br-lan-url").textContent = lanUrl;
  document.getElementById("br-token").textContent = cfg.bridge_token || "";
  document.getElementById("br-pair-cmd").textContent = `python remote_pc.py pair ${net.hostname || "mypc"} ${tsUrl} ${cfg.bridge_token}`;

  document.getElementById("perm-read").checked = !!cfg.allow_read;
  document.getElementById("perm-write").checked = !!cfg.allow_write;
  document.getElementById("perm-delete").checked = !!cfg.allow_delete;
  document.getElementById("perm-exec").checked = !!cfg.allow_exec;
  document.getElementById("perm-exec-policy").value = cfg.exec_policy || "blocklist";
  updateCmdListInput();

  document.getElementById("wh-enabled").checked = !!cfg.webhook_enabled;
  const whUrl = `${ts.tailscale_ip ? tsUrl : lanUrl}/api/webhook/telegram`;
  document.getElementById("wh-url").textContent = whUrl;
  document.getElementById("wh-token").textContent = cfg.webhook_token || "";
  document.getElementById("wh-python-snippet").textContent = `import requests; requests.post("${whUrl}", headers={"Authorization": "Bearer ${cfg.webhook_token || ""}"}, json={"title": "Job Done", "message": "Task finished!"})`;

  // Settings
  document.getElementById("set-startup").checked = !!data.startup_enabled;
  document.getElementById("set-bind-mode").value = cfg.bind_mode || "all";
  document.getElementById("set-port").value = port;
  document.getElementById("set-allowed-ips").value = (cfg.allowed_remote_ips || []).join(", ");

  const tsBadge = document.getElementById("set-ts-state");
  tsBadge.textContent = ts.backend_state || "Unknown";
  tsBadge.className = `badge ${ts.running ? "ok" : "warn"}`;
  document.getElementById("set-ts-ip").textContent = ts.tailscale_ip || "—";
  document.getElementById("set-ts-dns").textContent = ts.dns_name || "—";
  document.getElementById("set-lan-ip").textContent = net.lan_ip || "—";
  document.getElementById("ts-peers-list").innerHTML = (ts.peers || []).map(p => `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${p.name} <span class="badge ${p.online ? "ok" : ""}">${p.os}</span></div><div class="list-item-sub">${p.ip}</div></div><span class="badge ${p.online ? "ok" : ""}">${p.online ? "Online" : "Offline"}</span></div>`).join("");

  renderAudit(data.audit_log || [], "ov-audit-preview", 5);
  renderAudit(data.audit_log || [], "audit-table", 80);

  if (target.startsWith("remote:")) loadRemoteOverviewOverlay(target.slice(7));
}

function updateCmdListInput() {
  const cfg = state.config || {};
  const pol = document.getElementById("perm-exec-policy").value;
  document.getElementById("perm-cmd-list").value = (pol === "whitelist" ? (cfg.exec_whitelist || []) : (cfg.exec_blocklist || [])).join(", ");
}

function renderFolders(fState) {
  document.getElementById("iso-agent-ws").textContent = fState.agent_workspace || "";
  document.getElementById("iso-pc-access").checked = !!fState.pc_access_enabled;
  document.getElementById("wiz-pc-access").checked = !!fState.pc_access_enabled;
  document.getElementById("iso-exec-ws").checked = fState.allow_exec_workspace !== false;
  document.getElementById("wiz-exec-ws").checked = fState.allow_exec_workspace !== false;
  document.getElementById("iso-exec-pc").checked = !!fState.allow_exec_pc;
  document.getElementById("wiz-exec-pc").checked = !!fState.allow_exec_pc;

  const pcFolders = fState.pc_folders || [];
  document.getElementById("folders-list").innerHTML = pcFolders.length ? pcFolders.map(f => `
    <div class="list-item"><div class="list-item-main"><div class="list-item-title">${f}</div></div>
    <button class="btn btn-danger btn-xs" onclick="removeFolder('${f.replace(/\\/g, "\\\\")}')">×</button></div>`).join("")
    : `<div class="muted small">Aucun dossier PC partagé (100% isolé).</div>`;
}
window.removeFolder = async (p) => { renderFolders(await api("/api/local/folders/remove", "POST", { path: p })); toast(t("saved_toast")); };

function renderGooglePool(pool) {
  document.getElementById("google-auto-rotate").checked = pool.auto_rotate !== false;
  const accounts = pool.accounts || [];
  document.getElementById("google-pool-list").innerHTML = accounts.length ? accounts.map(a => {
    const qBadges = (a.quotas || []).slice(0, 4).map(q => `<span class="badge">${q.group.split(" ")[0]}: ${q.remaining}</span>`).join(" ");
    return `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${a.email} ${a.is_active ? `<span class="badge ok">Actif</span>` : ""}</div>${qBadges ? `<div class="row gap-8 mt-12" style="flex-wrap:wrap">${qBadges}</div>` : ""}</div><div class="row gap-8">${!a.is_active ? `<button class="btn btn-ghost btn-xs" onclick="switchGoogleAcc('${a.email}')">Activer</button>` : ""}<button class="btn btn-danger btn-xs" onclick="removeGoogleAcc('${a.email}')">×</button></div></div>`;
  }).join("") : `<div class="muted small">Aucun compte connecté.</div>`;
}
window.switchGoogleAcc = async (email) => { await api("/api/local/google/switch", "POST", { email }); toast(`Compte : ${email}`); loadOverview(true); };
window.removeGoogleAcc = async (email) => { await api("/api/local/google/remove", "POST", { email }); loadOverview(); };

function startGoogleLoginWithPoll(statusElId = null) {
  api("/api/local/google/add-login", "POST", {}).then(res => {
    toast(res.message || (res.ok ? "Connexion ouverte" : res.error));
  });
  if (_googlePollTimer) clearInterval(_googlePollTimer);
  let tries = 0;
  _googlePollTimer = setInterval(async () => {
    tries++;
    if (tries > 60) { clearInterval(_googlePollTimer); return; }
    const p = await api("/api/local/google/poll-login");
    if (p.logged_in) {
      clearInterval(_googlePollTimer);
      if (statusElId) document.getElementById(statusElId).textContent = `Connecté : ${p.email}`;
      toast(`Google connecté : ${p.email}`);
      loadOverview(true);
    }
  }, 2000);
}

// 5-Step Guided Setup Wizard
const WIZ_TITLES = [
  "1/5 • Antigravity CLI",
  "2/5 • Connexion Google",
  "3/5 • Installation Agent KYRO",
  "4/5 • Bot Telegram & ID Admin",
  "5/5 • Accès & Démarrage",
];
function openWizard(step = 1) {
  _wizStep = step;
  document.getElementById("wizard-modal").classList.remove("hidden");
  renderWizardStep();
}
function renderWizardStep() {
  document.getElementById("wiz-step-badge").textContent = `Étape ${_wizStep} / 5`;
  document.getElementById("wiz-step-title").textContent = WIZ_TITLES[_wizStep - 1];
  document.querySelectorAll(".wiz-pane").forEach(p => p.classList.toggle("hidden", parseInt(p.dataset.step, 10) !== _wizStep));
  document.getElementById("wiz-btn-prev").disabled = (_wizStep === 1);
  document.getElementById("wiz-btn-next").textContent = (_wizStep === 5) ? "Terminer & Démarrer ✓" : "Suivant →";

  const agy = state.agy || {};
  const ag = state.agent || {};
  document.getElementById("wiz-s1-status").textContent = agy.installed ? `Installé (v${agy.version})` : "Non installé";
  document.getElementById("wiz-s2-status").textContent = agy.logged_in ? `Connecté (${(state.google_pool || {}).active_email || "OK"})` : "Non connecté";
  document.getElementById("wiz-s3-status").textContent = ag.installed ? `Prêt (v${ag.bot_version || "1.0.0"})` : "À vérifier";
}

async function loadBotLogs() {
  const res = await api("/api/local/bot/logs");
  document.getElementById("bot-logs-box").textContent = (res.lines || []).join("\n");
}

let _taskPollTimer = null;
function startTaskPolling() {
  if (_taskPollTimer) return;
  const banner = document.getElementById("live-task-banner");
  _taskPollTimer = setInterval(async () => {
    try {
      const st = await api("/api/local/task-status");
      if (st.active) {
        banner.classList.remove("hidden");
        document.getElementById("live-task-step").textContent = st.step || "...";
        document.getElementById("live-task-detail").textContent = st.detail || "";
        document.getElementById("live-task-pct").textContent = `${st.progress || 0}%`;
        document.getElementById("live-task-bar").style.width = `${st.progress || 0}%`;
      } else {
        banner.classList.add("hidden");
        clearInterval(_taskPollTimer);
        _taskPollTimer = null;
      }
    } catch (_) {}
  }, 700);
}

async function runBotAction(ep) {
  startTaskPolling();
  const res = await api(ep, "POST", {});
  document.getElementById("live-task-banner").classList.add("hidden");
  if (res.ok === false) {
    toast(res.error || "Erreur");
    if (res.logs) {
      document.getElementById("bot-logs-box").textContent = res.logs;
      switchTab("bot");
    }
  } else {
    toast("OK");
  }
  loadOverview();
  if (document.getElementById("tab-bot").classList.contains("active")) loadBotLogs();
}

async function runAutoFix() {
  startTaskPolling();
  toast("Diagnostic & réparation en cours...");
  const res = await api("/api/local/bot/autofix", "POST", {});
  document.getElementById("live-task-banner").classList.add("hidden");
  document.getElementById("bot-autofix-status").textContent = (res.fixes || []).join(" • ") + (res.error ? ` | Erreur: ${res.error}` : "");
  if (res.logs) document.getElementById("bot-logs-box").textContent = res.logs;
  toast(res.ok ? "Réparation terminée !" : (res.error || "Erreur"));
  loadOverview();
  loadBotLogs();
}

async function loadMcp() {
  const res = await api("/api/local/mcp");
  document.getElementById("mcp-list").innerHTML = (res.servers || []).map(s => `
    <div class="list-item"><div class="list-item-main"><div class="list-item-title">${s.name} <span class="badge">${s.type}</span></div><div class="list-item-sub">${s.target || ""}</div></div>
    <input type="checkbox" class="toggle" ${s.enabled ? "checked" : ""} onchange="toggleMcp('${s.name}', this.checked)" /><button class="btn btn-danger btn-xs" onclick="removeMcp('${s.name}')">×</button></div>`).join("");
}
window.toggleMcp = async (name, enable) => { await api("/api/local/mcp/toggle", "POST", { name, enable }); toast(`${name}: ${enable ? "ON" : "OFF"}`); };
window.removeMcp = async (name) => { await api("/api/local/mcp/remove", "POST", { name }); loadMcp(); };

async function loadSkills() {
  skillsCache = (await api("/api/local/skills")).skills || [];
  renderSkills();
}
function renderSkills() {
  const q = (document.getElementById("skills-search").value || "").toLowerCase();
  document.getElementById("skills-list").innerHTML = skillsCache.filter(s => !q || s.name.toLowerCase().includes(q)).map(s => `
    <div class="list-item"><div class="list-item-main"><div class="list-item-title">${s.name} <span class="badge">${s.scope}</span></div><div class="list-item-sub">${s.description || s.folder}</div></div>
    <input type="checkbox" class="toggle" ${s.enabled ? "checked" : ""} onchange="toggleSkill('${s.path.replace(/\\/g, "\\\\")}', this.checked)" /></div>`).join("");
}
window.toggleSkill = async (path, enable) => { await api("/api/local/skills/toggle", "POST", { path, enable }); loadSkills(); };

async function loadAudit() { renderAudit((await api("/api/local/audit")).audit_log || [], "audit-table", 100); }
function renderAudit(rows, id, limit) {
  document.getElementById(id).innerHTML = rows.length ? rows.slice(0, limit).map(r => `<div class="audit-row"><span class="muted">${r.ts}</span><span>${r.client_ip}</span><strong>${r.action}</strong><span class="muted" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${r.target}</span><span class="badge ${r.status === "ALLOWED" ? "ok" : "err"}">${r.status}</span></div>`).join("") : `<div class="muted small">—</div>`;
}

async function loadServers() {
  const list = (await api("/api/local/servers")).servers || [];
  document.getElementById("servers-list").innerHTML = list.length ? list.map(s => `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${s.alias}</div><div class="list-item-sub">${s.url}</div></div><div class="row gap-8"><button class="btn btn-primary btn-xs" onclick="inspectServer('${s.alias}')">Gérer</button><button class="btn btn-danger btn-xs" onclick="removeServer('${s.alias}')">×</button></div></div>`).join("") : `<div class="muted small">Aucun serveur configuré.</div>`;
}
window.removeServer = async (alias) => { await api("/api/local/servers/remove", "POST", { alias }); loadServers(); };
window.inspectServer = async (alias) => {
  window._activeSrvAlias = alias;
  document.getElementById("srv-detail-card").classList.remove("hidden");
  document.getElementById("srv-detail-title").textContent = `Serveur : ${alias}`;
  const st = await api("/api/local/servers/proxy", "POST", { alias, method: "GET", endpoint: "/api/server/status" });
  const statsEl = document.getElementById("srv-detail-stats");
  if (!st.ok) { statsEl.innerHTML = `<div class="badge err">${st.error || "Hors ligne"}</div>`; return; }
  const ag = st.agent || {};
  const agy = st.agy || {};
  statsEl.innerHTML = `
    <div class="info-box"><div class="muted small">Agent</div><strong>${ag.running ? "🟢 Running" : "🟡 Stopped"} (v${ag.bot_version || "?"})</strong></div>
    <div class="info-box"><div class="muted small">CPU / RAM</div><strong>${st.cpu_percent}% • RAM ${st.ram_used_percent}%</strong></div>
    <div class="info-box"><div class="muted small">CLI & Google</div><strong>v${agy.version || "?"} • ${(st.google_pool || {}).active_email || "—"}</strong></div>`;
  const logs = await api("/api/local/servers/proxy", "POST", { alias, method: "GET", endpoint: "/api/server/logs" });
  document.getElementById("srv-logs-box").textContent = (logs.lines || []).join("\n");
};

function renderPickerServers(servers) {
  document.getElementById("picker-saved-servers").innerHTML = servers.map(s => `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${s.alias}</div><div class="list-item-sub">${s.url}</div></div><button class="btn btn-primary btn-xs" onclick="selectRemoteTarget('${s.alias}')">Choisir</button></div>`).join("");
}
window.selectRemoteTarget = async (alias) => {
  await api("/api/local/config", "POST", { active_target: `remote:${alias}`, setup_completed: true });
  document.getElementById("target-picker-modal").classList.add("hidden");
  loadOverview();
};

async function loadRemoteOverviewOverlay(alias) {
  const st = await api("/api/local/servers/proxy", "POST", { alias, method: "GET", endpoint: "/api/server/status" });
  if (!st.ok) return;
  const ag = st.agent || {};
  const agy = st.agy || {};
  document.getElementById("ov-agy-badge").textContent = "Serveur Distant";
  document.getElementById("ov-agy-badge").className = "badge ok";
  document.getElementById("ov-agy-ver").textContent = agy.installed ? `v${agy.version}` : "—";
  document.getElementById("ov-agy-path").textContent = `${st.hostname || alias} • CPU ${st.cpu_percent}% • RAM ${st.ram_used_percent}%`;
  document.getElementById("ov-agent-badge").textContent = ag.running ? t("status_running") : t("status_stopped");
  document.getElementById("ov-agent-badge").className = `badge ${ag.running ? "ok" : "warn"}`;
  document.getElementById("ov-agent-ver").textContent = `${ag.agent_name || "KYRO"} v${ag.bot_version || "1.0.0"}`;
  document.getElementById("ov-agent-model").textContent = `Remote: ${alias} • Model: ${ag.model || "auto"}`;
  document.getElementById("quotas-list").innerHTML = (agy.usage || []).map(u => `<div class="quota-item"><div class="info-row"><strong>${u.group}</strong><span class="badge ok">${u.remaining}</span></div><div class="muted small mt-12">${u.bucket}</div><div class="progress-bar"><div class="progress-fill" style="width:${parseInt(u.remaining,10)||0}%"></div></div></div>`).join("");
}

async function loadTasksAndUsage() {
  const tRes = await api("/api/local/tasks");
  document.getElementById("sched-tasks-list").innerHTML = (tRes.scheduled || []).map(x => `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${x.name} <span class="badge ${x.status==="active"?"ok":"warn"}">${x.status}</span></div><div class="list-item-sub">${x.schedule_expr} • ${x.next_run}</div></div><div class="row gap-8"><button class="btn btn-ghost btn-xs" onclick="toggleSchedTask(${x.id}, ${x.status==="active"})">${x.status==="active"?"Pause":"Activer"}</button><button class="btn btn-danger btn-xs" onclick="deleteSchedTask(${x.id})">×</button></div></div>`).join("") || `<div class="muted small">Aucune tâche.</div>`;
  document.getElementById("bg-procs-list").innerHTML = (tRes.processes || []).map(p => `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${p.name} <span class="badge">PID ${p.pid}</span></div><div class="list-item-sub">${p.cmd}</div></div><span class="badge ok">${p.ram_mb} MB</span></div>`).join("") || `<div class="muted small">Aucun processus.</div>`;
  const uRes = await api("/api/local/usage");
  document.getElementById("usage-live-bars").innerHTML = (uRes.live_usage || []).map(u => `<div class="quota-item"><div class="info-row"><strong>${u.group}</strong><span class="badge ok">${u.remaining}</span></div><div class="muted small mt-12">${u.bucket}</div><div class="progress-bar"><div class="progress-fill" style="width:${parseInt(u.remaining,10)||0}%"></div></div></div>`).join("");
  document.getElementById("usage-models-list").innerHTML = (uRes.models || []).map(m => `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${m.model}</div><div class="list-item-sub">${m.requests_today} req • ${m.tokens_today.toLocaleString()} tok</div></div><span class="badge">${m.total_tokens.toLocaleString()} total</span></div>`).join("") || `<div class="muted small">Aucune statistique.</div>`;
  const pool = await api("/api/local/google/pool");
  document.getElementById("usage-accounts-list").innerHTML = (pool.accounts || []).map(a => `<div class="list-item"><div class="list-item-main"><div class="list-item-title">${a.email} ${a.is_active ? `<span class="badge ok">Actif</span>` : ""}</div><div class="row gap-8 mt-12" style="flex-wrap:wrap">${(a.quotas||[]).map(q => `<span class="badge ok">${q.group}: ${q.remaining}</span>`).join(" ") || `<span class="muted small">Cliquez Actualiser Quotas</span>`}</div></div></div>`).join("") || `<div class="muted small">Aucun compte Google.</div>`;
}
window.toggleSchedTask = async (id, pause) => { await api("/api/local/tasks/toggle", "POST", { id, pause }); loadTasksAndUsage(); };
window.deleteSchedTask = async (id) => { await api("/api/local/tasks/delete", "POST", { id }); loadTasksAndUsage(); };

async function fileApi(action, body) {
  const target = document.getElementById("files-target-select").value || "local";
  return target === "local" ? api(`/api/local/files/${action}`, "POST", body) : api("/api/local/servers/proxy", "POST", { alias: target, method: "POST", endpoint: `/api/server/files/${action}`, body });
}
async function loadFileExplorerTargets() {
  const sel = document.getElementById("files-target-select");
  const list = (await api("/api/local/servers")).servers || [];
  sel.innerHTML = `<option value="local">Agent Local (Ce PC)</option>` + list.map(s => `<option value="${s.alias}">Serveur: ${s.alias}</option>`).join("");
  const active = (state.active_target || "");
  if (active.startsWith("remote:") && [...sel.options].some(o => o.value === active.slice(7))) sel.value = active.slice(7);
}
async function loadFiles(rel) {
  window._filesCurPath = rel || "";
  document.getElementById("files-cur-path").textContent = "/" + window._filesCurPath;
  document.getElementById("files-preview-box").classList.add("hidden");
  const res = await fileApi("list", { rel_path: window._filesCurPath });
  document.getElementById("files-list").innerHTML = res.ok ? ((res.items || []).map(it => `<div class="list-item"><div class="list-item-main" style="cursor:${it.is_dir?"pointer":"default"}" onclick="${it.is_dir?`loadFiles('${it.rel_path}')`:""}"><div class="list-item-title">${it.is_dir?"📁":"📄"} ${it.name}</div><div class="list-item-sub">${it.is_dir?"Dossier":`${it.size} bytes`}</div></div><div class="row gap-8">${!it.is_dir?`<button class="btn btn-ghost btn-xs" onclick="previewAgentFile('${it.rel_path}')">Voir</button><button class="btn btn-primary btn-xs" onclick="downloadAgentFile('${it.rel_path}','${it.name}')">Télécharger</button>`:""}<button class="btn btn-danger btn-xs" onclick="deleteAgentFile('${it.rel_path}')">×</button></div></div>`).join("") || `<div class="muted small">Dossier vide.</div>`) : `<div class="badge err">${res.error}</div>`;
}
window.loadFiles = loadFiles;
window.previewAgentFile = async (rel) => { const r = await fileApi("read", { rel_path: rel }); const b = document.getElementById("files-preview-box"); b.classList.remove("hidden"); b.textContent = r.is_text ? r.text : "[Binaire]"; };
window.downloadAgentFile = async (rel, name) => { const r = await fileApi("read", { rel_path: rel }); if (!r.ok || !r.data_b64) return toast("Erreur"); const bin = atob(r.data_b64); const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([Uint8Array.from(bin, c => c.charCodeAt(0))])); a.download = name; a.click(); };
window.deleteAgentFile = async (rel) => { await fileApi("delete", { rel_path: rel }); loadFiles(window._filesCurPath || ""); };

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".nav-item").forEach(b => b.addEventListener("click", () => switchTab(b.dataset.tab)));
  document.querySelectorAll(".lang-btn").forEach(b => b.addEventListener("click", async () => { applyLang(b.dataset.lang); await api("/api/local/config", "POST", { language: currentLang }); }));
  document.getElementById("btn-refresh").addEventListener("click", () => loadOverview(true));
  document.getElementById("btn-open-wizard").addEventListener("click", () => openWizard(1));

  // Target Picker
  document.getElementById("btn-switch-target").addEventListener("click", () => {
    renderPickerServers((state.config || {}).remote_servers || []);
    document.getElementById("btn-close-picker").classList.remove("hidden");
    document.getElementById("target-picker-modal").classList.remove("hidden");
  });
  document.getElementById("btn-close-picker").addEventListener("click", () => document.getElementById("target-picker-modal").classList.add("hidden"));
  document.getElementById("btn-pick-use-local").addEventListener("click", async () => {
    await api("/api/local/config", "POST", { active_target: "local" });
    document.getElementById("target-picker-modal").classList.add("hidden");
    await loadOverview(true);
    if (!(state.config || {}).setup_completed) openWizard(1);
  });
  document.getElementById("btn-pick-connect-remote").addEventListener("click", async () => {
    const alias = document.getElementById("pick-srv-alias").value.trim();
    const url = document.getElementById("pick-srv-url").value.trim();
    const token = document.getElementById("pick-srv-token").value.trim();
    if (!alias || !url || !token) return toast("Remplissez Alias, URL et Token.");
    await api("/api/local/servers/add", "POST", { alias, url, token });
    await api("/api/local/config", "POST", { active_target: `remote:${alias}`, setup_completed: true });
    document.getElementById("target-picker-modal").classList.add("hidden");
    loadOverview(true);
  });

  // 5-Step Wizard handlers
  document.getElementById("btn-wiz-close").addEventListener("click", () => document.getElementById("wizard-modal").classList.add("hidden"));
  document.getElementById("wiz-btn-prev").addEventListener("click", () => { if (_wizStep > 1) { _wizStep--; renderWizardStep(); } });
  document.getElementById("wiz-btn-next").addEventListener("click", async () => {
    if (_wizStep === 4) {
      await api("/api/local/agent/config", "POST", {
        telegram_bot_token: document.getElementById("wiz-tg-token").value.trim() || undefined,
        allowed_user_id: document.getElementById("wiz-admin-id").value.trim() || undefined,
      });
    }
    if (_wizStep < 5) { _wizStep++; renderWizardStep(); return; }
    await api("/api/local/config", "POST", { setup_completed: true, active_target: "local" });
    document.getElementById("wizard-modal").classList.add("hidden");
    await runBotAction("/api/local/agent/start");
    toast("Setup terminé !");
  });
  document.getElementById("wiz-btn-install-agy").addEventListener("click", async () => {
    const log = document.getElementById("wiz-s1-log"); log.classList.remove("hidden"); log.textContent = "Installation en cours...";
    const r = await api("/api/local/agy/install", "POST", {}); log.textContent = r.output || "OK";
    await loadOverview(true); renderWizardStep();
  });
  document.getElementById("wiz-btn-google-login").addEventListener("click", () => startGoogleLoginWithPoll("wiz-s2-status"));
  document.getElementById("wiz-btn-install-agent").addEventListener("click", async () => {
    startTaskPolling();
    const log = document.getElementById("wiz-s3-log"); log.classList.remove("hidden"); log.textContent = "Installation des dépendances...";
    const r = await api("/api/local/agent/install-update", "POST", {}); log.textContent = r.output || "OK";
    document.getElementById("live-task-banner").classList.add("hidden");
    await loadOverview(true); renderWizardStep();
  });
  document.getElementById("wiz-btn-test-tg").addEventListener("click", async () => {
    const r = await api("/api/local/telegram/test", "POST", { token: document.getElementById("wiz-tg-token").value.trim() });
    toast(r.ok ? `Bot OK: @${r.username}` : `Erreur: ${r.error}`);
  });
  document.getElementById("wiz-btn-detect-id").addEventListener("click", async () => {
    const r = await api("/api/local/telegram/detect-id", "POST", { token: document.getElementById("wiz-tg-token").value.trim() });
    if (r.ok) { document.getElementById("wiz-admin-id").value = r.user_id; toast(`ID détecté : ${r.user_id} (@${r.username || r.first_name})`); }
    else { toast(r.error); }
  });

  // CLI & Google Tab
  document.getElementById("btn-install-agy").addEventListener("click", async () => {
    const b = document.getElementById("cli-console"); b.classList.remove("hidden"); b.textContent = "Installation...";
    const r = await api("/api/local/agy/install", "POST", {}); b.textContent = r.output || "OK"; loadOverview(true);
  });
  document.getElementById("btn-update-agy").addEventListener("click", async () => {
    const b = document.getElementById("cli-console"); b.classList.remove("hidden"); b.textContent = "Mise à jour...";
    const r = await api("/api/local/agy/update", "POST", {}); b.textContent = r.output || "OK"; loadOverview(true);
  });
  document.getElementById("btn-google-add").addEventListener("click", () => startGoogleLoginWithPoll());
  document.getElementById("google-auto-rotate").addEventListener("change", async (e) => { await api("/api/local/google/auto-rotate", "POST", { enabled: e.target.checked }); toast(t("saved_toast")); });
  const refreshQ = async () => { toast("Actualisation quotas..."); await api("/api/local/google/refresh-quotas", "POST", {}); await loadOverview(true); toast("Quotas à jour !"); };
  document.getElementById("btn-google-refresh-q").addEventListener("click", refreshQ);
  document.getElementById("btn-tasks-refresh-q").addEventListener("click", refreshQ);

  // Agent Tab & Isolation
  document.getElementById("agent-config-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    await api("/api/local/agent/config", "POST", {
      agent_name: document.getElementById("cfg-agent-name").value.trim() || "KYRO",
      model: document.getElementById("cfg-model").value,
      mode: document.getElementById("cfg-mode").value,
      effort: document.getElementById("cfg-effort").value,
      sandbox: document.getElementById("cfg-sandbox").checked,
    });
    toast(t("saved_toast")); loadOverview();
  });
  document.getElementById("btn-check-bot-upd").addEventListener("click", async () => { const b = document.getElementById("update-console"); b.classList.remove("hidden"); b.textContent = JSON.stringify(await api("/api/local/agent/check-updates"), null, 2); });
  document.getElementById("btn-update-bot").addEventListener("click", async () => { startTaskPolling(); const b = document.getElementById("update-console"); b.classList.remove("hidden"); b.textContent = "Mise à jour..."; b.textContent = (await api("/api/local/agent/install-update", "POST", {})).output; document.getElementById("live-task-banner").classList.add("hidden"); loadOverview(); });

  const syncIso = async (pc, ws, pcc) => { renderFolders(await api("/api/local/isolation", "POST", { pc_access_enabled: pc, allow_exec_workspace: ws, allow_exec_pc: pcc })); toast(t("saved_toast")); };
  ["iso-pc-access", "iso-exec-ws", "iso-exec-pc"].forEach(id => document.getElementById(id).addEventListener("change", () => syncIso(document.getElementById("iso-pc-access").checked, document.getElementById("iso-exec-ws").checked, document.getElementById("iso-exec-pc").checked)));
  ["wiz-pc-access", "wiz-exec-ws", "wiz-exec-pc"].forEach(id => document.getElementById(id).addEventListener("change", () => syncIso(document.getElementById("wiz-pc-access").checked, document.getElementById("wiz-exec-ws").checked, document.getElementById("wiz-exec-pc").checked)));
  document.getElementById("btn-pick-agent-ws").addEventListener("click", async () => { const p = window.pywebview && await window.pywebview.api.pick_folder(); if (p) { renderFolders(await api("/api/local/isolation", "POST", { agent_workspace: p })); toast(t("saved_toast")); } });
  document.getElementById("btn-pick-folder").addEventListener("click", async () => { const p = window.pywebview && await window.pywebview.api.pick_folder(); if (p) { renderFolders(await api("/api/local/folders/add", "POST", { path: p })); toast(t("saved_toast")); } });
  document.getElementById("btn-add-folder-manual").addEventListener("click", async () => { const v = document.getElementById("manual-folder-input").value.trim(); if (v) { renderFolders(await api("/api/local/folders/add", "POST", { path: v })); document.getElementById("manual-folder-input").value = ""; toast(t("saved_toast")); } });

  // Bot Tab
  document.getElementById("ov-btn-agent-start").addEventListener("click", () => runBotAction("/api/local/agent/start"));
  document.getElementById("ov-btn-agent-stop").addEventListener("click", () => runBotAction("/api/local/agent/stop"));
  document.getElementById("ov-btn-autofix").addEventListener("click", runAutoFix);
  document.getElementById("ag-btn-start").addEventListener("click", () => runBotAction("/api/local/agent/start"));
  document.getElementById("ag-btn-stop").addEventListener("click", () => runBotAction("/api/local/agent/stop"));
  document.getElementById("ag-btn-restart").addEventListener("click", () => runBotAction("/api/local/agent/restart"));
  document.getElementById("btn-bot-autofix").addEventListener("click", runAutoFix);
  document.getElementById("btn-bot-logs-refresh").addEventListener("click", loadBotLogs);
  document.getElementById("btn-test-tg").addEventListener("click", async () => { const r = await api("/api/local/telegram/test", "POST", { token: document.getElementById("cfg-tg-token").value.trim() }); toast(r.ok ? `OK: @${r.username}` : r.error); });
  document.getElementById("btn-detect-tg-id").addEventListener("click", async () => { const r = await api("/api/local/telegram/detect-id", "POST", { token: document.getElementById("cfg-tg-token").value.trim() }); if (r.ok) { document.getElementById("cfg-admin-id").value = r.user_id; toast(`ID: ${r.user_id}`); } else toast(r.error); });
  document.getElementById("btn-save-bot-creds").addEventListener("click", async () => { await api("/api/local/agent/config", "POST", { telegram_bot_token: document.getElementById("cfg-tg-token").value.trim() || undefined, allowed_user_id: document.getElementById("cfg-admin-id").value.trim() }); toast(t("saved_toast")); loadOverview(); });

  // MCP & Skills
  document.getElementById("skills-search").addEventListener("input", renderSkills);
  document.getElementById("btn-open-mcp-modal").addEventListener("click", () => document.getElementById("mcp-modal").classList.remove("hidden"));
  document.getElementById("btn-close-mcp-modal").addEventListener("click", () => document.getElementById("mcp-modal").classList.add("hidden"));
  document.getElementById("mcp-add-form").addEventListener("submit", async (e) => { e.preventDefault(); const a = document.getElementById("mcp-new-args").value.trim(); await api("/api/local/mcp/add", "POST", { name: document.getElementById("mcp-new-name").value.trim(), srv_type: document.getElementById("mcp-new-type").value, command_or_url: document.getElementById("mcp-new-target").value.trim(), args: a ? a.split(/\s+/) : [] }); document.getElementById("mcp-modal").classList.add("hidden"); loadMcp(); toast(t("saved_toast")); });

  // Bridge & Webhook
  document.getElementById("br-enabled").addEventListener("change", async (e) => { await api("/api/local/config", "POST", { bridge_enabled: e.target.checked }); toast(t("saved_toast")); });
  document.getElementById("btn-toggle-token").addEventListener("click", () => document.getElementById("br-token").classList.toggle("revealed"));
  document.getElementById("btn-copy-token").addEventListener("click", () => copyText("br-token"));
  document.getElementById("btn-copy-pair-cmd").addEventListener("click", () => copyText("br-pair-cmd"));
  document.getElementById("btn-regen-token").addEventListener("click", async () => { await api("/api/local/token/regenerate", "POST", {}); loadOverview(); toast(t("saved_toast")); });
  document.getElementById("perm-exec-policy").addEventListener("change", updateCmdListInput);
  document.getElementById("btn-save-perms").addEventListener("click", async () => {
    const pol = document.getElementById("perm-exec-policy").value;
    const cmds = document.getElementById("perm-cmd-list").value.split(",").map(s => s.trim()).filter(Boolean);
    const p = { allow_read: document.getElementById("perm-read").checked, allow_write: document.getElementById("perm-write").checked, allow_delete: document.getElementById("perm-delete").checked, allow_exec: document.getElementById("perm-exec").checked, exec_policy: pol };
    if (pol === "whitelist") p.exec_whitelist = cmds; else if (pol === "blocklist") p.exec_blocklist = cmds;
    await api("/api/local/config", "POST", p); toast(t("saved_toast"));
  });
  document.getElementById("btn-clear-audit").addEventListener("click", async () => { await api("/api/local/audit/clear", "POST", {}); loadAudit(); });
  document.getElementById("wh-enabled").addEventListener("change", async (e) => { await api("/api/local/config", "POST", { webhook_enabled: e.target.checked }); toast(t("saved_toast")); });
  document.getElementById("btn-wh-toggle").addEventListener("click", () => document.getElementById("wh-token").classList.toggle("revealed"));
  document.getElementById("btn-wh-regen").addEventListener("click", async () => { await api("/api/local/webhook/regenerate", "POST", {}); loadOverview(); toast(t("saved_toast")); });
  document.getElementById("btn-wh-test").addEventListener("click", async () => { const r = await api("/api/local/webhook/test", "POST", { message: "Test KYRO Webhook!" }); toast(r.ok ? "Envoyé !" : r.error); });

  // Remote Servers
  document.getElementById("btn-srv-add").addEventListener("click", async () => { const r = await api("/api/local/servers/add", "POST", { alias: document.getElementById("srv-alias").value.trim(), url: document.getElementById("srv-url").value.trim(), token: document.getElementById("srv-token").value.trim() }); if (r.ok) { loadServers(); toast(t("saved_toast")); } else toast(r.error); });
  document.getElementById("btn-srv-refresh").addEventListener("click", loadServers);
  const srvCmd = async (ep, method = "POST", body = {}) => { if (!window._activeSrvAlias) return; const r = await api("/api/local/servers/proxy", "POST", { alias: window._activeSrvAlias, method, endpoint: ep, body }); toast(r.ok ? "OK" : r.error); inspectServer(window._activeSrvAlias); };
  document.getElementById("srv-btn-start").addEventListener("click", () => srvCmd("/api/server/agent/start"));
  document.getElementById("srv-btn-stop").addEventListener("click", () => srvCmd("/api/server/agent/stop"));
  document.getElementById("srv-btn-restart").addEventListener("click", () => srvCmd("/api/server/agent/restart"));
  document.getElementById("srv-btn-update").addEventListener("click", () => srvCmd("/api/server/agent/update"));
  document.getElementById("srv-btn-pair-pc").addEventListener("click", () => { const c = state.config || {}, n = state.network || {}, ip = (n.tailscale || {}).tailscale_ip || n.lan_ip || "127.0.0.1"; srvCmd("/api/server/pair-pc", "POST", { alias: n.hostname || "my-pc", url: `http://${ip}:${c.bridge_port || 8765}`, token: c.bridge_token || "" }); });

  // Tasks & Files
  document.getElementById("btn-tasks-refresh").addEventListener("click", loadTasksAndUsage);
  document.getElementById("files-target-select").addEventListener("change", () => loadFiles(""));
  document.getElementById("btn-files-up").addEventListener("click", () => { const c = window._filesCurPath || ""; loadFiles(c.includes("/") ? c.slice(0, c.lastIndexOf("/")) : ""); });
  document.getElementById("btn-files-mkdir").addEventListener("click", async () => { const n = prompt("Nom du dossier:"); if (n) { await fileApi("mkdir", { rel_path: window._filesCurPath ? `${window._filesCurPath}/${n}` : n }); loadFiles(window._filesCurPath || ""); } });
  document.getElementById("files-upload-input").addEventListener("change", async (e) => { for (const f of Array.from(e.target.files || [])) { const b64 = await new Promise(res => { const r = new FileReader(); r.onload = () => res(r.result.split(",")[1] || ""); r.readAsDataURL(f); }); await fileApi("upload", { rel_path: window._filesCurPath ? `${window._filesCurPath}/${f.name}` : f.name, data_b64: b64 }); } e.target.value = ""; toast("Importé !"); loadFiles(window._filesCurPath || ""); });

  // Settings
  document.getElementById("btn-save-sys").addEventListener("click", async () => {
    const ips = document.getElementById("set-allowed-ips").value.split(",").map(s => s.trim()).filter(Boolean);
    await api("/api/local/startup", "POST", { enabled: document.getElementById("set-startup").checked, headless: document.getElementById("set-startup-headless").checked });
    await api("/api/local/config", "POST", { bind_mode: document.getElementById("set-bind-mode").value, bridge_port: parseInt(document.getElementById("set-port").value, 10) || 8765, allowed_remote_ips: ips });
    toast(t("saved_toast"));
  });

  applyLang("fr");
  loadOverview();
});
