# Install the local opencode kit for the current user (Windows PowerShell 5.1+).
#   - agents lean, tdd -> ~/.config/opencode/agent
#   - plugins verify-loop, tdd-guard -> ~/.config/opencode/plugin
#   - provider "local" (llama-server at http://127.0.0.1:8080/v1) merged into ~/.config/opencode/opencode.json;
#     an existing opencode.json is backed up first and its other settings are kept
#   - oc-run.ps1 -> ~/.config/opencode/bin
# Usage: powershell -ExecutionPolicy Bypass -File install.ps1 [-BaseUrl http://127.0.0.1:8080/v1] [-ConfigDir <dir>]
param([string]$BaseUrl = 'http://127.0.0.1:8080/v1', [string]$ConfigDir = (Join-Path $HOME '.config\opencode'))
$ErrorActionPreference = 'Stop'
$src = Join-Path $PSScriptRoot 'opencode'
$dst = $ConfigDir
foreach ($d in 'agent', 'plugin', 'bin') { New-Item -ItemType Directory -Force (Join-Path $dst $d) | Out-Null }
Copy-Item (Join-Path $src 'agent\*.md') (Join-Path $dst 'agent') -Force
Copy-Item (Join-Path $src 'plugin\*.js') (Join-Path $dst 'plugin') -Force
Copy-Item (Join-Path $src 'oc-run.ps1') (Join-Path $dst 'bin') -Force

$example = Get-Content (Join-Path $src 'opencode.local.json') -Raw | ConvertFrom-Json
$example.provider.local.options.baseURL = $BaseUrl
$cfgPath = Join-Path $dst 'opencode.json'
if (Test-Path $cfgPath) {
    Copy-Item $cfgPath "$cfgPath.bak-$(Get-Date -Format yyyyMMddHHmmss)"
    $cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json
    if (-not $cfg.provider) { $cfg | Add-Member -NotePropertyName provider -NotePropertyValue ([pscustomobject]@{}) }
    if ($cfg.provider.local) { Write-Host 'provider "local" already exists: left unchanged' }
    else { $cfg.provider | Add-Member -NotePropertyName local -NotePropertyValue $example.provider.local }
    $cfg | ConvertTo-Json -Depth 20 | Set-Content $cfgPath -Encoding utf8
} else {
    $example | ConvertTo-Json -Depth 20 | Set-Content $cfgPath -Encoding utf8
}
Write-Host "Installed to $dst. Start llama-server (see docs/hardware.md), then: opencode --agent lean"
