const I18N = {
  fr: {
    app_subtitle: "Control Center",
    lbl_active_agent: "Agent Actif",
    btn_switch: "Changer",
    pick_title: "Choisir votre Agent KYRO",
    pick_sub: "Sélectionnez si vous souhaitez gérer un agent sur serveur distant ou configurer un agent local sur ce PC.",
    pick_remote_title: "🌐 Agent sur Serveur Distant",
    pick_remote_desc: "Recommandé si votre agent tourne sur un serveur (Tailscale / LAN). Votre PC sert de centre de contrôle et de pont sécurisé.",
    pick_btn_remote: "Connecter le serveur",
    pick_local_title: "💻 Agent Local (Ce PC)",
    pick_local_desc: "Installez et exécutez l'agent IA directement sur cet ordinateur Windows dans un espace isolé.",
    pick_btn_local: "Utiliser / Configurer en local",
    nav_overview: "Vue d'ensemble",
    nav_wizard: "Assistant Setup",
    nav_agent: "Agent & Mises à jour",
    nav_folders: "Dossiers autorisés",
    nav_extensions: "MCP & Skills",
    nav_bridge: "Antenne Réseau",
    nav_servers: "Serveurs Distants",
    nav_tasks: "Tâches & Usage",
    nav_files: "Explorateur Agent",
    nav_settings: "Paramètres",
    pill_bridge: "Antenne",
    btn_refresh: "Actualiser",
    btn_update_cli: "Mettre à jour CLI",
    card_local_agent: "Agent IA Local (X96)",
    btn_start: "Démarrer",
    btn_stop: "Arrêter",
    btn_restart: "Redémarrer",
    card_bridge: "Antenne Réseau (Bridge)",
    btn_configure: "Configurer",
    quotas_title: "Quotas Antigravity en temps réel",
    recent_audit_title: "Activité récente de l'antenne",
    btn_view_all: "Tout voir",
    install_update_title: "Installation & Mises à jour",
    btn_install_agy: "Installer / Réparer CLI",
    btn_check_updates: "Vérifier mises à jour",
    btn_install_update_bot: "Installer / Mettre à jour Agent",
    agent_config_title: "Configuration de l'Agent Local",
    lbl_tg_token: "Token Bot Telegram",
    lbl_agent_name: "Nom de l'agent",
    lbl_admin_id: "ID Utilisateur Admin Telegram",
    lbl_model: "Modèle par défaut",
    lbl_mode: "Mode d'exécution",
    lbl_effort: "Effort de raisonnement",
    lbl_sandbox: "Mode Sandbox CLI",
    btn_save: "Enregistrer",
    folders_title: "Dossiers autorisés pour l'IA",
    folders_desc: "L'agent local (--add-dir) et l'antenne réseau (Bridge) ne peuvent accéder qu'à ces dossiers.",
    btn_add_folder: "+ Ajouter un dossier",
    btn_add: "Ajouter",
    mcp_title: "Serveurs MCP",
    btn_add_mcp: "+ Ajouter MCP",
    skills_title: "Skills installés",
    bridge_conn_title: "Connexion Antenne (Tailscale / LAN)",
    lbl_active: "Actif",
    lbl_ts_endpoint: "Adresse Tailscale (Recommandé)",
    lbl_lan_endpoint: "Adresse Réseau Local (LAN)",
    lbl_pair_token: "Token d'appairage (Bearer)",
    lbl_server_cmd: "Commande à lancer sur votre serveur IA distant :",
    btn_copy: "Copier",
    btn_show: "Voir",
    btn_regen: "Régénérer",
    bridge_perms_title: "Permissions de l'agent distant",
    perm_read: "Lire les fichiers & lister les dossiers",
    perm_read_sub: "Limité aux dossiers autorisés",
    perm_write: "Créer & modifier des fichiers",
    perm_write_sub: "Limité aux dossiers autorisés",
    perm_delete: "Supprimer des fichiers / dossiers",
    perm_delete_sub: "Action sensible — désactivé par défaut",
    perm_exec: "Exécuter des commandes terminal",
    perm_exec_sub: "Dans les dossiers autorisés uniquement",
    lbl_exec_policy: "Politique d'exécution des commandes",
    pol_whitelist: "Liste blanche stricte (Recommandé)",
    pol_blocklist: "Liste noire (Bloquer commandes dangereuses)",
    pol_full: "Accès complet (dans dossiers autorisés)",
    lbl_cmd_list: "Liste blanche / noire (séparée par des virgules)",
    audit_title: "Journal d'audit en direct",
    btn_clear: "Vider",
    sys_settings_title: "Démarrage & Réseau",
    lbl_startup: "Lancer au démarrage de Windows",
    lbl_startup_sub: "Démarre automatiquement avec votre session",
    lbl_startup_headless: "Démarrer en mode Antenne silencieuse",
    lbl_startup_headless_sub: "Sans fenêtre visible au démarrage",
    lbl_bind_mode: "Interface réseau de l'antenne",
    bind_all: "Toutes les interfaces (Tailscale + LAN)",
    bind_ts: "Tailscale uniquement (100.x.y.z)",
    bind_lan: "LAN local uniquement",
    lbl_port: "Port de l'antenne (Redémarrage requis)",
    lbl_allowed_ips: "IPs distantes autorisées (optionnel, séparées par virgule)",
    lbl_ts_ip: "IP Tailscale",
    lbl_lan_ip: "IP LAN",
    lbl_peers: "Appareils sur votre réseau Tailscale :",
    add_mcp_title: "Ajouter un serveur MCP",
    lbl_name: "Nom",
    lbl_type: "Type",
    lbl_cmd_url: "Commande ou URL",
    lbl_args: "Arguments (séparés par espace)",
    btn_cancel: "Annuler",
    status_installed: "Installé",
    status_missing: "Non installé",
    status_running: "En cours",
    status_stopped: "Arrêté",
    status_active: "Actif",
    status_inactive: "Inactif",
    primary_ws: "Workspace Principal",
    set_primary: "Définir principal",
    remove: "Retirer",
    saved_toast: "Enregistré !",
    copied_toast: "Copié dans le presse-papiers",
    wiz_google_title: "Compte Google (Antigravity CLI)",
    wiz_google_desc: "Connectez votre compte Google pour activer Gemini 4, Claude 5.5 et les quotas Antigravity.",
    btn_google_login: "Connexion Google (agy login)",
    btn_google_logout: "Déconnexion",
    wiz_creds_title: "Bot Telegram & Clés API",
    btn_test: "Tester",
    btn_save_creds: "Enregistrer les identifiants",
    wiz_iso_title: "Isolation & Accès au PC",
    btn_finish_wizard: "Terminer le Setup",
    wiz_iso_desc: "Par défaut, l'agent travaille uniquement dans son propre espace isolé sans toucher à vos fichiers PC.",
    lbl_pc_access: "Accès aux dossiers PC choisis",
    lbl_pc_access_sub: "Partager des dossiers spécifiques",
    lbl_exec_ws: "Commandes dans l'espace Agent",
    lbl_exec_ws_sub: "Environnement isolé de l'IA",
    lbl_exec_pc: "Commandes sur le PC (hors espace)",
    lbl_exec_pc_sub: "Uniquement si vous l'autorisez",
    iso_ws_title: "Espace isolé de l'Agent (Bac à sable)",
    iso_ws_desc: "L'agent IA possède son propre répertoire dédié pour ne pas toucher au reste de votre PC.",
    btn_change_ws: "Changer l'espace",
    lbl_auto_rotate: "Rotation automatique sur quota épuisé",
    btn_google_add: "+ Ajouter un compte Google",
    btn_google_capture: "Capturer le compte connecté",
    srv_add_title: "Connecter un Serveur Agent Distant",
    srv_add_desc: "Lancez python kyro_server_api.py sur votre serveur puis ajoutez-le ici.",
    srv_list_title: "Serveurs enregistrés",
    btn_update_srv: "Mettre à jour",
    btn_pair_pc: "Appairer ce PC",
    tasks_sched_title: "Tâches automatiques planifiées",
    tasks_bg_title: "Processus & Tâches de fond",
    usage_models_title: "Consommation par Modèle & Quotas",
    usage_accounts_title: "Quotas par Compte Google",
    btn_refresh_quotas: "Actualiser Quotas",
    wh_title: "Webhook Notifications Telegram (Sans Agent IA)",
    wh_desc: "Permet à vos scripts externes (Python, cron, etc.) d'envoyer des alertes Telegram via ce bot sans consommer de tokens IA.",
    wh_example: "Exemple Python :",
    wh_btn_test: "Envoyer un test Telegram",
    files_title: "Explorateur de Fichiers de l'Agent",
    files_local: "Agent Local (Ce PC)",
    btn_new_folder: "+ Dossier",
    btn_upload_file: "Importer",
  },
  en: {
    app_subtitle: "Control Center",
    lbl_active_agent: "Active Agent",
    btn_switch: "Switch",
    pick_title: "Choose Your KYRO Agent",
    pick_sub: "Select whether to manage an agent on a remote server or set up a local agent on this PC.",
    pick_remote_title: "🌐 Remote Server Agent",
    pick_remote_desc: "Recommended if your agent runs on a server (Tailscale / LAN). This PC acts as your control center and secure bridge.",
    pick_btn_remote: "Connect Server",
    pick_local_title: "💻 Local Agent (This PC)",
    pick_local_desc: "Install and run the AI agent directly on this Windows PC inside an isolated workspace.",
    pick_btn_local: "Use / Setup Local Agent",
    nav_overview: "Overview",
    nav_wizard: "Setup Wizard",
    nav_agent: "Agent & Updates",
    nav_folders: "Allowed Folders",
    nav_extensions: "MCP & Skills",
    nav_bridge: "Network Bridge",
    nav_servers: "Remote Servers",
    nav_tasks: "Tasks & Usage",
    nav_files: "Agent Explorer",
    nav_settings: "Settings",
    pill_bridge: "Bridge",
    btn_refresh: "Refresh",
    btn_update_cli: "Update CLI",
    card_local_agent: "Local AI Agent (X96)",
    btn_start: "Start",
    btn_stop: "Stop",
    btn_restart: "Restart",
    card_bridge: "Network Bridge (Antenna)",
    btn_configure: "Configure",
    quotas_title: "Real-Time Antigravity Quotas",
    recent_audit_title: "Recent Bridge Activity",
    btn_view_all: "View all",
    install_update_title: "Installation & Updates",
    btn_install_agy: "Install / Repair CLI",
    btn_check_updates: "Check for Updates",
    btn_install_update_bot: "Install / Update Agent",
    agent_config_title: "Local Agent Configuration",
    lbl_tg_token: "Telegram Bot Token",
    lbl_agent_name: "Agent Name",
    lbl_admin_id: "Admin Telegram User ID",
    lbl_model: "Default Model",
    lbl_mode: "Execution Mode",
    lbl_effort: "Reasoning Effort",
    lbl_sandbox: "CLI Sandbox Mode",
    btn_save: "Save",
    folders_title: "AI Allowed Folders",
    folders_desc: "Both the local agent (--add-dir) and the remote Bridge can only access these folders.",
    btn_add_folder: "+ Add Folder",
    btn_add: "Add",
    mcp_title: "MCP Servers",
    btn_add_mcp: "+ Add MCP",
    skills_title: "Installed Skills",
    bridge_conn_title: "Bridge Connection (Tailscale / LAN)",
    lbl_active: "Enabled",
    lbl_ts_endpoint: "Tailscale Endpoint (Recommended)",
    lbl_lan_endpoint: "Local Network Endpoint (LAN)",
    lbl_pair_token: "Pairing Token (Bearer)",
    lbl_server_cmd: "Command to run on your remote AI server:",
    btn_copy: "Copy",
    btn_show: "Show",
    btn_regen: "Regenerate",
    bridge_perms_title: "Remote Agent Permissions",
    perm_read: "Read files & list directories",
    perm_read_sub: "Restricted to allowed folders",
    perm_write: "Create & edit files",
    perm_write_sub: "Restricted to allowed folders",
    perm_delete: "Delete files / folders",
    perm_delete_sub: "Sensitive action — disabled by default",
    perm_exec: "Execute terminal commands",
    perm_exec_sub: "Inside allowed folders only",
    lbl_exec_policy: "Command Execution Policy",
    pol_whitelist: "Strict Whitelist (Recommended)",
    pol_blocklist: "Blocklist (Block dangerous commands)",
    pol_full: "Full Access (within allowed folders)",
    lbl_cmd_list: "Whitelist / Blocklist (comma-separated)",
    audit_title: "Live Audit Log",
    btn_clear: "Clear",
    sys_settings_title: "Startup & Network",
    lbl_startup: "Launch on Windows Startup",
    lbl_startup_sub: "Automatically starts when you sign in",
    lbl_startup_headless: "Start in Silent Bridge Mode",
    lbl_startup_headless_sub: "Runs in background without a window",
    lbl_bind_mode: "Bridge Network Interface",
    bind_all: "All Interfaces (Tailscale + LAN)",
    bind_ts: "Tailscale Only (100.x.y.z)",
    bind_lan: "Local LAN Only",
    lbl_port: "Bridge Port (Restart required)",
    lbl_allowed_ips: "Allowed Remote IPs (optional, comma-separated)",
    lbl_ts_ip: "Tailscale IP",
    lbl_lan_ip: "LAN IP",
    lbl_peers: "Devices on your Tailscale network:",
    add_mcp_title: "Add MCP Server",
    lbl_name: "Name",
    lbl_type: "Type",
    lbl_cmd_url: "Command or URL",
    lbl_args: "Arguments (space-separated)",
    btn_cancel: "Cancel",
    status_installed: "Installed",
    status_missing: "Not installed",
    status_running: "Running",
    status_stopped: "Stopped",
    status_active: "Active",
    status_inactive: "Inactive",
    primary_ws: "Primary Workspace",
    set_primary: "Set Primary",
    remove: "Remove",
    saved_toast: "Saved!",
    copied_toast: "Copied to clipboard",
    wiz_google_title: "Google Account (Antigravity CLI)",
    wiz_google_desc: "Sign in with your Google account to unlock Gemini 4, Claude 5.5, and Antigravity quotas.",
    btn_google_login: "Sign in with Google (agy login)",
    btn_google_logout: "Sign out",
    wiz_creds_title: "Telegram Bot & API Keys",
    btn_test: "Test",
    btn_save_creds: "Save Credentials",
    wiz_iso_title: "Isolation & PC Access",
    btn_finish_wizard: "Finish Setup",
    wiz_iso_desc: "By default, the agent works only inside its own isolated workspace without touching your PC files.",
    lbl_pc_access: "Access selected PC folders",
    lbl_pc_access_sub: "Share specific folders only",
    lbl_exec_ws: "Commands in Agent Space",
    lbl_exec_ws_sub: "Isolated AI environment",
    lbl_exec_pc: "Commands on PC (outside space)",
    lbl_exec_pc_sub: "Only if explicitly authorized",
    iso_ws_title: "Agent Isolated Space (Sandbox)",
    iso_ws_desc: "The AI agent has its own dedicated directory so it does not touch the rest of your PC.",
    btn_change_ws: "Change space",
    lbl_auto_rotate: "Auto-rotate on quota exhausted",
    btn_google_add: "+ Add Google Account",
    btn_google_capture: "Capture Signed-In Account",
    srv_add_title: "Connect Remote Agent Server",
    srv_add_desc: "Run python kyro_server_api.py on your server then add it here.",
    srv_list_title: "Saved Servers",
    btn_update_srv: "Update",
    btn_pair_pc: "Pair This PC",
    tasks_sched_title: "Scheduled Automatic Tasks",
    tasks_bg_title: "Background Processes",
    usage_models_title: "Per-Model Usage & Quotas",
    usage_accounts_title: "Quotas per Google Account",
    btn_refresh_quotas: "Refresh Quotas",
    wh_title: "Telegram Notification Webhook (No AI Agent)",
    wh_desc: "Allows external scripts (Python, cron, etc.) to send Telegram alerts through this bot without using AI tokens.",
    wh_example: "Python Example:",
    wh_btn_test: "Send Test Telegram",
    files_title: "Agent File Explorer",
    files_local: "Local Agent (This PC)",
    btn_new_folder: "+ Folder",
    btn_upload_file: "Import / Upload",
  }
};

