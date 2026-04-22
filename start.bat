@echo off
chcp 65001 >nul 2>&1
title Grand Vertex Hotel — AI Receptionist

echo.
echo  ╭────────────────────────────────────────────╮
echo  │   GRAND VERTEX HOTEL — AI Receptionist     │
echo  │              Starting up...                 │
echo  ╰────────────────────────────────────────────╯
echo.

:: Check if Ollama is running; if not, start it
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo [*] Starting Ollama server...
    start /B "" ollama serve
    :: Give it 5 seconds to start
    timeout /t 5 /nobreak >nul
) else (
    echo [*] Ollama already running.
)

:: Activate virtual environment if present
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

:: Run the application
python main.py %*

:: Keep window open on error
if errorlevel 1 (
    echo.
    echo  [ERROR] The application exited with an error.
    echo  Press any key to close...
    pause >nul
)
