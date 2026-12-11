$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Output "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Starting Manual/Backup Website Update..."

# 0. Pull latest main first to avoid push conflicts with Muse / GitHub Actions
git pull --rebase origin main

# 1. Run Python daily update
python scripts/daily_update.py

# 2. Git Commit & Push to GitHub Pages (only allowed output paths)
git add data/raw/calendar_cache.json outputs/ docs/
$status = git diff --cached --name-only
if ($status) {
    $commitMsg = "Manual Local Dashboard Update [$(Get-Date -Format 'yyyy-MM-dd HH:mm')]"
    git commit -m $commitMsg
    git push origin main
} else {
    Write-Output "No changes to commit for daily update."
}

Write-Output "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Update Completed!"
