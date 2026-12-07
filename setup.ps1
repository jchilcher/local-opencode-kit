# One-step setup of a local coding AI on a Windows gaming PC.
# Checks the machine, downloads llama.cpp, opencode and the model (checksummed), installs the agents from this kit and
# creates "Start Local AI.cmd". Safe to run again: finished downloads are kept, partial ones resume.
#   powershell -ExecutionPolicy Bypass -File setup.ps1
# Options: -InstallDir <dir>  -ModelPath <existing .gguf>  -ConfigDir <opencode config dir>  -Port 8080  -SkipChecks  -NoShortcut
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA 'local-coding-ai'),
    [string]$ModelPath = '',
    [string]$ConfigDir = (Join-Path $HOME '.config\opencode'),
    [int]$Port = 8080,
    [switch]$SkipChecks,
    [switch]$NoShortcut
)
$ErrorActionPreference = 'Stop'

$llama = 'https://github.com/ggml-org/llama.cpp/releases/download/b13016'
$files = @{
    llama    = @{ url = "$llama/llama-b13016-bin-win-cuda-12.4-x64.zip"; sha = '3fb8b03b561a9d03d70d824d34d0931977c910a1dceeebd336b707d93f1d44de' }
    cudart   = @{ url = "$llama/cudart-llama-bin-win-cuda-12.4-x64.zip"; sha = '8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6' }
    opencode = @{ url = 'https://github.com/sst/opencode/releases/download/v1.19.6/opencode-windows-x64.zip'; sha = 'fa31c9ec0bac7611ab12699ef8e2fc4c173fb95ac977b09b189b255b8f559bcc' }
    model    = @{ url = 'https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF/resolve/main/Qwen3.6-35B-A3B-UD-Q4_K_M.gguf'; sha = '0b21525e972670ed59e1812e170b27c26355381f0656ecc4e25617ece7dac58b' }
}

