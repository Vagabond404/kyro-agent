$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "1. Building 100% native C#/.NET 8 KYRO.exe (WPF DirectX)..." -ForegroundColor Cyan

$OutDir = Join-Path $Root "dist\KYRO"
if (Test-Path $OutDir) { Remove-Item -Recurse -Force $OutDir }

dotnet publish (Join-Path $Root "kyro_desktop\KyroDesktop.csproj") `
    -c Release `
    -r win-x64 `
    --self-contained true `
    -o $OutDir

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERR] dotnet publish failed." -ForegroundColor Red
    exit 1
}

Write-Host "2. Compiling Inno Setup Installer (KYRO_Setup_v1.0.1.exe)..." -ForegroundColor Cyan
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

Write-Host "[OK] Built native Windows Installer: $Root\dist\KYRO_Setup_v1.0.1.exe" -ForegroundColor Green
