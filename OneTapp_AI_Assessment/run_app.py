"""
Launch Streamlit app and open in Chrome or Edge browser.

Usage:
    python run_app.py
"""

from __future__ import annotations

import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

APP_URL = "http://localhost:8501"
PROJECT_ROOT = Path(__file__).resolve().parent


def _find_browser() -> webbrowser.BackgroundBrowser | None:
    """Find Edge or Chrome on Windows."""
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if Path(path).exists():
            return webbrowser.BackgroundBrowser(path)
    return None


def open_browser() -> None:
    """Open app URL in browser after server starts."""
    time.sleep(3)
    browser = _find_browser()
    if browser:
        browser.open(APP_URL)
    else:
        webbrowser.open(APP_URL)
    print(f"\n  Browser opened: {APP_URL}\n")


def main() -> None:
    """Start Streamlit and open browser."""
    print("\n  FMCG Analytics AI Assistant")
    print("  Starting server... Browser opens in ~3 seconds.\n")
    print(f"  Manual URL: {APP_URL}")
    print("  Press Ctrl+C to stop.\n")

    thread = threading.Thread(target=open_browser, daemon=True)
    thread.start()

    subprocess.run(
        [
            sys.executable, "-m", "streamlit", "run",
            str(PROJECT_ROOT / "src" / "streamlit_app.py"),
            "--server.headless", "false",
            "--browser.gatherUsageStats", "false",
        ],
        cwd=str(PROJECT_ROOT),
    )


if __name__ == "__main__":
    main()
