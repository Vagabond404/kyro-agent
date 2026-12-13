<#
.SYNOPSIS
  Renames the GitHub repository to `kyro-agent`, pushes all files, creates tag v1.0.0,
  and publishes the GitHub Release with Kyro_Control.exe attached (works with `gh` OR `$env:GITHUB_TOKEN`).
#>
param(
    [string]$Owner = "Vagabond404",
    [string]$OldRepo = "antigravity-telegram-bot",
    [string]$NewRepo = "kyro-agent",
    [string]$Tag = "v1.0.0"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$HasGh = [bool](Get-Command gh -ErrorAction SilentlyContinue)
$Token = $env:GITHUB_TOKEN
if (-not $HasGh -and -not $Token) {
    $Token = Read-Host "Collez votre GitHub Personal Access Token (scope 'repo') pour renommer et publier la release"
}

Write-Host "=== 1. Renaming GitHub repository $Owner/$OldRepo -> $NewRepo ===" -ForegroundColor Cyan
if ($HasGh) {
    gh repo rename $NewRepo --repo "$Owner/$OldRepo" --yes
} elseif ($Token) {
    $headers = @{
        Authorization = "Bearer $Token"
        Accept = "application/vnd.github+json"
        "User-Agent" = "KYRO-Release-Script"
    }
    try {
        $body = @{ name = $NewRepo } | ConvertTo-Json
        Invoke-RestMethod -Uri "https://api.github.com/repos/$Owner/$OldRepo" -Method Patch -Headers $headers -Body $body | Out-Null
        Write-Host "[OK] Repo renamed via GitHub API." -ForegroundColor Green
    } catch {
        Write-Host "[INFO] Rename skipped or already renamed: $_" -ForegroundColor Yellow
    }
} else {
    Write-Host "[ERR] Aucun token fourni." -ForegroundColor Red
    exit 1
}

Write-Host "=== 2. Updating git remote origin ===" -ForegroundColor Cyan
git remote set-url origin "https://github.com/$Owner/$NewRepo.git"
git remote -v

Write-Host "=== 3. Staging, committing, and pushing to main ===" -ForegroundColor Cyan
git add -A
$diffStatus = git status --porcelain
if ($diffStatus) {
    git commit -m "feat: official KYRO v1.0.0 release (all prior versions were Beta)"
}
git push -u origin main

Write-Host "=== 4. Creating tag $Tag and GitHub Release ===" -ForegroundColor Cyan
git tag -f $Tag
git push -f origin $Tag

$ExePath = Join-Path $Root "dist\KYRO_Setup_v1.0.0.exe"
$AssetName = "KYRO_Setup_v1.0.0.exe"
$ReleaseTitle = "KYRO Agent ${Tag}"
$ReleaseNotes = "KYRO Agent & KYRO Control ${Tag} (Official V1 Release - all prior versions were Beta): Multi-Account Google Rotation, Tailscale/LAN PC Bridge, Remote Server Control API, Telegram Webhook, Agent File Explorer, Windows Universal Installer."

if ($HasGh) {
    if (Test-Path $ExePath) {
        gh release create $Tag $ExePath --title $ReleaseTitle --notes $ReleaseNotes --latest
    } else {
        gh release create $Tag --title $ReleaseTitle --notes $ReleaseNotes --latest
    }
    Write-Host "[OK] Release $Tag published!" -ForegroundColor Green
} else {
    $headers = @{
        Authorization = "Bearer $Token"
        Accept = "application/vnd.github+json"
        "User-Agent" = "KYRO-Release-Script"
    }
    $rel = $null
    try {
        $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$Owner/$NewRepo/releases/tags/$Tag" -Method Get -Headers $headers
        Write-Host "[INFO] Existing release $Tag found. Updating asset..." -ForegroundColor Yellow
    } catch {
        $relBody = @{
            tag_name = $Tag
            name = $ReleaseTitle
            body = $ReleaseNotes
            draft = $false
            prerelease = $false
        } | ConvertTo-Json
        $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$Owner/$NewRepo/releases" -Method Post -Headers $headers -Body $relBody
        Write-Host "[OK] Release created: $($rel.html_url)" -ForegroundColor Green
    }

    if (Test-Path $ExePath) {
        foreach ($asset in ($rel.assets | Where-Object { $_.name -eq $AssetName -or $_.name -eq "Kyro_Control.exe" })) {
            Invoke-RestMethod -Uri "https://api.github.com/repos/$Owner/$NewRepo/releases/assets/$($asset.id)" -Method Delete -Headers $headers | Out-Null
        }
        Write-Host "Uploading $AssetName..." -ForegroundColor Cyan
        $uploadUrl = ($rel.upload_url -replace '\{\?name,label\}', '') + "?name=$AssetName"
        $upHeaders = @{
            Authorization = "Bearer $Token"
            "Content-Type" = "application/octet-stream"
            "User-Agent" = "KYRO-Release-Script"
        }
        Invoke-RestMethod -Uri $uploadUrl -Method Post -Headers $upHeaders -InFile $ExePath | Out-Null
        Write-Host "[OK] $AssetName uploaded to Release ${Tag}!" -ForegroundColor Green
    }
}