let currentLang = "fr";
let state = {};
let skillsCache = [];

function t(key) {
  return (I18N[currentLang] && I18N[currentLang][key]) || key;
}

function applyLang(lang) {
  currentLang = lang === "en" ? "en" : "fr";
  document.querySelectorAll(".lang-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.lang === currentLang);
  });
  document.querySelectorAll("[data-i18n]").forEach(el => {
    el.textContent = t(el.dataset.i18n);
  });
  const activeNav = document.querySelector(".nav-item.active");
  if (activeNav) {
    document.getElementById("page-title").textContent = t(`nav_${activeNav.dataset.tab}`);
  }
}

let _lastToast = { msg: "", ts: 0 };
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
  if (tab === "extensions") {
    loadMcp();
    loadSkills();
  } else if (tab === "bridge") {
    loadAudit();
  } else if (tab === "servers") {
    loadServers();
  } else if (tab === "tasks") {
    loadTasksAndUsage();
  } else if (tab === "files") {
    loadFileExplorerTargets();
    loadFiles("");
  }
}

window.switchTab = switchTab;

window.copyText = (elId) => {
  const txt = document.getElementById(elId).textContent;
  navigator.clipboard.writeText(txt);
  toast(t("copied_toast"));
};

async function loadOverview() {
  const data = await api("/api/local/overview");
  state = data;
  const cfg = data.config || {};
  if (cfg.language && cfg.language !== currentLang) {
    applyLang(cfg.language);
  }

  const agy = data.agy || {};
  const agent = data.agent || {};
  const net = data.network || {};
  const ts = net.tailscale || {};
  const target = data.active_target || "";

  // Show Target Picker if no mode chosen yet
  const pickerModal = document.getElementById("target-picker-modal");
  if (!target) {
    renderPickerServers(cfg.remote_servers || []);
    pickerModal.classList.remove("hidden");
    document.getElementById("btn-close-picker").classList.add("hidden");
  } else {
    pickerModal.classList.add("hidden");
  }

  const targetLabel = target.startsWith("remote:") ? `🌐 ${target.slice(7)}` : (target === "local" ? "💻 Local PC" : "Non sélectionné");
  document.getElementById("sidebar-active-target").textContent = targetLabel;

  document.getElementById("host-summary").textContent = `${net.hostname || "PC"} • LAN: ${net.lan_ip || "—"} • Tailscale: ${ts.tailscale_ip || "—"}`;

  // Pills
  document.getElementById("pill-bridge").classList.toggle("online", !!cfg.bridge_enabled);
  document.getElementById("pill-ts").classList.toggle("online", !!ts.running);

  // Overview cards
  const agyBadge = document.getElementById("ov-agy-badge");
  agyBadge.textContent = agy.installed ? t("status_installed") : t("status_missing");
  agyBadge.className = `badge ${agy.installed ? "ok" : "err"}`;
  document.getElementById("ov-agy-ver").textContent = agy.installed ? `v${agy.version}` : "—";
  document.getElementById("ov-agy-path").textContent = agy.path || "agy not found";
  document.getElementById("ag-cli-ver").textContent = agy.installed ? `v${agy.version}` : t("status_missing");

  const agBadge = document.getElementById("ov-agent-badge");
  agBadge.textContent = agent.running ? t("status_running") : t("status_stopped");
  agBadge.className = `badge ${agent.running ? "ok" : "warn"}`;
  document.getElementById("ov-agent-ver").textContent = `v${agent.bot_version || "?"}`;
  document.getElementById("ov-agent-model").textContent = `Model: ${agent.model || "auto"} • Mode: ${agent.mode || "auto-approve"}`;
  document.getElementById("ag-bot-ver").textContent = `v${agent.bot_version || "?"}`;

  const brBadge = document.getElementById("ov-bridge-badge");
  brBadge.textContent = cfg.bridge_enabled ? t("status_active") : t("status_inactive");
  brBadge.className = `badge ${cfg.bridge_enabled ? "ok" : "err"}`;
  document.getElementById("ov-ts-ip").textContent = ts.tailscale_ip ? `${ts.tailscale_ip}:${cfg.bridge_port}` : `LAN:${cfg.bridge_port}`;
  document.getElementById("ov-lan-ip").textContent = `LAN: ${net.lan_ip}:${cfg.bridge_port}`;

  // Quotas
  const qList = document.getElementById("quotas-list");
  qList.innerHTML = "";
  (agy.usage || []).forEach(u => {
    const pct = parseInt(u.remaining, 10) || 0;
    qList.innerHTML += `
      <div class="quota-item">
        <div class="info-row"><strong>${u.group}</strong><span class="badge ok">${u.remaining}</span></div>
        <div class="muted small mt-12">${u.bucket}</div>
        <div class="progress-bar"><div class="progress-fill" style="width:${pct}%"></div></div>
      </div>`;
  });

  // Agent form & Wizard state
  document.getElementById("cfg-agent-name").value = agent.agent_name || "KYRO";
  document.getElementById("cfg-admin-id").value = agent.allowed_user_id || "";
  document.getElementById("wiz-admin-id").value = agent.allowed_user_id || "";
  const gBadge = document.getElementById("wiz-google-badge");
  gBadge.textContent = agy.logged_in ? "Connecté / Signed In" : "Non connecté / Signed Out";
  gBadge.className = `badge ${agy.logged_in ? "ok" : "warn"}`;

  const tgBadge = document.getElementById("wiz-tg-badge");
  tgBadge.textContent = agent.has_telegram_token ? (agent.telegram_token_masked || "Configured") : "Missing";
  tgBadge.className = `badge ${agent.has_telegram_token ? "ok" : "warn"}`;

  document.getElementById("cfg-model").value = agent.model || "auto";
  document.getElementById("cfg-mode").value = agent.mode || "auto-approve";
  document.getElementById("cfg-effort").value = agent.effort || "auto";
  document.getElementById("cfg-sandbox").checked = !!agent.sandbox;

  // Google Pool
  renderGooglePool(data.google_pool || {});

  // Auto-open Setup Wizard only if local mode is selected and setup isn't completed
  if (target === "local" && cfg.setup_completed === false && !window._wizardAutoOpened) {
    window._wizardAutoOpened = true;
    switchTab("wizard");
  }

  // If remote mode is active, populate Overview with Remote Server info!
  if (target.startsWith("remote:")) {
    const alias = target.slice(7);
    loadRemoteOverviewOverlay(alias);
  }

  // Setup Wizard, Google Pool & Isolation handlers
  document.getElementById("btn-google-add").addEventListener("click", async () => {
    const res = await api("/api/local/google/add-login", "POST", {});
    toast(res.ok ? "Connexion Google ouverte. Cliquez sur 'Capturer' après connexion." : (res.error || "Error"));
  });
  document.getElementById("btn-google-capture").addEventListener("click", async () => {
    const res = await api("/api/local/google/capture", "POST", {});
    if (res.ok) {
      toast(`Compte capturé : ${res.email}`);
      loadOverview();
    } else {
      toast(res.error || "Aucun compte connecté détecté.");
    }
  });
  document.getElementById("google-auto-rotate").addEventListener("change", async (e) => {
    await api("/api/local/google/auto-rotate", "POST", { enabled: e.target.checked });
    toast(t("saved_toast"));
  });
  document.getElementById("btn-test-tg").addEventListener("click", async () => {
    const tok = document.getElementById("wiz-tg-token").value.trim();
    const res = await api("/api/local/telegram/test", "POST", { token: tok });
    toast(res.ok ? `OK: @${res.username} (${res.first_name})` : `Error: ${res.error}`);
  });
  document.getElementById("btn-save-wiz-creds").addEventListener("click", async () => {
    await api("/api/local/agent/config", "POST", {
      telegram_bot_token: document.getElementById("wiz-tg-token").value.trim() || undefined,
      allowed_user_id: document.getElementById("wiz-admin-id").value.trim(),
      gemini_api_key: document.getElementById("wiz-gemini-key").value.trim() || undefined,
      openrouter_api_key: document.getElementById("wiz-openrouter-key").value.trim() || undefined,
      github_token: document.getElementById("wiz-github-key").value.trim() || undefined,
    });
    toast(t("saved_toast"));
    loadOverview();
  });

  const syncIsolation = async (pcAcc, exWs, exPc) => {
    const res = await api("/api/local/isolation", "POST", {
      pc_access_enabled: pcAcc,
      allow_exec_workspace: exWs,
      allow_exec_pc: exPc,
    });
    renderFolders(res);
    toast(t("saved_toast"));
  };
  ["iso-pc-access", "iso-exec-ws", "iso-exec-pc"].forEach(id => {
    document.getElementById(id).addEventListener("change", () => syncIsolation(
      document.getElementById("iso-pc-access").checked,
      document.getElementById("iso-exec-ws").checked,
      document.getElementById("iso-exec-pc").checked
    ));
  });
  ["wiz-pc-access", "wiz-exec-ws", "wiz-exec-pc"].forEach(id => {
    document.getElementById(id).addEventListener("change", () => syncIsolation(
      document.getElementById("wiz-pc-access").checked,
      document.getElementById("wiz-exec-ws").checked,
      document.getElementById("wiz-exec-pc").checked
    ));
  });
  document.getElementById("btn-pick-agent-ws").addEventListener("click", async () => {
    if (window.pywebview && window.pywebview.api && window.pywebview.api.pick_folder) {
      const picked = await window.pywebview.api.pick_folder();
      if (picked) {
        const res = await api("/api/local/isolation", "POST", { agent_workspace: picked });
        renderFolders(res);
        toast(t("saved_toast"));
      }
    }
  });
  document.getElementById("btn-finish-wizard").addEventListener("click", async () => {
    await api("/api/local/config", "POST", { setup_completed: true });
    toast(t("saved_toast"));
    switchTab("overview");
    loadOverview();
  });

  // Folders
  renderFolders(data.folders || {});

  // Bridge
  document.getElementById("br-enabled").checked = !!cfg.bridge_enabled;
  const port = cfg.bridge_port || 8765;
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

  // Webhook state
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

  const peersEl = document.getElementById("ts-peers-list");
  peersEl.innerHTML = "";
  (ts.peers || []).forEach(p => {
    peersEl.innerHTML += `
      <div class="list-item">
        <div class="list-item-main">
          <div class="list-item-title">${p.name} <span class="badge ${p.online ? "ok" : ""}">${p.os}</span></div>
          <div class="list-item-sub">${p.ip} • ${p.dns}</div>
        </div>
        <span class="badge ${p.online ? "ok" : ""}">${p.online ? "Online" : "Offline"}</span>
      </div>`;
  });

  renderAudit(data.audit_log || [], "ov-audit-preview", 5);
  renderAudit(data.audit_log || [], "audit-table", 80);
}