function Say($text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Stop-Setup($text) { Write-Host "`nSetup stopped: $text" -ForegroundColor Red; exit 1 }

function Get-File($item, $path) {
    if (Test-Path $path) {
        if ((Get-FileHash $path -Algorithm SHA256).Hash -eq $item.sha) { Write-Host "already downloaded: $(Split-Path -Leaf $path)"; return }
    }
    $part = "$path.part"
    & curl.exe -L --fail --retry 5 -C - -o $part $item.url
    if ($LASTEXITCODE -ne 0) { Stop-Setup "download failed ($($item.url)). Run setup again to resume." }
    Write-Host 'checking the download...'
    if ((Get-FileHash $part -Algorithm SHA256).Hash -ne $item.sha) {
        Remove-Item $part
        Stop-Setup "checksum mismatch for $(Split-Path -Leaf $path). Run setup again."
    }
    Move-Item $part $path -Force
}

Say 'Checking this PC'
$gpu = $null
try { $gpu = (& nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits | Select-Object -First 1) } catch {}
$ramGB = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
$vramMB = 0
if ($gpu) { $vramMB = [int]($gpu -split ',')[-1].Trim() }
Write-Host "GPU: $gpu MB | RAM: $ramGB GB"
if (-not $SkipChecks) {
    if (-not $gpu) { Stop-Setup 'no NVIDIA GPU found (nvidia-smi). This setup supports NVIDIA cards only.' }
    if ($vramMB -lt 7600) { Stop-Setup "the GPU has $vramMB MB of memory; 8 GB or more is needed." }
    if ($ramGB -lt 31) { Stop-Setup "this PC has $ramGB GB of RAM; 32 GB is needed to hold the model." }
}
New-Item -ItemType Directory -Force $InstallDir | Out-Null
$InstallDir = (Resolve-Path $InstallDir).Path
$dl = Join-Path $InstallDir 'downloads'
New-Item -ItemType Directory -Force $dl | Out-Null
if (-not $ModelPath -and -not $SkipChecks) {
    $have = Test-Path (Join-Path $InstallDir 'model.gguf')
    $freeGB = [math]::Round((Get-Item $InstallDir).PSDrive.Free / 1GB)
    if (-not $have -and $freeGB -lt 30) { Stop-Setup "only $freeGB GB free on that drive; 30 GB is needed. Use -InstallDir on another drive." }
}

Say 'llama.cpp (runs the model)'
Get-File $files.llama (Join-Path $dl 'llama.zip')
Get-File $files.cudart (Join-Path $dl 'cudart.zip')
$llamaDir = Join-Path $InstallDir 'llama'
Expand-Archive (Join-Path $dl 'llama.zip') $llamaDir -Force
Expand-Archive (Join-Path $dl 'cudart.zip') $llamaDir -Force
$server = (Get-ChildItem $llamaDir -Recurse -Filter llama-server.exe | Select-Object -First 1).FullName
if (-not $server) { Stop-Setup 'llama-server.exe not found after unpacking.' }

Say 'opencode (the coding agent)'
Get-File $files.opencode (Join-Path $dl 'opencode.zip')
$ocDir = Join-Path $InstallDir 'opencode'
Expand-Archive (Join-Path $dl 'opencode.zip') $ocDir -Force
$opencode = (Get-ChildItem $ocDir -Recurse -Filter opencode.exe | Select-Object -First 1).FullName
if (-not $opencode) { Stop-Setup 'opencode.exe not found after unpacking.' }

Say 'The model (Qwen3.6-35B-A3B, about 23 GB; this is the long step)'
if ($ModelPath) {
    if (-not (Test-Path $ModelPath)) { Stop-Setup "model file not found: $ModelPath" }
    $model = (Resolve-Path $ModelPath).Path
} else {
    $model = Join-Path $InstallDir 'model.gguf'
    Get-File $files.model $model
}

Say 'Agents and plugins'
& (Join-Path $PSScriptRoot 'install.ps1') -BaseUrl "http://127.0.0.1:$Port/v1" -ConfigDir $ConfigDir 6>$null
Write-Host "installed to $ConfigDir (an existing opencode.json is backed up first)"

# Layers of expert weights kept in system RAM. 34 is measured on 8 GB; the values for larger cards are estimates.
$moe = 34
if ($vramMB -ge 11500) { $moe = 28 }
if ($vramMB -ge 15500) { $moe = 20 }
if ($vramMB -ge 23500) { $moe = 4 }
$cores = (Get-CimInstance Win32_Processor | Measure-Object NumberOfCores -Sum).Sum
@{ server = $server; opencode = $opencode; model = $model; port = $Port; nCpuMoe = $moe; threads = [math]::Min($cores, 8) } |
    ConvertTo-Json | Set-Content (Join-Path $InstallDir 'settings.json') -Encoding utf8
Copy-Item (Join-Path $PSScriptRoot 'start-ai.ps1') $InstallDir -Force
$cmd = Join-Path $InstallDir 'Start Local AI.cmd'
Set-Content $cmd "@echo off`r`npowershell -NoProfile -ExecutionPolicy Bypass -File `"%~dp0start-ai.ps1`" %*" -Encoding ascii

Say 'Testing the model'
& (Join-Path $InstallDir 'start-ai.ps1') -TestOnly
if ($LASTEXITCODE -ne 0) { Stop-Setup "the model server did not start; see $(Join-Path $InstallDir 'server.log')" }

Say 'Done'
if (-not $NoShortcut) {
    $work = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'local-ai-projects'
    New-Item -ItemType Directory -Force $work | Out-Null
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Local Coding AI.lnk'))
    $link.TargetPath = $cmd
    $link.WorkingDirectory = $work
    $link.Save()
    Write-Host "A 'Local Coding AI' shortcut is on your desktop. It opens in $work."
}
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host 'Tip: the agent checks its work by running it. Install what your projects need (for Python: winget install Python.Python.3.12).'
}
Write-Host "For an existing project, open a terminal in its folder and run:`n  & `"$cmd`""
