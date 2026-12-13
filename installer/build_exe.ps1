$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "Building standalone Kyro_Control.exe with PyInstaller..." -ForegroundColor Cyan

python -m PyInstaller `
    --noconfirm `
    --onefile `
    --windowed `
    --name "Kyro_Control" `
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

if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Built: $Root\dist\Kyro_Control.exe" -ForegroundColor Green
} else {
    Write-Host "[ERR] PyInstaller build failed." -ForegroundColor Red
    exit 1
}