function updateCmdListInput() {
  const cfg = state.config || {};
  const pol = document.getElementById("perm-exec-policy").value;
  const list = pol === "whitelist" ? (cfg.exec_whitelist || []) : (cfg.exec_blocklist || []);
  document.getElementById("perm-cmd-list").value = list.join(", ");
}

function renderFolders(foldersState) {
  const el = document.getElementById("folders-list");
  const agentWs = foldersState.agent_workspace || foldersState.primary_workspace || "";
  const pcFolders = foldersState.pc_folders || [];

  document.getElementById("iso-agent-ws").textContent = agentWs;
  document.getElementById("iso-pc-access").checked = !!foldersState.pc_access_enabled;
  document.getElementById("wiz-pc-access").checked = !!foldersState.pc_access_enabled;
  document.getElementById("iso-exec-ws").checked = foldersState.allow_exec_workspace !== false;
  document.getElementById("wiz-exec-ws").checked = foldersState.allow_exec_workspace !== false;
  document.getElementById("iso-exec-pc").checked = !!foldersState.allow_exec_pc;
  document.getElementById("wiz-exec-pc").checked = !!foldersState.allow_exec_pc;

  el.innerHTML = "";
  if (!pcFolders.length) {
    el.innerHTML = `<div class="muted small">Aucun dossier PC partagé — l'agent reste 100% isolé dans son espace.</div>`;
    return;
  }
  pcFolders.forEach(f => {
    el.innerHTML += `
      <div class="list-item">
        <div class="list-item-main">
          <div class="list-item-title">${f}</div>
        </div>
        <div class="row gap-8">
          <button class="btn btn-danger btn-xs" onclick="removeFolder('${f.replace(/\\/g, "\\\\")}')">${t("remove")}</button>
        </div>
      </div>`;
  });
}

