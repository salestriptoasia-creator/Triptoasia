@echo off
setlocal EnableDelayedExpansion

:: ============================================================================
:: TRIPTOASIA DMC - QUICK GITHUB UPLOAD PREPARATION SCRIPT
:: Version: 1.0.0
:: Target Repository: https://github.com/salestriptoasia-creator/Triptoasia
:: Target Branch: main
:: ============================================================================

title TriptoAsia DMC - Quick GitHub Upload Preparation
color 0B

echo ============================================================================
echo   TRIPTOASIA DMC - QUICK GITHUB UPLOAD PREPARATION
echo ============================================================================
echo.

:: ----------------------------------------------------------------------------
:: 1. CONFIGURE SOURCE AND DESTINATION FOLDERS
:: ----------------------------------------------------------------------------
:: Default source is the folder where this batch file resides.
:: You may override SOURCE_DIR below if running from another location.
set "SOURCE_DIR=%~dp0"
if "%SOURCE_DIR:~-1%"=="\" set "SOURCE_DIR=%SOURCE_DIR:~0,-1%"

set "DEST_DIR=%SOURCE_DIR%\GITHUB_UPLOAD"
set "STAGING_DIR=%SOURCE_DIR%\GITHUB_UPLOAD_STAGING"
set "ZIP_FILE=%SOURCE_DIR%\TriptoAsia_GitHub_Upload.zip"
set "SUMMARY_FILE=%DEST_DIR%\UPLOAD_SUMMARY.txt"
set "ROOT_SUMMARY_FILE=%SOURCE_DIR%\UPLOAD_SUMMARY.txt"

echo [STEP 1] Validating Source Project Directory...
echo   Source Folder:      "%SOURCE_DIR%"
echo   Destination Folder: "%DEST_DIR%"
echo   ZIP Archive:        "%ZIP_FILE%"
echo.

:: ----------------------------------------------------------------------------
:: 2. VALIDATE SOURCE PROJECT DIRECTORY
:: ----------------------------------------------------------------------------
if not exist "%SOURCE_DIR%" (
    echo [ERROR] Source project directory does not exist: "%SOURCE_DIR%"
    goto :FAIL
)

if not exist "%SOURCE_DIR%\app.py" (
    echo [ERROR] Required core application file 'app.py' not found in:
    echo         "%SOURCE_DIR%"
    echo Please verify that SOURCE_DIR points to the actual TriptoAsia DMC project.
    goto :FAIL
)

echo [OK] Source project validated successfully.
echo.

:: ----------------------------------------------------------------------------
:: 3. PREPARE STAGING FOLDER
:: ----------------------------------------------------------------------------
echo [STEP 2] Preparing Clean Staging Directory...

if exist "%STAGING_DIR%" rmdir /S /Q "%STAGING_DIR%" >nul 2>&1
mkdir "%STAGING_DIR%" >nul 2>&1
if not exist "%STAGING_DIR%" (
    echo [ERROR] Failed to create staging directory: "%STAGING_DIR%"
    goto :FAIL
)

echo [OK] Staging directory ready.
echo.

:: ----------------------------------------------------------------------------
:: 4. COPY PROJECT FILES WITH ROBOCOPY
:: ----------------------------------------------------------------------------
echo [STEP 3] Copying Project Files (Excluding Databases, Secrets, Cache)...

set "EXCLUDE_DIRS=.git __pycache__ .pytest_cache venv .venv env node_modules GITHUB_UPLOAD GITHUB_UPLOAD_STAGING .system_generated .user_uploaded browser_evidence .gemini $RECYCLE.BIN .idea .vscode"
set "EXCLUDE_FILES=.env .env.* secrets.toml *.db *.sqlite *.sqlite3 *.pyc *.pyo *.log *.zip *.tmp *.bak quickupload.bat README_QuickUpload.txt"

robocopy "%SOURCE_DIR%" "%STAGING_DIR%" /E /XD %EXCLUDE_DIRS% /XF %EXCLUDE_FILES% /NFL /NDL /NJH /NJS /nc /ns /np >nul 2>&1
if errorlevel 8 (
    echo [ERROR] Robocopy encountered an error copying files.
    goto :FAIL
)

