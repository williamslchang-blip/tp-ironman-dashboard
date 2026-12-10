from __future__ import annotations

import shutil
from pathlib import Path

# Repo root derived from this file's location (the old hardcoded Windows
# path resolved to a bogus relative directory named "C:\Users\..." on
# Linux, so packaging silently copied into nowhere and docs/ was never
# updated -- including on the GitHub Action runner).
ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
DOCS = ROOT / "docs"

def package_web():
    """Packages all HTML web dashboard files and weekly assets into a clean docs/ folder for GitHub Pages / Netlify deployment."""
    DOCS.mkdir(parents=True, exist_ok=True)

    # Copy index.html -> docs/index.html
    if (OUTPUTS / "index.html").exists():
        shutil.copy2(OUTPUTS / "index.html", DOCS / "index.html")

    # Copy weekly_articles.html -> docs/weekly_articles.html
    if (OUTPUTS / "weekly_articles.html").exists():
        shutil.copy2(OUTPUTS / "weekly_articles.html", DOCS / "weekly_articles.html")

    # Copy the offline SVG review chart asset.
    if (OUTPUTS / "weekly-review.js").exists():
        shutil.copy2(OUTPUTS / "weekly-review.js", DOCS / "weekly-review.js")

    # Copy weekly folder
    if (OUTPUTS / "weekly").exists():
        shutil.copytree(OUTPUTS / "weekly", DOCS / "weekly", dirs_exist_ok=True)

    # Predictor assets are hand-maintained in docs/predictor/ (the live copy).
    # The old Windows source (C:\Users\User\tri-race-predictor\static) does not
    # exist on Linux, so that branch silently did nothing and outputs/predictor/
    # went stale (2026-12-09) while docs/predictor/ kept receiving fixes.
    # Keep the Windows branch for Windows runs; otherwise mirror the live
    # docs/ copy back to outputs/ so the two never drift again.
    predictor_src = Path(r"C:\Users\User\tri-race-predictor\static")
    if predictor_src.exists():
        shutil.copytree(predictor_src, OUTPUTS / "predictor", dirs_exist_ok=True)
        shutil.copytree(predictor_src, DOCS / "predictor", dirs_exist_ok=True)
        print("Tri Race Predictor copied into:", DOCS / "predictor")
    elif (DOCS / "predictor").exists():
        shutil.copytree(DOCS / "predictor", OUTPUTS / "predictor", dirs_exist_ok=True)
        print("Tri Race Predictor mirrored from docs/ to outputs/:", OUTPUTS / "predictor")

    print("Web site successfully packaged into deployment folder:", DOCS)

if __name__ == "__main__":
    package_web()