window.setPrimaryFolder = async (p) => {
  const res = await api("/api/local/folders/primary", "POST", { path: p });
  renderFolders(res);
  toast(t("saved_toast"));
};

window.removeFolder = async (p) => {
  const res = await api("/api/local/folders/remove", "POST", { path: p });
  renderFolders(res);
  toast(t("saved_toast"));
};

async function loadMcp() {
  const res = await api("/api/local/mcp");
  const el = document.getElementById("mcp-list");
  el.innerHTML = "";
  (res.servers || []).forEach(s => {
    el.innerHTML += `
      <div class="list-item">
        <div class="list-item-main">
          <div class="list-item-title">${s.name} <span class="badge">${s.type}</span></div>
          <div class="list-item-sub">${s.target || ""}</div>
        </div>
        <input type="checkbox" class="toggle" ${s.enabled ? "checked" : ""} onchange="toggleMcp('${s.name}', this.checked)" />
        <button class="btn btn-danger btn-xs" onclick="removeMcp('${s.name}')">×</button>
      </div>`;
  });
}

window.toggleMcp = async (name, enable) => {
  await api("/api/local/mcp/toggle", "POST", { name, enable });
  toast(`${name}: ${enable ? "ON" : "OFF"}`);
};

window.removeMcp = async (name) => {
  await api("/api/local/mcp/remove", "POST", { name });
  loadMcp();
};

async function loadSkills() {
  const res = await api("/api/local/skills");
  skillsCache = res.skills || [];
  renderSkills();
}

function renderSkills() {
  const q = (document.getElementById("skills-search").value || "").toLowerCase();
  const el = document.getElementById("skills-list");
  el.innerHTML = "";
  skillsCache
    .filter(s => !q || s.name.toLowerCase().includes(q) || (s.description || "").toLowerCase().includes(q))
    .forEach(s => {
      el.innerHTML += `
        <div class="list-item">
          <div class="list-item-main">
            <div class="list-item-title">${s.name} <span class="badge">${s.scope}</span></div>
            <div class="list-item-sub">${s.description || s.folder}</div>
          </div>
          <input type="checkbox" class="toggle" ${s.enabled ? "checked" : ""} onchange="toggleSkill('${s.path.replace(/\\/g, "\\\\")}', this.checked)" />
        </div>`;
    });
}

