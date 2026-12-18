@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Environnement DEVX introuvable. Suivez la section Installation du README.md.
    pause
    exit /b 1
)
if not defined STREAMLIT_SERVER_HEADLESS set "STREAMLIT_SERVER_HEADLESS=false"
echo DEVX - Gardez cette fenetre ouverte pendant votre session.
echo Pour arreter le serveur, utilisez Ctrl+C.
".venv\Scripts\python.exe" -m streamlit run streamlit_app.py --server.address=127.0.0.1 --browser.serverAddress=127.0.0.1
if errorlevel 1 pause
