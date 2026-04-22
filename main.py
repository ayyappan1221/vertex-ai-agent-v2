"""
Entry point for Grand Vertex Hotel AI Receptionist.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

# Force offline mode — all models must already be downloaded
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


def _check_ollama() -> bool:
    """Return True if Ollama is reachable."""
    try:
        import urllib.request

        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def _start_ollama() -> None:
    """Try to start the Ollama server in the background."""
    import shutil

    ollama_bin = shutil.which("ollama")
    if not ollama_bin:
        print("[main] 'ollama' not found in PATH — please start it manually.")
        return

    print("[main] Starting Ollama server...")
    subprocess.Popen(
        [ollama_bin, "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Wait up to 30 seconds
    for _ in range(30):
        time.sleep(1)
        if _check_ollama():
            print("[main] Ollama is ready.")
            return

    print("[main] WARNING: Ollama did not respond after 30 seconds.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Grand Vertex Hotel AI Receptionist")
    parser.add_argument(
        "--mode",
        choices=["voice", "cli"],
        default="voice",
        help="Input mode: voice (default) or cli (type only)",
    )
    parser.add_argument(
        "--no-ollama-check",
        action="store_true",
        help="Skip Ollama availability check",
    )
    args = parser.parse_args()

    # Ensure Ollama is running
    if not args.no_ollama_check:
        if not _check_ollama():
            _start_ollama()
        if not _check_ollama():
            print(
                "[main] ERROR: Cannot connect to Ollama at http://localhost:11434\n"
                "       Please run:  ollama serve\n"
                "       Then:        ollama pull llama3.1:8b"
            )
            sys.exit(1)

    # Both voice and cli modes use the same rich terminal UI
    from interfaces.cli import run_cli

    run_cli()


if __name__ == "__main__":
    main()
