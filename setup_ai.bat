@echo off
cd /d "%~dp0"
where ollama >nul 2>nul
if errorlevel 1 (
 echo Install Ollama for Windows from https://ollama.com/download/windows
 echo Open Ollama, then run setup_ai.bat again.
 pause
 exit /b 1
)
echo Downloading the local Qwen model, approximately 1.9 GB on first run.
ollama pull qwen2.5:3b
if errorlevel 1 (
 echo Check that Ollama is running and you have internet access.
 pause
 exit /b 1
)
echo Model ready. Launching Pulse.
call start.bat
