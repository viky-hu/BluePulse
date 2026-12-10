param([switch]$Execute, [switch]$NoWeb)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $python = Join-Path $root 'backend/.venv/Scripts/python.exe'
    if (-not $Execute) {
        & $python -B scripts/recollect-news.py
        if ($LASTEXITCODE -ne 0) { throw 'Plan check failed.' }
        Write-Host 'Plan only. Add -Execute to recollect, analyze and publish eligible articles.'
        return
    }
    & .\Pulse.bat --stop
    if ($LASTEXITCODE -ne 0) { throw 'Stop existing services first.' }
    & $python -B -m bluepulse_backend.cli backup
    if ($LASTEXITCODE -ne 0) { throw 'Backup failed.' }
    & $python -B -m bluepulse_backend.cli initialize --local-live
    if ($LASTEXITCODE -ne 0) { throw 'Initialization failed.' }
    & $python -B scripts/recollect-news.py --execute
    if ($LASTEXITCODE -ne 0) { throw 'Recollection interrupted. See backend/data/recollect-20261201-20261210/.' }
    if (-not $NoWeb) {
        $env:BLUEPULSE_COLLECT_ENABLED = '0'
        $env:BLUEPULSE_MODEL_CALLS_ENABLED = '0'
        $env:BLUEPULSE_TRANSLATION_ENABLED = '0'
        & .\Pulse.bat
        if ($LASTEXITCODE -ne 0) { throw 'Reports saved; display service startup failed.' }
    }
} finally { Pop-Location }