window.toggleSkill = async (path, enable) => {
  await api("/api/local/skills/toggle", "POST", { path, enable });
  loadSkills();
};

async function loadAudit() {
  const res = await api("/api/local/audit");
  renderAudit(res.audit_log || [], "audit-table", 100);
}

function renderAudit(rows, targetId, limit) {
  const el = document.getElementById(targetId);
  if (!rows.length) {
    el.innerHTML = `<div class="muted small">—</div>`;
    return;
  }
  el.innerHTML = rows.slice(0, limit).map(r => `
    <div class="audit-row">
      <span class="muted">${r.ts}</span>
      <span>${r.client_ip}</span>
      <strong>${r.action}</strong>
      <span class="muted" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${r.target}</span>
      <span class="badge ${r.status === "ALLOWED" ? "ok" : "err"}">${r.status}</span>
    </div>`).join("");
}

// Event Listeners
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".nav-item").forEach(btn => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.querySelectorAll(".lang-btn").forEach(btn => {
    btn.addEventListener("click", async () => {
      applyLang(btn.dataset.lang);
      await api("/api/local/config", "POST", { language: currentLang });
    });
  });

  document.getElementById("btn-switch-target").addEventListener("click", () => {
    renderPickerServers((state.config || {}).remote_servers || []);
    document.getElementById("btn-close-picker").classList.remove("hidden");
    document.getElementById("target-picker-modal").classList.remove("hidden");
  });
  document.getElementById("btn-close-picker").addEventListener("click", () => {
    document.getElementById("target-picker-modal").classList.add("hidden");
  });
  document.getElementById("btn-pick-use-local").addEventListener("click", async () => {
    await api("/api/local/config", "POST", { active_target: "local" });
    document.getElementById("target-picker-modal").classList.add("hidden");
    loadOverview();
  });
  document.getElementById("btn-pick-connect-remote").addEventListener("click", async () => {
    const alias = document.getElementById("pick-srv-alias").value.trim();
    const url = document.getElementById("pick-srv-url").value.trim();
    const token = document.getElementById("pick-srv-token").value.trim();
    if (!alias || !url || !token) return toast("Remplissez Alias, URL et Token.");
    await api("/api/local/servers/add", "POST", { alias, url, token });
    await api("/api/local/config", "POST", { active_target: `remote:${alias}`, setup_completed: true });
    document.getElementById("target-picker-modal").classList.add("hidden");
    loadOverview();
  });

  document.getElementById("btn-refresh").addEventListener("click", () => loadOverview());

  // AGY / Agent updates
  const runConsoleTask = async (url) => {
    const box = document.getElementById("update-console");
    box.classList.remove("hidden");
    box.textContent = "Running...";
    const res = await api(url, "POST", {});
    box.textContent = res.output || JSON.stringify(res, null, 2);
    loadOverview();
  };

  document.getElementById("ov-btn-agy-update").addEventListener("click", () => { switchTab("agent"); runConsoleTask("/api/local/agy/update"); });
  document.getElementById("btn-install-agy").addEventListener("click", () => runConsoleTask("/api/local/agy/install"));
  document.getElementById("btn-update-agy").addEventListener("click", () => runConsoleTask("/api/local/agy/update"));
  document.getElementById("btn-update-bot").addEventListener("click", () => runConsoleTask("/api/local/agent/install-update"));
  document.getElementById("btn-check-bot-upd").addEventListener("click", async () => {
    const box = document.getElementById("update-console");
    box.classList.remove("hidden");
    const res = await api("/api/local/agent/check-updates");
    box.textContent = JSON.stringify(res, null, 2);
  });

  // Start / Stop / Restart Agent
  const agentAction = async (ep) => { await api(ep, "POST", {}); setTimeout(loadOverview, 500); };
  document.getElementById("ov-btn-agent-start").addEventListener("click", () => agentAction("/api/local/agent/start"));
  document.getElementById("ov-btn-agent-stop").addEventListener("click", () => agentAction("/api/local/agent/stop"));
  document.getElementById("ag-btn-start").addEventListener("click", () => agentAction("/api/local/agent/start"));
  document.getElementById("ag-btn-stop").addEventListener("click", () => agentAction("/api/local/agent/stop"));
  document.getElementById("ag-btn-restart").addEventListener("click", () => agentAction("/api/local/agent/restart"));

  document.getElementById("agent-config-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      agent_name: document.getElementById("cfg-agent-name").value.trim() || "KYRO",
      telegram_bot_token: document.getElementById("cfg-tg-token").value.trim() || undefined,
      allowed_user_id: document.getElementById("cfg-admin-id").value.trim(),
      model: document.getElementById("cfg-model").value,
      mode: document.getElementById("cfg-mode").value,
      effort: document.getElementById("cfg-effort").value,
      sandbox: document.getElementById("cfg-sandbox").checked,
    };
    await api("/api/local/agent/config", "POST", payload);
    toast(t("saved_toast"));
    loadOverview();
  });

  // Setup Wizard, Google Pool & Isolation handlers
  document.getElementById("btn-google-add").addEventListener("click", async () => {
    const res = await api("/api/local/google/add-login", "POST", {});
    toast(res.ok ? "Connexion Google ouverte. Cliquez sur 'Capturer' après connexion." : (res.error || "Error"));
  });
  document.getElementById("btn-google-capture").addEventListener("click", async () => {
    const res = await api("/api/local/google/capture", "POST", {});
    if (res.ok) {
      toast(`Compte capturé : ${res.email}`);
      loadOverview();
    } else {
      toast(res.error || "Aucun compte connecté détecté.");
    }
  });
  document.getElementById("google-auto-rotate").addEventListener("change", async (e) => {
    await api("/api/local/google/auto-rotate", "POST", { enabled: e.target.checked });
    toast(t("saved_toast"));
  });
  document.getElementById("btn-test-tg").addEventListener("click", async () => {
    const tok = document.getElementById("wiz-tg-token").value.trim();
    const res = await api("/api/local/telegram/test", "POST", { token: tok });
    toast(res.ok ? `OK: @${res.username} (${res.first_name})` : `Error: ${res.error}`);
  });
  document.getElementById("btn-save-wiz-creds").addEventListener("click", async () => {
    await api("/api/local/agent/config", "POST", {
      telegram_bot_token: document.getElementById("wiz-tg-token").value.trim() || undefined,
      allowed_user_id: document.getElementById("wiz-admin-id").value.trim(),
      gemini_api_key: document.getElementById("wiz-gemini-key").value.trim() || undefined,
      openrouter_api_key: document.getElementById("wiz-openrouter-key").value.trim() || undefined,
      github_token: document.getElementById("wiz-github-key").value.trim() || undefined,
    });
    toast(t("saved_toast"));
    loadOverview();
  });

  const syncIsolation = async (pcAcc, exWs, exPc) => {
    const res = await api("/api/local/isolation", "POST", {
      pc_access_enabled: pcAcc,
      allow_exec_workspace: exWs,
      allow_exec_pc: exPc,
    });
    renderFolders(res);
    toast(t("saved_toast"));
  };
  ["iso-pc-access", "iso-exec-ws", "iso-exec-pc"].forEach(id => {
    document.getElementById(id).addEventListener("change", () => syncIsolation(
      document.getElementById("iso-pc-access").checked,
      document.getElementById("iso-exec-ws").checked,
      document.getElementById("iso-exec-pc").checked
    ));
  });
  ["wiz-pc-access", "wiz-exec-ws", "wiz-exec-pc"].forEach(id => {
    document.getElementById(id).addEventListener("change", () => syncIsolation(
      document.getElementById("wiz-pc-access").checked,
      document.getElementById("wiz-exec-ws").checked,
      document.getElementById("wiz-exec-pc").checked
    ));
  });
  document.getElementById("btn-pick-agent-ws").addEventListener("click", async () => {
    if (window.pywebview && window.pywebview.api && window.pywebview.api.pick_folder) {
      const picked = await window.pywebview.api.pick_folder();
      if (picked) {
        const res = await api("/api/local/isolation", "POST", { agent_workspace: picked });
        renderFolders(res);
        toast(t("saved_toast"));
      }
    }
  });
  document.getElementById("btn-finish-wizard").addEventListener("click", async () => {
    await api("/api/local/config", "POST", { setup_completed: true });
    toast(t("saved_toast"));
    switchTab("overview");
    loadOverview();
  });

  // Folders
  document.getElementById("btn-pick-folder").addEventListener("click", async () => {
    if (window.pywebview && window.pywebview.api && window.pywebview.api.pick_folder) {
      const picked = await window.pywebview.api.pick_folder();
      if (picked) {
        const res = await api("/api/local/folders/add", "POST", { path: picked });
        renderFolders(res);
        toast(t("saved_toast"));
      }
    }
  });
  document.getElementById("btn-add-folder-manual").addEventListener("click", async () => {
    const val = document.getElementById("manual-folder-input").value.trim();
    if (!val) return;
    const res = await api("/api/local/folders/add", "POST", { path: val });
    if (res.ok) {
      document.getElementById("manual-folder-input").value = "";
      renderFolders(res);
      toast(t("saved_toast"));
    } else {
      toast(res.error || "Error");
    }
  });

  // Skills search
  document.getElementById("skills-search").addEventListener("input", renderSkills);

  // MCP Modal
  document.getElementById("btn-open-mcp-modal").addEventListener("click", () => document.getElementById("mcp-modal").classList.remove("hidden"));
  document.getElementById("btn-close-mcp-modal").addEventListener("click", () => document.getElementById("mcp-modal").classList.add("hidden"));
  document.getElementById("mcp-add-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const argsRaw = document.getElementById("mcp-new-args").value.trim();
    await api("/api/local/mcp/add", "POST", {
      name: document.getElementById("mcp-new-name").value.trim(),
      srv_type: document.getElementById("mcp-new-type").value,
      command_or_url: document.getElementById("mcp-new-target").value.trim(),
      args: argsRaw ? argsRaw.split(/\s+/) : [],
    });
    document.getElementById("mcp-modal").classList.add("hidden");
    loadMcp();
    toast(t("saved_toast"));
  });

  // Bridge controls
  document.getElementById("br-enabled").addEventListener("change", async (e) => {
    await api("/api/local/config", "POST", { bridge_enabled: e.target.checked });
    loadOverview();
  });
  document.getElementById("btn-toggle-token").addEventListener("click", () => {
    document.getElementById("br-token").classList.toggle("revealed");
  });
  document.getElementById("btn-copy-token").addEventListener("click", () => copyText("br-token"));
  document.getElementById("btn-copy-pair-cmd").addEventListener("click", () => copyText("br-pair-cmd"));
  document.getElementById("btn-regen-token").addEventListener("click", async () => {
    await api("/api/local/token/regenerate", "POST", {});
    loadOverview();
    toast(t("saved_toast"));
  });
  document.getElementById("perm-exec-policy").addEventListener("change", updateCmdListInput);
  document.getElementById("btn-save-perms").addEventListener("click", async () => {
    const pol = document.getElementById("perm-exec-policy").value;
    const cmds = document.getElementById("perm-cmd-list").value.split(",").map(s => s.trim()).filter(Boolean);
    const payload = {
      allow_read: document.getElementById("perm-read").checked,
      allow_write: document.getElementById("perm-write").checked,
      allow_delete: document.getElementById("perm-delete").checked,
      allow_exec: document.getElementById("perm-exec").checked,
      exec_policy: pol,
    };
    if (pol === "whitelist") payload.exec_whitelist = cmds;
    else if (pol === "blocklist") payload.exec_blocklist = cmds;
    await api("/api/local/config", "POST", payload);
    toast(t("saved_toast"));
    loadOverview();
  });
  document.getElementById("btn-clear-audit").addEventListener("click", async () => {
    await api("/api/local/audit/clear", "POST", {});
    loadAudit();
  });

  // System Settings
  document.getElementById("btn-save-sys").addEventListener("click", async () => {
    const ips = document.getElementById("set-allowed-ips").value.split(",").map(s => s.trim()).filter(Boolean);
    await api("/api/local/startup", "POST", {
      enabled: document.getElementById("set-startup").checked,
      headless: document.getElementById("set-startup-headless").checked,
    });
    await api("/api/local/config", "POST", {
      bind_mode: document.getElementById("set-bind-mode").value,
      bridge_port: parseInt(document.getElementById("set-port").value, 10) || 8765,
      allowed_remote_ips: ips,
    });
    toast(t("saved_toast"));
    loadOverview();
  });

  // Remote Servers listeners
  document.getElementById("btn-srv-add").addEventListener("click", async () => {
    const alias = document.getElementById("srv-alias").value.trim();
    const url = document.getElementById("srv-url").value.trim();
    const token = document.getElementById("srv-token").value.trim();
    const res = await api("/api/local/servers/add", "POST", { alias, url, token });
    if (res.ok) {
      document.getElementById("srv-alias").value = "";
      document.getElementById("srv-url").value = "";
      document.getElementById("srv-token").value = "";
      loadServers();
      toast(t("saved_toast"));
    } else {
      toast(res.error || "Error");
    }
  });
  document.getElementById("btn-srv-refresh").addEventListener("click", loadServers);

  const srvCmd = async (ep, method = "POST", body = {}) => {
    if (!window._activeSrvAlias) return;
    const res = await api("/api/local/servers/proxy", "POST", {
      alias: window._activeSrvAlias,
      method,
      endpoint: ep,
      body,
    });
    toast(res.ok ? "OK" : (res.error || "Error"));
    inspectServer(window._activeSrvAlias);
  };
  document.getElementById("srv-btn-start").addEventListener("click", () => srvCmd("/api/server/agent/start"));
  document.getElementById("srv-btn-stop").addEventListener("click", () => srvCmd("/api/server/agent/stop"));
  document.getElementById("srv-btn-restart").addEventListener("click", () => srvCmd("/api/server/agent/restart"));
  document.getElementById("srv-btn-update").addEventListener("click", () => srvCmd("/api/server/agent/update"));
  document.getElementById("srv-btn-pair-pc").addEventListener("click", () => {
    const cfg = state.config || {};
    const net = state.network || {};
    const tsIp = (net.tailscale || {}).tailscale_ip || net.lan_ip || "127.0.0.1";
    const port = cfg.bridge_port || 8765;
    srvCmd("/api/server/pair-pc", "POST", {
      alias: net.hostname || "my-pc",
      url: `http://${tsIp}:${port}`,
      token: cfg.bridge_token || "",
    });
  });

  document.getElementById("btn-tasks-refresh").addEventListener("click", loadTasksAndUsage);
  document.getElementById("btn-google-refresh-q").addEventListener("click", refreshAllGoogleQuotas);
  document.getElementById("btn-tasks-refresh-q").addEventListener("click", refreshAllGoogleQuotas);

  // Webhook listeners
  document.getElementById("wh-enabled").addEventListener("change", async (e) => {
    await api("/api/local/config", "POST", { webhook_enabled: e.target.checked });
    toast(t("saved_toast"));
  });
  document.getElementById("btn-wh-toggle").addEventListener("click", () => {
    document.getElementById("wh-token").classList.toggle("revealed");
  });
  document.getElementById("btn-wh-regen").addEventListener("click", async () => {
    await api("/api/local/webhook/regenerate", "POST", {});
    loadOverview();
    toast(t("saved_toast"));
  });
  document.getElementById("btn-wh-test").addEventListener("click", async () => {
    const res = await api("/api/local/webhook/test", "POST", { message: "Test notification depuis KYRO Control !" });
    toast(res.ok ? "Notification Telegram envoyée !" : (res.error || "Erreur"));
  });

  // File Explorer listeners
  document.getElementById("files-target-select").addEventListener("change", () => loadFiles(""));
  document.getElementById("btn-files-up").addEventListener("click", () => {
    const cur = window._filesCurPath || "";
    const parent = cur.includes("/") ? cur.slice(0, cur.lastIndexOf("/")) : "";
    loadFiles(parent);
  });
  document.getElementById("btn-files-mkdir").addEventListener("click", async () => {
    const name = prompt("Nom du dossier / Folder name:");
    if (!name) return;
    const rel = window._filesCurPath ? `${window._filesCurPath}/${name}` : name;
    await fileApi("mkdir", { rel_path: rel });
    loadFiles(window._filesCurPath || "");
  });
  document.getElementById("files-upload-input").addEventListener("change", async (e) => {
    const files = Array.from(e.target.files || []);
    for (const f of files) {
      const b64 = await new Promise((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1] || "");
        reader.readAsDataURL(f);
      });
      const rel = window._filesCurPath ? `${window._filesCurPath}/${f.name}` : f.name;
      await fileApi("upload", { rel_path: rel, data_b64: b64 });
    }
    e.target.value = "";
    toast("Importé !");
    loadFiles(window._filesCurPath || "");
  });

  applyLang("fr");
  loadOverview();
  setInterval(() => {
    if (document.getElementById("tab-bridge").classList.contains("active")) loadAudit();
  }, 5000);
});

