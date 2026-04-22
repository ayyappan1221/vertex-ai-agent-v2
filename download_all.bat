@echo off
REM download_all.bat - Download all models for offline use

echo ================================================
echo Tamil Voice AI - Model Downloader
echo ================================================
echo.

echo Installing Python dependencies...
pip install faster-whisper transformers torch kokoro-onnx huggingface-hub sounddevice soundfile numpy

echo.
echo Downloading Kokoro ONNX models...
python -c "
import urllib.request
from pathlib import Path

KOKORO_DIR = Path('models/kokoro')
KOKORO_DIR.mkdir(parents=True, exist_ok=True)

model_url = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx'
voices_url = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin'

print('  Downloading kokoro-v1.0.onnx...')
urllib.request.urlretrieve(model_url, KOKORO_DIR / 'kokoro-v1.0.onnx')

print('  Downloading voices-v1.0.bin...')
urllib.request.urlretrieve(voices_url, KOKORO_DIR / 'voices-v1.0.bin')

print('  Kokoro ready!')
"

echo.
echo Downloading Whisper large-v3...
python -c "
from faster_whisper import WhisperModel
print('  Downloading large-v3 model...')
model = WhisperModel('large-v3', device='cpu', compute_type='int8', download_root='models/whisper')
print('  Whisper ready!')
"

echo.
echo Downloading MMS Tamil TTS...
python -c "
from huggingface_hub import snapshot_download
from pathlib import Path

mms_dir = Path('models/mms-tts-tam')
print('  Downloading facebook/mms-tts-tam...')
snapshot_download(repo_id='facebook/mms-tts-tam', local_dir=str(mms_dir), local_dir_use_symlinks=False)
print('  MMS ready!')
"

echo.
echo ================================================
echo Download Complete!
echo ================================================
echo.
echo Next: Pull Ollama model:
echo   ollama pull llama3.1:8b
echo.
pause
