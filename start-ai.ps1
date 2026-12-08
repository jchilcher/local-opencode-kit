# Start the model server, open opencode in the current folder, and stop the server when you quit (frees the GPU).
#   "Start Local AI.cmd" [project folder]      -Prompt "task": run one task and exit.  -TestOnly: check the model.
param([string]$Project = (Get-Location).Path, [string]$Prompt = '', [switch]$TestOnly)
$ErrorActionPreference = 'Stop'
$s = Get-Content (Join-Path $PSScriptRoot 'settings.json') -Raw | ConvertFrom-Json
$base = "http://127.0.0.1:$($s.port)"
$log = Join-Path $PSScriptRoot 'server.log'

function Test-Server { try { (Invoke-WebRequest "$base/health" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200 } catch { $false } }

$proc = $null
if (Test-Server) {
    Write-Host "A model server already answers on $base; using it."
    # our own server left over from an earlier session: adopt it, so it is stopped when you quit
    $proc = Get-Process llama-server -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $s.server } | Select-Object -First 1
} else {
    $serverArgs = "-m `"$($s.model)`" --alias qwen3.6-35b-a3b -c 65536 -ctk q8_0 -ctv q8_0 -ngl 99 --n-cpu-moe $($s.nCpuMoe) --fit off -fa on " +
        "-t $($s.threads) -ub 1024 -np 1 --jinja --top-k 20 --spec-type draft-mtp --spec-draft-n-max 3 " +
        '--chat-template-kwargs "{\"enable_thinking\":false}" ' + "--host 127.0.0.1 --port $($s.port)"
    Write-Host 'Loading the model (the first start can take a few minutes)...'
    $proc = Start-Process $s.server -ArgumentList $serverArgs -PassThru -NoNewWindow -RedirectStandardError $log -RedirectStandardOutput "$log.out"
    for ($i = 0; $i -lt 150 -and -not (Test-Server); $i++) {
        if ($proc.HasExited) { break }
        Start-Sleep 2
    }
}
$code = 0
try {
    if (-not (Test-Server)) {
        Write-Host "The model server did not start. Close games and other GPU programs, then see $log" -ForegroundColor Red
        $code = 1
    } elseif ($TestOnly) {
        $body = @{ messages = @(@{ role = 'user'; content = 'Reply with the single word OK.' }); max_tokens = 16 } | ConvertTo-Json -Depth 5
        $r = Invoke-RestMethod "$base/v1/chat/completions" -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 300
        Write-Host "Model replied: $($r.choices[0].message.content)"
    } else {
        Set-Location $Project
        $env:OPENCODE_VERIFY = '1'
        if ($Prompt) { & $s.opencode run --agent lean --model local/qwen3.6-35b-a3b $Prompt; $code = $LASTEXITCODE }
        else { & $s.opencode --agent lean --model local/qwen3.6-35b-a3b }
    }
} finally {
    if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force; Write-Host 'Model server stopped.' }
}
exit $code
