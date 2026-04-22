# 🎤 Voice AI Hotel Receptionist - Priya

A completely offline voice-to-voice AI hotel receptionist for Grand Vertex Hotel using local AI models.

## ✨ Features

- **Voice Input**: Speech-to-text using Faster-Whisper
- **AI Brain**: Local LLM via Ollama (Llama 3.1:8b)
- **Voice Output**: Text-to-speech using Kokoro ONNX
- **Persona**: Priya - warm, professional hotel receptionist
- **100% Offline**: Works after initial model downloads
- **Rich CLI**: Beautiful terminal UI with colors and animations

## 🏗️ Architecture

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Mic       │───▶│   STT      │───▶│   LLM      │
│  (audio)    │    │ (Whisper)   │    │ (Ollama)   │
└─────────────┘    └─────────────┘    └─────────────┘
                                              │
                   ┌─────────────┐    ┌──────────┐ │
                   │   Speaker  │◀───│   TTS    │─▶│
                   │  (voice)   │    │ (Kokoro) │ │
                   └─────────────┘    └──────────┘ │
```

## 📋 Requirements

- **Windows 10/11**
- **Python 3.10+**
- **4GB+ VRAM** (recommended) or CPU
- **Microphone** & **Speakers**

## 🚀 Quick Start

### 1. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 2. Download AI Models

```powershell
# Download all models (3GB+)
download_models.bat

# Or individually:
# STT: Faster-Whisper large-v3 (~3GB)
# LLM: Llama 3.1:8b (~5GB)  
# TTS: Kokoro ONNX (~80MB)
```

### 3. Start Ollama

```powershell
# Pull the LLM model (if not already)
ollama pull llama3.1:8b

# Start Ollama server
ollama serve
```

### 4. Run the App

```powershell
start.bat
```

## 🎮 Controls

| Key | Action |
|-----|--------|
| **Enter** | Start/Stop recording |
| **T** | Type input instead |
| **C** | Clear conversation |
| **Q** | Quit |

## 💬 Example Conversation

```
╭──────────────────────────────────────────────────────────────────────────────╮
│                        ★ GRAND VERTEX HOTEL — PRIYA ★                        │
├──────────────────────────────────────────────────────────────────────────────┤
│   Priya › Hello! Welcome to Grand Vertex Hotel. How may I assist you today?
│   You › I need to book a room for tomorrow night
│   Priya › I'd be happy to help! What room type would you prefer - Standard,
│         Deluxe, or Suite?
│   You › Deluxe please
│   Priya › Great! For how many guests?
│   You › Just me, my name is John Smith
│   Priya › Wonderful! Could I get your phone number for confirmation?
│   You › 9876543210
│   Priya › Perfect! I've booked a Deluxe room for tomorrow, Rs 6,500/night.
│         Confirmation sent to 9876543210. Check-in is at 2 PM. See you soon!
├──────────────────────────────────────────────────────────────────────────────┤
│ STT 1.2s  LLM 2.1s  TTS 0.8s  │  Turn 5  │ Ready
╰──────────────────────────────────────────────────────────────────────────────╯
```

## 📁 Project Structure

```
vertex-ai-agent-v2/
├── config.py              # Configuration
├── main.py               # Entry point
├── start.bat             # Launcher
├── requirements.txt     # Dependencies
│
├── modules/
│   ├── stt.py          # Speech-to-text (Whisper)
│   ├── llm.py          # LLM (Ollama)
│   └── tts.py          # Text-to-speech (Kokoro)
│
├── personas/
│   ├── base.py         # Base persona class
│   └── hotel_receptionist.py  # Priya persona
│
├── core/
│   ├── audio_recorder.py    # Microphone input
│   ├── pipeline.py        # Voice pipeline
│   └── conversation.py    # Conversation memory
│
├── data/
│   ├── schema.sql       # Database schema
│   └── database.py     # SQLite database
│
├── interfaces/
│   └── cli.py         # Terminal UI
│
└── models/
    ├── whisper/        # STT model
    └── kokoro/       # TTS model
```

## 🛠️ Configuration

Edit `config.py` to customize:

```python
# Speech recognition
WHISPER_MODEL_PATH = "models/whisper"
WHISPER_DEVICE = "auto"  # "cuda" or "cpu"

# LLM
OLLAMA_MODEL_EN = "llama3.1:8b"

# TTS
KOKORO_MODEL_FILE = "models/kokoro/kokoro-v1.0.onnx"
KOKORO_VOICE = "af_sarah"  # Voice preset
```

## ⚠️ Troubleshooting

### Ollama Error: "does not support chat/generate"

**Cause**: Old Ollama version (0.21.0 or older) doesn't support GGUF models properly.

**Fix**: Upgrade Ollama
1. Download: https://ollama.com/download/windows
2. Run installer
3. Restart computer

### Microphone Not Detected

**Fix**: Check device index in `core/audio_recorder.py`:
```python
DEVICE_INDEX = 2  # Change to your mic device number
```

### Slow Performance

- Use GPU instead of CPU: `WHISPER_DEVICE = "cuda"`
- Use smaller Whisper model: `large-v3` → `medium` or `base`

## 📝 License

MIT License

## 🙏 Credits

- [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) - STT
- [Ollama](https://ollama.com/) - LLM
- [Kokoro](https://github.com/remsky/Kokoro-ONNX) - TTS