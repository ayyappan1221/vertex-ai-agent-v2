"""
download_models.py — Download all models for offline use

This script downloads:
1. Whisper (faster-whisper) - large-v3 model
2. Kokoro ONNX - English TTS model files
3. MMS Tamil - facebook/mms-tts-tam model
4. Ollama - llama3.1:8b model (via ollama CLI)

Run: python download_models.py
"""

import os
import sys
import subprocess
from pathlib import Path
import urllib.request
import zipfile
import shutil

# Project root
ROOT_DIR = Path(__file__).parent.resolve()
MODELS_DIR = ROOT_DIR / "models"
KOKORO_DIR = MODELS_DIR / "kokoro"
OFFLINE_DIR = ROOT_DIR / "offline-models"

# Ensure directories exist
MODELS_DIR.mkdir(parents=True, exist_ok=True)
KOKORO_DIR.mkdir(parents=True, exist_ok=True)
OFFLINE_DIR.mkdir(parents=True, exist_ok=True)


def log(msg: str):
    print(f"[DOWNLOAD] {msg}")


def run_cmd(cmd: list[str], env: dict | None = None):
    """Run command and return success status."""
    print(f"  Running: {' '.join(cmd)}")
    env = env or os.environ.copy()
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=env,
            timeout=600,
        )
        if result.returncode != 0:
            print(f"  Warning: {result.stderr[:200]}")
            return False
        return True
    except subprocess.TimeoutExpired:
        print("  Warning: Command timed out")
        return False
    except FileNotFoundError:
        print(f"  Warning: Command not found: {cmd[0]}")
        return False


# ══════════════════════════════════════════════════════════════════════════════
# 1. Download Kokoro ONNX Model Files
# ══════════════════════════════════════════════════════════════════════════════


def download_kokoro():
    """Download Kokoro ONNX model and voices files."""
    log("Downloading Kokoro ONNX models...")

    kokoro_model_url = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
    kokoro_voices_url = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

    model_path = KOKORO_DIR / "kokoro-v1.0.onnx"
    voices_path = KOKORO_DIR / "voices-v1.0.bin"

    # Download model
    if not model_path.exists():
        log(f"  Downloading kokoro-v1.0.onnx...")
        urllib.request.urlretrieve(kokoro_model_url, model_path)
        log(f"  Saved to {model_path}")
    else:
        log(f"  Model already exists: {model_path}")

    # Download voices
    if not voices_path.exists():
        log(f"  Downloading voices-v1.0.bin...")
        urllib.request.urlretrieve(kokoro_voices_url, voices_path)
        log(f"  Saved to {voices_path}")
    else:
        log(f"  Voices already exist: {voices_path}")

    log("  Kokoro models ready!")


# ══════════════════════════════════════════════════════════════════════════════
# 2. Download Whisper Model (faster-whisper)
# ══════════════════════════════════════════════════════════════════════════════


def download_whisper():
    """Download faster-whisper model."""
    log("Downloading Whisper large-v3 model...")

    # Install faster-whisper if needed
    try:
        import faster_whisper

        log("  faster-whisper already installed")
    except ImportError:
        log("  Installing faster-whisper...")
        run_cmd([sys.executable, "-m", "pip", "install", "faster-whisper"])

    # Download model using faster-whisper's cache
    from faster_whisper import WhisperModel

    whisper_cache = MODELS_DIR / "whisper"
    whisper_cache.mkdir(parents=True, exist_ok=True)

    log("  Downloading large-v3 model (this may take a while)...")
    # This downloads to ~/.cache/huggingface by default, but we can force it
    # faster-whisper will cache automatically
    model = WhisperModel(
        "large-v3",
        device="cpu",  # Use CPU for download (safer)
        compute_type="int8",
        download_root=str(whisper_cache),
    )

    log(f"  Whisper model cached at: {whisper_cache}")
    log("  Whisper model ready!")


# ══════════════════════════════════════════════════════════════════════════════
# 3. Download MMS Tamil TTS Model
# ══════════════════════════════════════════════════════════════════════════════


