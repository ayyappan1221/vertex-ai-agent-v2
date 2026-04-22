"""
Central configuration for Grand Vertex Hotel AI Receptionist.
All paths, device detection, and constants defined here.
"""

import os
import ctypes
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).parent.resolve()
MODELS_DIR = ROOT_DIR / "models"
KOKORO_DIR = MODELS_DIR / "kokoro"
WHISPER_DIR = MODELS_DIR / "whisper"
DB_DIR = ROOT_DIR / "db"
DB_PATH = DB_DIR / "hotel.db"
SCHEMA_PATH = ROOT_DIR / "data" / "schema.sql"

# Create directories if needed
DB_DIR.mkdir(parents=True, exist_ok=True)

# ── Audio ───────────────────────────────────────────────────────────────────
SAMPLE_RATE_STT = 16000  # Hz — Whisper requires 16 kHz
SAMPLE_RATE_TTS = 24000  # Hz — Kokoro output
CHANNELS = 1
DTYPE = "int16"
CHUNK_DURATION_S = 0.03  # 30 ms per chunk (matches VAD frame)
RECORD_SECONDS = 20  # max recording duration
SILENCE_TIMEOUT_S = 2.0  # silence after speech ends recording
MIN_SPEECH_DURATION_MS = 300  # ignore noise bursts shorter than this

# Voice activity detection
VAD_AGGRESSIVENESS = 1  # 0=least aggressive, 3=most aggressive
VAD_FRAME_MS = 30  # ms — must match CHUNK_DURATION_S
SPEECH_RMS_THRESHOLD = 0.0005  # minimum RMS to count as speech (very sensitive)

# ── Whisper (STT) ──────────────────────────────────────────────────────────
WHISPER_MODEL = "large-v3"
WHISPER_MODEL_PATH = WHISPER_DIR  # model.bin lives directly here
WHISPER_BEAM_SIZE = 5
WHISPER_LANGUAGE = "en"


def _whisper_device():
    """Detect best available compute device for Whisper."""
    try:
        import ctranslate2

        # Check for CUDA
        if ctranslate2.get_cuda_device_count() > 0:
            # Check if cublas DLL is loadable on Windows
            if os.name == "nt":
                try:
                    ctypes.WinDLL("cublas64_12.dll")
                    return "cuda", "float16"
                except OSError:
                    try:
                        ctypes.WinDLL("cublas64_11.dll")
                        return "cuda", "float16"
                    except OSError:
                        pass
            else:
                return "cuda", "float16"
    except Exception:
        pass
    return "cpu", "int8"


WHISPER_DEVICE, WHISPER_COMPUTE = _whisper_device()

# ── Ollama (LLM) ────────────────────────────────────────────────────────────
OLLAMA_MODEL_EN = "deepseek-coder:6.7b"  # Use deepseek-coder (works with older Ollama)
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_TIMEOUT = 120
LLM_TEMPERATURE = 0.1
LLM_CTX = 4096
LLM_MAX_TOKENS = 150

# ── Kokoro (TTS) ────────────────────────────────────────────────────────────
KOKORO_MODEL_FILE = KOKORO_DIR / "kokoro-v1.0.onnx"
KOKORO_VOICES_FILE = KOKORO_DIR / "voices-v1.0.bin"
KOKORO_VOICE = "af_heart"
KOKORO_SPEED = 0.95
KOKORO_LANG = "en-us"

# ── Language ────────────────────────────────────────────────────────────────
LANG_ENGLISH = "en"

# ── Conversation ────────────────────────────────────────────────────────────
MAX_HISTORY_TURNS = 10
