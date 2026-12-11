# oc-run: `opencode run` plus outer spec re-check turns (2026-12-03).
# `opencode run` exits when the session goes idle, so the verify-loop plugin cannot re-prompt there. This wrapper runs
# the task, then continues the same session (--continue) with a spec re-check prompt, up to -Recheck times, stopping as
# soon as a re-check turn leaves every file unchanged. On the hard tier this turn took cronexpr from 0 to 90/90.
# Default 0 since 2026-12-11: on the replay baseline the turn cost 16% of passes/hour for 1 pass in 28 (docs/FINDINGS.md, test 4).
# Usage:  oc-run.ps1 [-Recheck 0] [-Agent lean] [-Model swarm/pc-35b] [-Dir .] "task prompt"
param(
    [Parameter(Mandatory = $true, Position = 0)][string]$Prompt,
    [int]$Recheck = 0,
    [string]$Agent = 'lean',
    [string]$Model = '',
    [string]$Dir = (Get-Location).Path
)
$RECHECK = 'Before finishing, check your work against the spec once more. 1) List every function, class, method, ' +
    'exception and constant the spec names, and prove each exists with the exact name and signature the spec gives. ' +
    '2) Check each example in the spec against your code. 3) Re-run your tests. Fix every mismatch you find. ' +
    'If everything already matches, reply DONE and change nothing.'

function Get-Fingerprint {
    # size + last write time of every file outside .git: changes when the agent edits anything
    $files = Get-ChildItem -LiteralPath $Dir -Recurse -File -Force -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch '[\\/]\.git[\\/]|[\\/]__pycache__[\\/]|[\\/]node_modules[\\/]' }
    ($files | ForEach-Object { "$($_.FullName)|$($_.Length)|$($_.LastWriteTimeUtc.Ticks)" } | Sort-Object) -join "`n"
}

$common = @('--dir', $Dir, '--agent', $Agent)
if ($Model) { $common += @('--model', $Model) }
& opencode run @common $Prompt
for ($i = 1; $i -le $Recheck; $i++) {
    $before = Get-Fingerprint
    Write-Host "`n[oc-run] spec re-check $i/$Recheck" -ForegroundColor Cyan
    & opencode run @common --continue $RECHECK
    if ((Get-Fingerprint) -eq $before) { Write-Host '[oc-run] re-check changed nothing; done' -ForegroundColor Cyan; break }
}
