@echo off
cd /d "%~dp0"
title TriptoAsia DMC - Streamlit Management System
echo ===================================================
echo Starting TriptoAsia DMC Streamlit Application...
echo Port: 6501 (http://localhost:6501)
echo ===================================================
echo Opening in your default web browser...
streamlit run "%~dp0app.py" --server.port 6501
pause
