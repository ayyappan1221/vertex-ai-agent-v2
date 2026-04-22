@echo off
REM download_models.bat — Download all local models (no native compilation)

echo ================================================
echo Downloading Local Models
echo ================================================
echo.

cd /d "%~dp0"

mkdir models 2>nul
mkdir models\kokoro 2>nul

echo [1/3] Downloading Kokoro ONNX...
powershell -Command "try { Invoke-WebRequest -Uri 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx' -OutFile 'models\kokoro\kokoro-v1.0.onnx' -ErrorAction Stop } catch { Write-Host 'Failed' }"
powershell -Command "try { Invoke-WebRequest -Uri 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin' -OutFile 'models\kokoro\voices-v1.0.bin' -ErrorAction Stop } catch { Write-Host 'Failed' }"

if exist models\kokoro\kokoro-v1.0.onnx (
    echo [OK] Kokoro downloaded
) else (
    echo [ERROR] Kokoro failed
)

echo.
echo [2/3] Installing Python packages...
echo (skips webrtcvad - using simple silence detection)

pip install --quiet numpy soundfile sounddevice requests tqdm 2>nul
pip install --quiet faster-whisper 2>nul
pip install --quiet kokoro-onnx 2>nul
pip install --quiet transformers torch tokenizers huggingface-hub 2>nul

echo [OK] Packages installed

echo.
echo [3/3] Downloading Whisper large-v3...
mkdir models\whisper 2>nul
python -c "from faster_whisper.utils import download_model; print('Downloading large-v3 to models/whisper ...'); p=download_model('large-v3', output_dir='models/whisper', local_files_only=False); print('Whisper saved to:', p)"

if exist models\whisper\large-v3 (
    echo [OK] Whisper downloaded to models\whisper\large-v3
) else (
    echo [WARN] Whisper may be in models\whisper subfolder - check above path
)

echo.
echo ================================================
echo Models Downloaded!
echo ================================================
echo.
echo Next step: ollama pull llama3.1:8b
echo.
pause