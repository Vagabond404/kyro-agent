<#
.SYNOPSIS
  Universal Windows 10/11 Installer for Antigravity AI Agent & PC Manager
.DESCRIPTION
  Installs all prerequisites (Python, Git, Node.js, Antigravity CLI), sets up
  an isolated virtual environment and dedicated agent workspace, creates Desktop
  & Start Menu shortcuts, and launches the visual Setup Wizard.
#>

param(
    [string]$InstallDir = "$env:LOCALAPPDATA\KyroAgent",
    [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "        KYRO - Autonomous AI & Mesh Setup            " -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

function Ensure-Command($cmdName, $wingetId, $friendlyName) {
    if (Get-Command $cmdName -ErrorAction SilentlyContinue) {
        Write-Host "[OK] $friendlyName is already installed." -ForegroundColor Green
        return
    }
    Write-Host "[..] Installing $friendlyName via winget..." -ForegroundColor Yellow
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install --id $wingetId -e --silent --accept-package-agreements --accept-source-agreements
        $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
    } else {
        Write-Host "[WARN] winget not found. Please install $friendlyName manually." -ForegroundColor Red
    }
}

# 1. Prerequisites
Ensure-Command "python" "Python.Python.3.11" "Python 3.11"
Ensure-Command "git" "Git.Git" "Git"
Ensure-Command "node" "OpenJS.NodeJS.LTS" "Node.js LTS"

# 2. Antigravity CLI (agy)
if (-not (Get-Command "agy" -ErrorAction SilentlyContinue) -and -not (Test-Path "$env:LOCALAPPDATA\agy\bin\agy.exe")) {
    Write-Host "[..] Installing Antigravity CLI (agy)..." -ForegroundColor Yellow
    try {
        irm https://antigravity.google/cli/install.ps1 | iex
        $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
    } catch {
        Write-Host "[WARN] Could not auto-install agy CLI: $_" -ForegroundColor Yellow
    }
} else {
    Write-Host "[OK] Antigravity CLI (agy) detected." -ForegroundColor Green
}

# 3. Copy or Clone application into $InstallDir
$SourceRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not (Test-Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}

if ((Test-Path "$SourceRoot\bot.py") -and ($SourceRoot -ne $InstallDir)) {
    Write-Host "[..] Copying files to $InstallDir..." -ForegroundColor Yellow
    robocopy $SourceRoot $InstallDir /E /XD .git __pycache__ .pytest_cache .venv tmp dist build /XF *.db *.log | Out-Null
} elseif (-not (Test-Path "$InstallDir\bot.py")) {
    Write-Host "[..] Cloning X96-Agent repository into $InstallDir..." -ForegroundColor Yellow
    git clone https://github.com/Vagabond404/kyro-agent.git $InstallDir
}

# 4. Dedicated Isolated Agent Workspace
$AgentWs = Join-Path $InstallDir "workspace"
if (-not (Test-Path $AgentWs)) {
    New-Item -ItemType Directory -Path $AgentWs -Force | Out-Null
}

# 5. Python Virtual Environment & Dependencies
$VenvDir = Join-Path $InstallDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvPythonW = Join-Path $VenvDir "Scripts\pythonw.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "[..] Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv $VenvDir
}

Write-Host "[..] Installing Python packages..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip --quiet
& $VenvPython -m pip install -r (Join-Path $InstallDir "requirements.txt") --quiet

# 6. Create Desktop & Start Menu Shortcuts
$WshShell = New-Object -ComObject WScript.Shell
$DesktopLnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "KYRO Control.lnk"
$StartMenuLnk = Join-Path ([Environment]::GetFolderPath("Programs")) "KYRO Control.lnk"

foreach ($LnkPath in @($DesktopLnk, $StartMenuLnk)) {
    $Shortcut = $WshShell.CreateShortcut($LnkPath)
    $Shortcut.TargetPath = $VenvPythonW
    $Shortcut.Arguments = "`"$InstallDir\Antigravity_PC_Manager.pyw`""
    $Shortcut.WorkingDirectory = $InstallDir
    $Shortcut.Description = "KYRO — Agent & Mesh Control Center"
    $Shortcut.Save()
}

Write-Host ""
Write-Host "[OK] Installation complete!" -ForegroundColor Green
Write-Host "     Installed to: $InstallDir" -ForegroundColor Gray
Write-Host "     Desktop shortcut created: Antigravity PC Manager.lnk" -ForegroundColor Gray

if (-not $NoLaunch) {
    Write-Host "[..] Launching Antigravity PC Manager Setup Wizard..." -ForegroundColor Cyan
    Start-Process -FilePath $VenvPythonW -ArgumentList "`"$InstallDir\Antigravity_PC_Manager.pyw`"" -WorkingDirectory $InstallDir
}
