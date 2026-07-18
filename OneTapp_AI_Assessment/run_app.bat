@echo off
title FMCG Analytics AI Assistant
cd /d "%~dp0"

echo.
echo  ============================================
echo   FMCG Analytics AI Assistant - OneTapp
echo  ============================================
echo.
echo  Starting server... Browser will open shortly.
echo  URL: http://localhost:8501
echo.
echo  Press Ctrl+C to stop the server.
echo.

REM Open browser after 3 seconds (Edge first, then Chrome, then default)
start "" cmd /c "timeout /t 3 /nobreak >nul && (start msedge http://localhost:8501 2>nul || start chrome http://localhost:8501 2>nul || start http://localhost:8501)"

streamlit run src/streamlit_app.py --server.headless false --browser.gatherUsageStats false