def download_mms():
    """Download Facebook MMS Tamil TTS model."""
    log("Downloading MMS Tamil TTS model...")

    # Install transformers if needed
    try:
        import transformers
        import torch

        log("  transformers already installed")
    except ImportError:
        log("  Installing transformers and torch...")
        run_cmd([sys.executable, "-m", "pip", "install", "transformers", "torch"])

    # Use huggingface-cli to download
    mms_dir = MODELS_DIR / "mms-tts-tam"

    if not mms_dir.exists() or not list(mms_dir.glob("*")):
        log("  Downloading facebook/mms-tts-tam (this may take a while)...")

        # Method 1: Try huggingface-cli
        env = os.environ.copy()
        env["HF_HUB_OFFLINE"] = "0"  # Enable download

        success = run_cmd(
            [
                "huggingface-cli",
                "download",
                "facebook/mms-tts-tam",
                "--local-dir",
                str(mms_dir),
            ],
            env=env,
        )

        if not success:
            # Method 2: Try python with huggingface_hub
            log("  Trying alternative download method...")
            try:
                from huggingface_hub import snapshot_download

                snapshot_download(
                    repo_id="facebook/mms-tts-tam",
                    local_dir=str(mms_dir),
                    local_dir_use_symlinks=False,
                )
                success = True
            except Exception as e:
                log(f"  Warning: {e}")
                success = False

        if success:
            log(f"  MMS model saved to: {mms_dir}")
        else:
            log("  Warning: MMS download may have failed")
    else:
        log(f"  MMS model already exists: {mms_dir}")

    log("  MMS model ready!")


# ══════════════════════════════════════════════════════════════════════════════
# 4. Download Ollama Model
# ══════════════════════════════════════════════════════════════════════════════


def download_ollama():
    """Download llama3.1:8b model via Ollama."""
    log("Downloading Ollama llama3.1:8b model...")

    # Check if ollama is installed
    ollama_path = shutil.which("ollama")
    if not ollama_path:
        log("  Ollama not found in PATH!")
        log("  Please install Ollama from: https://ollama.ai")
        log("  Then run: ollama pull llama3.1:8b")
        return False

    # Pull the model
    log("  Pulling llama3.1:8b (this may take a while)...")
    success = run_cmd(["ollama", "pull", "llama3.1:8b"])

    if success:
        log("  Ollama model ready!")
    else:
        log("  Warning: Ollama pull may have failed")

    return success


# ══════════════════════════════════════════════════════════════════════════════
# 5. Create Symlinks / Copy for Offline Use
# ══════════════════════════════════════════════════════════════════════════════


def prepare_offline_cache():
    """Prepare offline cache by copying/symlinking downloaded models."""
    log("Preparing offline cache...")

    # Copy HuggingFace cache to offline-models
    hf_cache = Path.home() / ".cache" / "huggingface"
    offline_hf = OFFLINE_DIR / "huggingface"

    if hf_cache.exists():
        log(f"  Copying HuggingFace cache to {offline_hf}...")

        # Remove existing and copy fresh
        if offline_hf.exists():
            shutil.rmtree(offline_hf)

        # Use copytree instead of symlink for Windows compatibility
        shutil.copytree(hf_cache, offline_hf, dirs_exist_ok=True)
        log(f"  Copied HuggingFace cache")
    else:
        log("  No HuggingFace cache found")

    # Copy faster-whisper cache
    whisper_cache = MODELS_DIR / "whisper"
    offline_whisper = OFFLINE_DIR / "whisper"

    if whisper_cache.exists():
        log(f"  Copying Whisper cache to {offline_whisper}...")
        if offline_whisper.exists():
            shutil.rmtree(offline_whisper)
        shutil.copytree(whisper_cache, offline_whisper, dirs_exist_ok=True)
        log(f"  Copied Whisper cache")

    log("  Offline cache prepared!")


# ══════════════════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("Tamil Voice AI - Model Downloader")
    print("=" * 60)
    print()

    # Step 1: Kokoro
    print("\n### Step 1: Kokoro ONNX ###")
    download_kokoro()

    # Step 2: Whisper
    print("\n### Step 2: Whisper ###")
    try:
        download_whisper()
    except Exception as e:
        log(f"Error downloading Whisper: {e}")

    # Step 3: MMS
    print("\n### Step 3: MMS Tamil ###")
    try:
        download_mms()
    except Exception as e:
        log(f"Error downloading MMS: {e}")

    # Step 4: Ollama
    print("\n### Step 4: Ollama ###")
    try:
        download_ollama()
    except Exception as e:
        log(f"Error with Ollama: {e}")

    # Step 5: Prepare offline cache
    print("\n### Step 5: Offline Cache ###")
    try:
        prepare_offline_cache()
    except Exception as e:
        log(f"Error preparing offline cache: {e}")

    print("\n" + "=" * 60)
    print("Download Complete!")
    print("=" * 60)
    print()
    print("Model locations:")
    print(f"  - Kokoro: {KOKORO_DIR}")
    print(f"  - Whisper: {MODELS_DIR / 'whisper'}")
    print(f"  - MMS: {MODELS_DIR / 'mms-tts-tam'}")
    print(f"  - Ollama: (run 'ollama list' to verify)")
    print(f"  - Offline backup: {OFFLINE_DIR}")
    print()
    print("To use offline, set environment variables:")
    print("  export HF_HUB_OFFLINE=1")
    print("  export TRANSFORMERS_OFFLINE=1")
    print()


if __name__ == "__main__":
    main()
