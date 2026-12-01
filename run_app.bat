@echo off
cd /d "%~dp0"
title TriptoAsia DMC - Streamlit Management System
echo ===================================================
echo Starting TriptoAsia DMC Streamlit Application...
echo Port: 6501 (http://localhost:6501)
echo ===================================================
echo Opening in your default web browser...
python -m streamlit run "%~dp0app.py" --server.port 6501
if %errorlevel% equ 9009 (
    py -m streamlit run "%~dp0app.py" --server.port 6501
)
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to start Streamlit. Make sure Python and Streamlit are installed.
)
pause
