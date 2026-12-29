@echo off
rem Serve the project root and open the game. Close this window to stop the server.
cd /d "%~dp0.."
start "" /b cmd /c "timeout /t 2 >nul & start http://127.0.0.1:8000/simulation/"
python -m http.server 8000 --bind 127.0.0.1
pause
