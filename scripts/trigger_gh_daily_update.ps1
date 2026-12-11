$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$logDir = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir "gh_remote_trigger.log"

$ghExe = $null
$cmd = Get-Command gh -ErrorAction SilentlyContinue
if ($cmd) {
    $ghExe = $cmd.Source
} else {
    $candidate = Join-Path $env:LOCALAPPDATA "gh\bin\gh.exe"
    if (Test-Path $candidate) {
        $ghExe = $candidate
    }
}

if (-not $ghExe) {
    $msg = "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') TRIGGER ERROR gh.exe not found"
    Add-Content -Encoding UTF8 -LiteralPath $log -Value $msg
    throw $msg
}

$prev = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    $out = & $ghExe workflow run daily_update.yml -R williamslchang-blip/tp-ironman-dashboard --ref main 2>&1
    $code = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prev
}

$outText = ($out | Out-String).Trim()
if ($code -ne 0) {
    Add-Content -Encoding UTF8 -LiteralPath $log -Value "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') TRIGGER ERROR (exit $code) $outText"
    throw "gh workflow run failed (exit $code): $outText"
}

Add-Content -Encoding UTF8 -LiteralPath $log -Value "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') TRIGGER OK $outText"
Write-Output "Triggered daily_update.yml successfully: $outText"