function renderGooglePool(pool) {
  const el = document.getElementById("google-pool-list");
  if (!el) return;
  document.getElementById("google-auto-rotate").checked = pool.auto_rotate !== false;
  const accounts = pool.accounts || [];
  el.innerHTML = "";
  if (!accounts.length) {
    el.innerHTML = `<div class="muted small">Aucun compte Google capturé.</div>`;
    return;
  }
  accounts.forEach(a => {
    const cd = a.cooldown_remaining > 0 ? ` • Cooldown ${Math.ceil(a.cooldown_remaining / 60)}m` : "";
    const qBadges = (a.quotas || []).slice(0, 4).map(q => `<span class="badge">${q.group.split(" ")[0]} ${q.bucket.split(" ")[0]}: ${q.remaining}</span>`).join(" ");
    el.innerHTML += `
      <div class="list-item">
        <div class="list-item-main">
          <div class="list-item-title">${a.email} ${a.is_active ? `<span class="badge ok">Actif</span>` : ""}</div>
          <div class="list-item-sub">${a.label || ""}${cd}</div>
          ${qBadges ? `<div class="row gap-8 mt-12" style="flex-wrap:wrap">${qBadges}</div>` : ""}
        </div>
        <div class="row gap-8">
          ${!a.is_active ? `<button class="btn btn-ghost btn-xs" onclick="switchGoogleAcc('${a.email}')">Activer</button>` : ""}
          <button class="btn btn-danger btn-xs" onclick="removeGoogleAcc('${a.email}')">×</button>
        </div>
      </div>`;
  });
}