:: Safety cleanup in staging: ensure zero .db or secrets files
del /Q /S "%STAGING_DIR%\*.db" >nul 2>&1
del /Q /S "%STAGING_DIR%\*.sqlite*" >nul 2>&1
del /Q "%STAGING_DIR%\.streamlit\secrets.toml" >nul 2>&1

:: Ensure .streamlit/secrets.toml.example exists in staging
if not exist "%STAGING_DIR%\.streamlit" mkdir "%STAGING_DIR%\.streamlit" >nul 2>&1
if not exist "%STAGING_DIR%\.streamlit\secrets.toml.example" (
    echo # TRIPTOASIA DMC - STREAMLIT SECRETS CONFIGURATION TEMPLATE> "%STAGING_DIR%\.streamlit\secrets.toml.example"
    echo # Copy this file to .streamlit/secrets.toml and fill in your values.>> "%STAGING_DIR%\.streamlit\secrets.toml.example"
    echo # IMPORTANT: Never commit actual secrets.toml to GitHub!>> "%STAGING_DIR%\.streamlit\secrets.toml.example"
    echo.>> "%STAGING_DIR%\.streamlit\secrets.toml.example"
    echo [github]>> "%STAGING_DIR%\.streamlit\secrets.toml.example"
    echo token = "ghp_your_github_personal_access_token_here">> "%STAGING_DIR%\.streamlit\secrets.toml.example"
    echo repository = "salestriptoasia-creator/Triptoasia">> "%STAGING_DIR%\.streamlit\secrets.toml.example"
    echo branch = "main">> "%STAGING_DIR%\.streamlit\secrets.toml.example"
)

echo [OK] Project files copied and filtered successfully.
echo.

:: ----------------------------------------------------------------------------
:: 5. REPLACE DESTINATION WITH VALIDATED STAGING
:: ----------------------------------------------------------------------------
echo [STEP 4] Updating Final Destination Folder...

if not exist "%DEST_DIR%" mkdir "%DEST_DIR%" >nul 2>&1

robocopy "%STAGING_DIR%" "%DEST_DIR%" /MIR /NFL /NDL /NJH /NJS /nc /ns /np >nul 2>&1
if errorlevel 8 (
    echo [ERROR] Failed to copy staging to final destination: "%DEST_DIR%"
    goto :FAIL
)

if exist "%STAGING_DIR%" rmdir /S /Q "%STAGING_DIR%" >nul 2>&1
if not exist "%DEST_DIR%" (
    echo [ERROR] Failed to verify destination directory: "%DEST_DIR%"
    goto :FAIL
)

echo [OK] Destination folder updated: "%DEST_DIR%"
echo.

:: ----------------------------------------------------------------------------
:: 6. GENERATE UPLOAD SUMMARY & ZIP ARCHIVE VIA POWERSHELL
:: ----------------------------------------------------------------------------
echo [STEP 5] Generating Summary and ZIP Archive...

