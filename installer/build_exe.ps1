$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "1. Building fast --onedir Kyro_Control bundle with PyInstaller..." -ForegroundColor Cyan

python -m PyInstaller `
    --noconfirm `
    --onedir `
    --windowed `
    --name "Kyro_Control" `
    --icon "pc_manager\ui\kyro.ico" `
    --exclude-module "numpy" `
    --exclude-module "scipy" `
    --exclude-module "pandas" `
    --exclude-module "matplotlib" `
    --exclude-module "torch" `
    --exclude-module "fastembed" `
    --exclude-module "onnxruntime" `
    --add-data "pc_manager\ui;pc_manager\ui" `
    --hidden-import "uvicorn.logging" `
    --hidden-import "uvicorn.loops" `
    --hidden-import "uvicorn.loops.auto" `
    --hidden-import "uvicorn.protocols" `
    --hidden-import "uvicorn.protocols.http" `
    --hidden-import "uvicorn.protocols.http.auto" `
    --hidden-import "uvicorn.lifespan" `
    --hidden-import "uvicorn.lifespan.on" `
    "Antigravity_PC_Manager.pyw"

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERR] PyInstaller build failed." -ForegroundColor Red
    exit 1
}

Write-Host "2. Compiling Inno Setup Installer (KYRO_Setup_v1.0.0.exe)..." -ForegroundColor Cyan
$Iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $Iscc)) {
    Write-Host "[ERR] Inno Setup 6 (ISCC.exe) not found at $Iscc" -ForegroundColor Red
    exit 1
}

& $Iscc (Join-Path $Root "installer\kyro_setup.iss")
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERR] Inno Setup compilation failed." -ForegroundColor Red
    exit 1
}

Write-Host "[OK] Built Windows Installer: $Root\dist\KYRO_Setup_v1.0.0.exe" -ForegroundColor Green
