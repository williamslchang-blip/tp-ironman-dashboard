$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$logDir = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir "weekly_strength.log"

function Invoke-Native {
    param([string]$Exe, [string[]]$Arguments)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Exe @Arguments
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    if ($code -ne 0) {
        throw "Command failed (exit $code): $Exe $($Arguments -join ' ')"
    }
}

try {
    if (Test-Path "$root\.git") {
        Write-Output "0. Pulling latest main from GitHub..."
        Invoke-Native "git" @("pull", "--rebase", "--autostash", "origin", "main")
    }

    Write-Output "1. Generating weekly strength plan and analysis..."
    Invoke-Native "python" @("scripts/tp_weekly_strength.py")

    Write-Output "2. Fetching weekly articles and translating to Traditional Chinese..."
    Invoke-Native "python" @("scripts/fetch_weekly_articles.py")

    Write-Output "3. Generating web dashboard..."
    Invoke-Native "python" @("scripts/generate_web_dashboard.py")

    Write-Output "4. Packaging outputs for deployment..."
    Invoke-Native "python" @("scripts/package_for_web.py")

    if (Test-Path "$root\.git") {
        Write-Output "5. Pushing updates to GitHub..."
        Invoke-Native "git" @("add", "data/raw/calendar_cache.json", "outputs/", "docs/")
        $status = & git diff --cached --name-only
        if ($status) {
            Invoke-Native "git" @("commit", "-m", "Auto update weekly strength plan and articles")
            Invoke-Native "git" @("push", "origin", "main")
            Add-Content -Encoding UTF8 -LiteralPath $log -Value "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') GIT_PUSH OK Site updated live on GitHub Pages"
        } else {
            Write-Output "No changes to commit."
        }
    }
    Add-Content -Encoding UTF8 -LiteralPath $log -Value "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') MONDAY_SCRIPT OK"
} catch {
    Add-Content -Encoding UTF8 -LiteralPath $log -Value "$(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss') MONDAY_SCRIPT ERROR $($_.Exception.Message)"
    throw
}
