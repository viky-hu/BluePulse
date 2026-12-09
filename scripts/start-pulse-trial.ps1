param(
    [ValidateRange(1, 48)][int]$Hours = 48,
    [ValidateRange(1, 10)][decimal]$DailyYuan = 10,
    [string]$OutputDirectory,
    [switch]$CheckOnly,
    [switch]$ResumeAfterCodeFix
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root 'backend/.venv/Scripts/python.exe'
$pulse = Join-Path $root 'Pulse.bat'
if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path $root 'backend/data/trials/two-day'
}
$OutputDirectory = [IO.Path]::GetFullPath($OutputDirectory)
$manifestPath = Join-Path $OutputDirectory 'run.json'
function Invoke-Pulse([string]$Argument) {
    if ($Argument) { & $pulse $Argument } else { & $pulse }
    if ($LASTEXITCODE -ne 0) { throw "Pulse command failed: $Argument" }
}
Push-Location $root
$ownsServices = $false
$trialLock = $null
try {
    if (Test-Path -LiteralPath $manifestPath) {
        $plan = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
        if ($plan.kind -ne 'pulse-48h-cny-v1' -or $plan.hours -ne $Hours -or $plan.daily_cny -ne $DailyYuan) {
            throw 'Existing trial settings differ. Resume with its original Hours and DailyYuan.'
        }
    } else {
        $start = [DateTimeOffset]::UtcNow
        $plan = [pscustomobject]@{
            kind = 'pulse-48h-cny-v1'; hours = $Hours; daily_cny = $DailyYuan
            total_cny = [Math]::Min(20, $DailyYuan * $Hours / 24)
            started_at = $start.ToString('o'); ends_at = $start.AddHours($Hours).ToString('o')
        }
    }
    if ([DateTimeOffset]::Parse($plan.ends_at) -le [DateTimeOffset]::UtcNow) { throw 'Trial has ended. Its budget and deadline cannot be reset by resuming.' }
    $culture = [Globalization.CultureInfo]::InvariantCulture
    $env:BLUEPULSE_TRIAL_STARTED_AT = $plan.started_at
    $env:BLUEPULSE_TRIAL_ENDS_AT = $plan.ends_at
    $env:BLUEPULSE_TRIAL_DAILY_CNY = ([decimal]$plan.daily_cny).ToString($culture)
    $env:BLUEPULSE_TRIAL_TOTAL_CNY = ([decimal]$plan.total_cny).ToString($culture)
    $env:BLUEPULSE_COLLECT_ENABLED = '1'
    $env:BLUEPULSE_MODEL_CALLS_ENABLED = '1'
    $env:BLUEPULSE_TRANSLATION_ENABLED = '0'
    $env:BLUEPULSE_MODEL_BUDGET_MINUTE = '10'
    $env:BLUEPULSE_MODEL_BUDGET_HOUR = '100'
    $env:BLUEPULSE_MODEL_BUDGET_DAY = '1000'
    $env:BLUEPULSE_LAUNCH_NO_BROWSER = '1'
    $rawConfig = & $python -B -m bluepulse_backend.worker --check-config
    if ($LASTEXITCODE -ne 0) { throw 'Worker configuration failed.' }
    $config = $rawConfig | ConvertFrom-Json
    $signature = $rawConfig -join ''
    if ($plan.PSObject.Properties.Name -contains 'configuration') {
        if ($plan.configuration -ne $signature) {
            if (-not $ResumeAfterCodeFix) { throw 'Database, code or configuration changed. Do not resume this trial with a different configuration.' }
            $original = $plan.configuration | ConvertFrom-Json
            $previousRule = $original.collection_rule_version
            $original.collection_rule_version = $config.collection_rule_version
            if (($original | ConvertTo-Json -Depth 8 -Compress) -ne ($config | ConvertTo-Json -Depth 8 -Compress)) {
                throw 'Only a collection code revision may change during repair; deadline, database, source entrances and budget must stay identical.'
            }
            $history = @()
            if ($plan.PSObject.Properties.Name -contains 'repairs') { $history = @($plan.repairs) }
            $history += [pscustomobject]@{ at = [DateTimeOffset]::UtcNow.ToString('o'); previous_rule = $previousRule; resumed_rule = $config.collection_rule_version }
            $plan | Add-Member -NotePropertyName repairs -NotePropertyValue $history -Force
            $plan.configuration = $signature
        }
    } else { $plan | Add-Member -NotePropertyName configuration -NotePropertyValue $signature }
    Write-Host "Trial: $($plan.hours) hours; rolling 24h <= RMB $($plan.daily_cny); total <= RMB $($plan.total_cny); translation OFF."
    Write-Host 'Collection: Beijing weekday 09:00-12:00 / 14:00-18:00 every 120 minutes; other hours every 45 minutes.'
    Write-Host "End: $($plan.ends_at); output: $OutputDirectory"
    if ($CheckOnly) { Write-Host 'Check only: no services, requests or files created.'; return }
    New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
    $trialLock = [IO.File]::Open((Join-Path $OutputDirectory 'monitor.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    $plan | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
    # Stop the old profile before starting this bounded configuration.
    Invoke-Pulse '--stop'
    & $python -B -m bluepulse_backend.cli backup
    if ($LASTEXITCODE -ne 0) { throw 'Database backup failed.' }
    $ownsServices = $true
    Invoke-Pulse ''
    while ([DateTimeOffset]::UtcNow -lt [DateTimeOffset]::Parse($plan.ends_at)) {
        $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
        $sample = & $python -B -m bluepulse_backend.runtime_health --json
        # Degraded is evidence to retain, not a reason to discard the sample.
        $sample | Set-Content -LiteralPath (Join-Path $OutputDirectory "$stamp-health.json") -Encoding UTF8
        $health = $sample | ConvertFrom-Json
        if (-not $health.services_ready -or $health.degraded.Count -gt 0) {
            Write-Warning "Health degraded: $($health.degraded -join ', '); see $stamp-health.json"
        }
        & $python -B -m bluepulse_backend.trial_report --output (Join-Path $OutputDirectory 'summary.json')
        if ($LASTEXITCODE -ne 0) { Write-Warning 'Trial summary failed; inspect service logs.' }
        $next = [DateTimeOffset]::UtcNow.AddMinutes(5)
        while ([DateTimeOffset]::UtcNow -lt $next -and [DateTimeOffset]::UtcNow -lt [DateTimeOffset]::Parse($plan.ends_at)) {
            Start-Sleep -Seconds 2
        }
    }
} finally {
    if ($ownsServices) {
        try {
            Invoke-Pulse '--stop'
            & $python -B -m bluepulse_backend.trial_report --output (Join-Path $OutputDirectory 'summary.json')
            & $python -B -m bluepulse_backend.cli backup
        } catch { Write-Warning $_ }
    }
    if ($trialLock) { $trialLock.Dispose() }
    Pop-Location
}