powershell -NoProfile -ExecutionPolicy Bypass -Command "& { $dest = '%DEST_DIR%'; $files = Get-ChildItem -Path $dest -Recurse -File | Where-Object { $_.Name -ne 'UPLOAD_SUMMARY.txt' }; $dirs = Get-ChildItem -Path $dest -Recurse -Directory; $bytes = ($files | Measure-Object -Property Length -Sum).Sum; $mb = [math]::Round($bytes / 1MB, 2); $kb = [math]::Round($bytes / 1KB, 1); $dt = Get-Date -Format 'dd-MM-yyyy HH:mm:ss'; $sum = @('============================================================================', '  TRIPTOASIA DMC - GITHUB UPLOAD PACKAGE SUMMARY', '============================================================================', '', ('Export Date & Time:        ' + $dt), ('Source Project Folder:     ' + '%SOURCE_DIR%'), ('Destination Upload Folder: ' + '%DEST_DIR%'), 'Target GitHub Repo:        https://github.com/salestriptoasia-creator/Triptoasia', 'Target Branch:             main', '', '----------------------------------------------------------------------------', 'FILE METRICS:', '----------------------------------------------------------------------------', ('Total Files Prepared:      ' + $files.Count), ('Total Directories:         ' + $dirs.Count), ('Total Uncompressed Size:   ' + $mb + ' MB (' + $kb + ' KB)'), '', '----------------------------------------------------------------------------', 'SECURITY & EXCLUSIONS APPLIED:', '----------------------------------------------------------------------------', '[EXCLUDED] SQLite Production Databases (*.db, *.sqlite, *.sqlite3)', '[EXCLUDED] Sensitive Secrets (.env, .streamlit/secrets.toml)', '[EXCLUDED] Personal Access Tokens, API Keys & Credentials', '[EXCLUDED] Python Cache (__pycache__, *.pyc, *.pyo)', '[EXCLUDED] Virtual Environments (.venv, venv, env)', '[EXCLUDED] Local Session, Browser Evidence & Temporary Logs (*.log, *.tmp)', '[INCLUDED] Safe Configuration Template (.streamlit/secrets.toml.example)', '[INCLUDED] Complete Application Source Code, Views, Models, Assets & Docs', '', '----------------------------------------------------------------------------', 'MANUAL GITHUB UPLOAD INSTRUCTIONS:', '----------------------------------------------------------------------------', '1. Open: https://github.com/salestriptoasia-creator/Triptoasia', '2. Click \"Add file\" -> \"Upload files\" (on the main branch).', '3. Open the local GITHUB_UPLOAD folder.', '4. Select all files and folders inside GITHUB_UPLOAD and drag them to GitHub.', '5. Enter commit message: \"Update TriptoAsia DMC Application\".', '6. Click \"Commit changes\".', '', 'Export Status: SUCCESS', '============================================================================'); $sum | Set-Content -Path '%SUMMARY_FILE%' -Encoding UTF8; $sum | Set-Content -Path '%ROOT_SUMMARY_FILE%' -Encoding UTF8; if (Test-Path '%ZIP_FILE%') { Remove-Item -Force '%ZIP_FILE%' }; Compress-Archive -Path '%DEST_DIR%\*' -DestinationPath '%ZIP_FILE%' -Force }"

if not exist "%ZIP_FILE%" (
    echo [ERROR] Failed to create ZIP archive: "%ZIP_FILE%"
    goto :FAIL
)

if not exist "%ROOT_SUMMARY_FILE%" (
    echo [ERROR] Failed to create summary file: "%ROOT_SUMMARY_FILE%"
    goto :FAIL
)

echo [OK] Summary and ZIP Archive created successfully.
echo.

:: ----------------------------------------------------------------------------
:: 7. COMPLETION SUMMARY
:: ----------------------------------------------------------------------------
echo ============================================================================
echo   TRIPTOASIA GITHUB UPLOAD PREPARATION COMPLETED SUCCESSFULLY!
echo ============================================================================
echo.
type "%ROOT_SUMMARY_FILE%"
echo.
echo The prepared files are ready in:
echo   "%DEST_DIR%"
echo.
echo Standalone ZIP archive:
echo   "%ZIP_FILE%"
echo.
echo Target GitHub Repository:
echo   https://github.com/salestriptoasia-creator/Triptoasia (Branch: main)
echo.

set "OPEN_EXPLORER=Y"
set /p "OPEN_EXPLORER=Do you want to open the GITHUB_UPLOAD folder now? (Y/N, default Y): "
if /i "%OPEN_EXPLORER%"=="" set "OPEN_EXPLORER=Y"
if /i "%OPEN_EXPLORER%"=="Y" (
    explorer.exe "%DEST_DIR%"
)

goto :END

:: ----------------------------------------------------------------------------
:: ERROR HANDLER
:: ----------------------------------------------------------------------------
:FAIL
echo.
echo ============================================================================
echo   [FAILED] GITHUB UPLOAD PREPARATION ENCOUNTERED AN ERROR!
echo ============================================================================
echo Please review the error message above.
if exist "%STAGING_DIR%" rmdir /S /Q "%STAGING_DIR%" >nul 2>&1
echo.
pause
exit /b 1

:END
endlocal
echo.
echo Press any key to exit . . .
pause >nul