window.switchGoogleAcc = async (email) => {
  const res = await api("/api/local/google/switch", "POST", { email });
  if (res.ok) {
    toast(`Compte actif : ${email}`);
    loadOverview();
  } else {
    toast(res.error || "Error");
  }
};

window.removeGoogleAcc = async (email) => {
  await api("/api/local/google/remove", "POST", { email });
  loadOverview();
};

async function loadServers() {
  const res = await api("/api/local/servers");
  const el = document.getElementById("servers-list");
  el.innerHTML = "";
  const list = res.servers || [];
  if (!list.length) {
    el.innerHTML = `<div class="muted small">Aucun serveur distant configuré.</div>`;
    return;
  }
  list.forEach(s => {
    el.innerHTML += `
      <div class="list-item">
        <div class="list-item-main">
          <div class="list-item-title">${s.alias}</div>
          <div class="list-item-sub">${s.url}</div>
        </div>
        <div class="row gap-8">
          <button class="btn btn-primary btn-xs" onclick="inspectServer('${s.alias}')">Gérer</button>
          <button class="btn btn-danger btn-xs" onclick="removeServer('${s.alias}')">×</button>
        </div>
      </div>`;
  });
}

window.removeServer = async (alias) => {
  await api("/api/local/servers/remove", "POST", { alias });
  loadServers();
};

window.inspectServer = async (alias) => {
  window._activeSrvAlias = alias;
  const card = document.getElementById("srv-detail-card");
  card.classList.remove("hidden");
  document.getElementById("srv-detail-title").textContent = `Serveur : ${alias}`;
  const st = await api("/api/local/servers/proxy", "POST", { alias, method: "GET", endpoint: "/api/server/status" });
  const statsEl = document.getElementById("srv-detail-stats");
  if (!st.ok) {
    statsEl.innerHTML = `<div class="badge err">Hors ligne / Erreur : ${st.error || "unreachable"}</div>`;
    return;
  }
  const ag = st.agent || {};
  const agy = st.agy || {};
  statsEl.innerHTML = `
    <div class="info-box"><div class="muted small">Agent</div><strong>${ag.running ? "🟢 Running" : "🟡 Stopped"} (v${ag.bot_version || "?"})</strong></div>
    <div class="info-box"><div class="muted small">CPU / RAM</div><strong>${st.cpu_percent}% • RAM ${st.ram_used_percent}%</strong></div>
    <div class="info-box"><div class="muted small">CLI & Google</div><strong>v${agy.version || "?"} • ${(st.google_pool || {}).active_email || "—"}</strong></div>
  `;
  const logs = await api("/api/local/servers/proxy", "POST", { alias, method: "GET", endpoint: "/api/server/logs" });
  document.getElementById("srv-logs-box").textContent = (logs.lines || []).join("\n");
};


async function loadTasksAndUsage() {
  const tRes = await api("/api/local/tasks");
  const schedEl = document.getElementById("sched-tasks-list");
  const sched = tRes.scheduled || [];
  schedEl.innerHTML = sched.length ? sched.map(tItem => `
    <div class="list-item">
      <div class="list-item-main">
        <div class="list-item-title">${tItem.name} <span class="badge ${tItem.status === "active" ? "ok" : "warn"}">${tItem.status}</span></div>
        <div class="list-item-sub">${tItem.schedule_expr} • Next: ${tItem.next_run} • Runs: ${tItem.run_count}</div>
      </div>
      <div class="row gap-8">
        <button class="btn btn-ghost btn-xs" onclick="toggleSchedTask(${tItem.id}, ${tItem.status === "active"})">${tItem.status === "active" ? "Pause" : "Activer"}</button>
        <button class="btn btn-danger btn-xs" onclick="deleteSchedTask(${tItem.id})">×</button>
      </div>
    </div>`).join("") : `<div class="muted small">Aucune tâche planifiée.</div>`;

  const procEl = document.getElementById("bg-procs-list");
  const procs = tRes.processes || [];
  procEl.innerHTML = procs.length ? procs.map(p => `
    <div class="list-item">
      <div class="list-item-main">
        <div class="list-item-title">${p.name} <span class="badge">PID ${p.pid}</span></div>
        <div class="list-item-sub">${p.cmd || ""}</div>
      </div>
      <span class="badge ok">${p.ram_mb} MB</span>
    </div>`).join("") : `<div class="muted small">Aucun processus actif détecté.</div>`;

  const uRes = await api("/api/local/usage");
  const barsEl = document.getElementById("usage-live-bars");
  barsEl.innerHTML = (uRes.live_usage || []).map(u => {
    const pct = parseInt(u.remaining, 10) || 0;
    return `
      <div class="quota-item">
        <div class="info-row"><strong>${u.group}</strong><span class="badge ok">${u.remaining}</span></div>
        <div class="muted small mt-12">${u.bucket}</div>
        <div class="progress-bar"><div class="progress-fill" style="width:${pct}%"></div></div>
      </div>`;
  }).join("");

  const modEl = document.getElementById("usage-models-list");
  const mods = uRes.models || [];
  modEl.innerHTML = mods.length ? mods.map(m => `
    <div class="list-item">
      <div class="list-item-main">
        <div class="list-item-title">${m.model}</div>
        <div class="list-item-sub">Aujourd'hui: ${m.requests_today} req • ${m.tokens_today.toLocaleString()} tok</div>
      </div>
      <span class="badge">${m.total_tokens.toLocaleString()} total tok</span>
    </div>`).join("") : `<div class="muted small">Aucune statistique locale enregistrée.</div>`;
}

