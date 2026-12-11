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

def _copy_if_changed(src: Path, dst: Path) -> bool:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and src.read_bytes() == dst.read_bytes():
        return False
    shutil.copy2(src, dst)
    return True


def _sync_dir(src_dir: Path, dst_dir: Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    for item in src_dir.rglob("*"):
        if item.is_file():
            rel = item.relative_to(src_dir)
            _copy_if_changed(item, dst_dir / rel)


def package_web():
    """Packages all HTML web dashboard files and weekly assets into docs/ for GitHub Pages deployment."""
    DOCS.mkdir(parents=True, exist_ok=True)

    required_files = [
        OUTPUTS / "index.html",
        OUTPUTS / "weekly_articles.html",
        OUTPUTS / "weekly-review.js",
    ]
    missing = [str(p) for p in required_files if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Required generated web outputs missing: {', '.join(missing)}")

    # Copy core web outputs -> docs/
    for src in required_files:
        _copy_if_changed(src, DOCS / src.name)

    # Copy weekly folder
    if (OUTPUTS / "weekly").exists():
        _sync_dir(OUTPUTS / "weekly", DOCS / "weekly")

    # Predictor assets are hand-maintained in docs/predictor/ (canonical live copy).
    # Mirror docs/predictor/ back to outputs/predictor/ so both stay in sync on all platforms.
    if (DOCS / "predictor").exists():
        _sync_dir(DOCS / "predictor", OUTPUTS / "predictor")
        print("Tri Race Predictor mirrored from docs/ to outputs/:", OUTPUTS / "predictor")

    print("Web site successfully packaged into deployment folder:", DOCS)

if __name__ == "__main__":
    package_web()