window.toggleSchedTask = async (id, pause) => {
  await api("/api/local/tasks/toggle", "POST", { id, pause });
  loadTasksAndUsage();
};

window.deleteSchedTask = async (id) => {
  await api("/api/local/tasks/delete", "POST", { id });
  loadTasksAndUsage();
};


async function refreshAllGoogleQuotas() {
  toast("Actualisation des quotas de tous les comptes...");
  await api("/api/local/google/refresh-quotas", "POST", {});
  await loadOverview();
  if (document.getElementById("tab-tasks").classList.contains("active")) {
    await loadTasksAndUsage();
  }
  toast("Quotas mis à jour !");
}

// Inject per-account quotas into Tasks & Usage view
const _origLoadTasksAndUsage = loadTasksAndUsage;
loadTasksAndUsage = async function() {
  await _origLoadTasksAndUsage();
  const pool = await api("/api/local/google/pool");
  const accEl = document.getElementById("usage-accounts-list");
  if (!accEl) return;
  const accounts = pool.accounts || [];
  accEl.innerHTML = accounts.length ? accounts.map(a => {
    const qHtml = (a.quotas || []).map(q => `<span class="badge ok">${q.group} (${q.bucket}): ${q.remaining}</span>`).join(" ");
    return `
      <div class="list-item">
        <div class="list-item-main">
          <div class="list-item-title">${a.email} ${a.is_active ? `<span class="badge ok">Actif</span>` : ""}</div>
          <div class="row gap-8 mt-12" style="flex-wrap:wrap">${qHtml || `<span class="muted small">Cliquez sur Actualiser Quotas</span>`}</div>
        </div>
      </div>`;
  }).join("") : `<div class="muted small">Aucun compte Google enregistré.</div>`;
};

// --- Agent File Explorer (Local & Remote Server) ---
async function fileApi(action, body) {
  const target = document.getElementById("files-target-select").value || "local";
  if (target === "local") {
    return await api(`/api/local/files/${action}`, "POST", body);
  }
  return await api("/api/local/servers/proxy", "POST", {
    alias: target,
    method: "POST",
    endpoint: `/api/server/files/${action}`,
    body,
  });
}

async function loadFileExplorerTargets() {
  const sel = document.getElementById("files-target-select");
  const cur = sel.value;
  const res = await api("/api/local/servers");
  sel.innerHTML = `<option value="local">${t("files_local")}</option>`;
  (res.servers || []).forEach(s => {
    sel.innerHTML += `<option value="${s.alias}">Serveur: ${s.alias}</option>`;
  });
  if ([...sel.options].some(o => o.value === cur)) sel.value = cur;
}

async function loadFiles(relPath) {
  window._filesCurPath = relPath || "";
  document.getElementById("files-cur-path").textContent = "/" + (window._filesCurPath || "");
  document.getElementById("files-preview-box").classList.add("hidden");
  const res = await fileApi("list", { rel_path: window._filesCurPath });
  const el = document.getElementById("files-list");
  if (!res.ok) {
    el.innerHTML = `<div class="badge err">${res.error || "Error"}</div>`;
    return;
  }
  const items = res.items || [];
  el.innerHTML = items.length ? items.map(it => `
    <div class="list-item">
      <div class="list-item-main" style="cursor:${it.is_dir ? "pointer" : "default"}" onclick="${it.is_dir ? `loadFiles('${it.rel_path}')` : ""}">
        <div class="list-item-title">${it.is_dir ? "📁" : "📄"} ${it.name}</div>
        <div class="list-item-sub">${it.is_dir ? "Dossier" : `${it.size.toLocaleString()} bytes`}</div>
      </div>
      <div class="row gap-8">
        ${!it.is_dir ? `<button class="btn btn-ghost btn-xs" onclick="previewAgentFile('${it.rel_path}')">Voir</button>` : ""}
        ${!it.is_dir ? `<button class="btn btn-primary btn-xs" onclick="downloadAgentFile('${it.rel_path}', '${it.name}')">Télécharger</button>` : ""}
        <button class="btn btn-danger btn-xs" onclick="deleteAgentFile('${it.rel_path}')">×</button>
      </div>
    </div>`).join("") : `<div class="muted small">Dossier vide.</div>`;
}

window.loadFiles = loadFiles;

window.previewAgentFile = async (rel) => {
  const res = await fileApi("read", { rel_path: rel });
  const box = document.getElementById("files-preview-box");
  box.classList.remove("hidden");
  box.textContent = res.is_text ? (res.text || "(vide)") : "[Fichier binaire — utilisez Télécharger]";
};

window.downloadAgentFile = async (rel, filename) => {
  const res = await fileApi("read", { rel_path: rel });
  if (!res.ok || !res.data_b64) {
    toast(res.error || "Erreur téléchargement");
    return;
  }
  const bin = atob(res.data_b64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  const blob = new Blob([arr]);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
};

window.deleteAgentFile = async (rel) => {
  await fileApi("delete", { rel_path: rel });
  loadFiles(window._filesCurPath || "");
};


function renderPickerServers(servers) {
  const el = document.getElementById("picker-saved-servers");
  if (!el) return;
  el.innerHTML = servers.map(s => `
    <div class="list-item">
      <div class="list-item-main">
        <div class="list-item-title">${s.alias}</div>
        <div class="list-item-sub">${s.url}</div>
      </div>
      <button class="btn btn-primary btn-xs" onclick="selectRemoteTarget('${s.alias}')">Choisir</button>
    </div>`).join("");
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
  const agyBadge = document.getElementById("ov-agy-badge");
  agyBadge.textContent = agy.installed ? "Serveur Distant" : "—";
  agyBadge.className = "badge ok";
  document.getElementById("ov-agy-ver").textContent = agy.installed ? `v${agy.version}` : "—";
  document.getElementById("ov-agy-path").textContent = `${st.hostname || alias} • CPU ${st.cpu_percent}% • RAM ${st.ram_used_percent}%`;

  const agBadge = document.getElementById("ov-agent-badge");
  agBadge.textContent = ag.running ? t("status_running") : t("status_stopped");
  agBadge.className = `badge ${ag.running ? "ok" : "warn"}`;
  document.getElementById("ov-agent-ver").textContent = `${ag.agent_name || "KYRO"} v${ag.bot_version || "1.0.0"}`;
  document.getElementById("ov-agent-model").textContent = `Remote: ${alias} • Model: ${ag.model || "auto"}`;

  // Auto-select remote server in File Explorer
  const sel = document.getElementById("files-target-select");
  if (sel && [...sel.options].some(o => o.value === alias)) sel.value = alias;

  const qList = document.getElementById("quotas-list");
  qList.innerHTML = (agy.usage || []).map(u => {
    const pct = parseInt(u.remaining, 10) || 0;
    return `
      <div class="quota-item">
        <div class="info-row"><strong>${u.group}</strong><span class="badge ok">${u.remaining}</span></div>
        <div class="muted small mt-12">${u.bucket}</div>
        <div class="progress-bar"><div class="progress-fill" style="width:${pct}%"></div></div>
      </div>`;
  }).join("");
}
