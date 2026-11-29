@echo off
cd /d "%~dp0"
setlocal enabledelayedexpansion
title TriptoAsia DMC - GitHub & Streamlit Cloud Deployer
color 0B

echo ========================================================================
echo   TRIPTOASIA DMC - GITHUB & STREAMLIT COMMUNITY CLOUD DEPLOYMENT
echo ========================================================================
echo.

:: 1. Check Git
where git >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Git is not installed or not in your system PATH.
    echo Please install Git from https://git-scm.com/download/win and rerun this script.
    echo.
    pause
    exit /b 1
)

:: 2. Check and Initialize Git Repository
if not exist ".git" (
    echo [*] Initializing local Git repository...
    git init -b main
    echo [OK] Git repository initialized.
) else (
    echo [*] Git repository already initialized.
)
echo.

:: 3. Configure Remote Repository URL
git remote get-url origin >nul 2>nul
if %errorlevel% equ 0 (
    for /f "delims=" %%u in ('git remote get-url origin') do set CURRENT_REMOTE=%%u
    echo [*] Current GitHub Remote Origin: !CURRENT_REMOTE!
    set /p CHANGE_REMOTE="Do you want to use this repository? (Y/N) [Default: Y]: "
    if /i "!CHANGE_REMOTE!"=="N" (
        set /p REPO_URL="Enter your new GitHub Repository URL (e.g. https://github.com/user/repo.git): "
        if not "!REPO_URL!"=="" (
            git remote set-url origin !REPO_URL!
            echo [OK] Remote URL updated to !REPO_URL!
        )
    )
) else (
    echo [*] No GitHub remote configured yet.
    echo.
    echo 1. Go to https://github.com/new and create a new repository (e.g. triptoasia-dmc)
    echo 2. Copy the repository HTTPS URL (e.g. https://github.com/username/triptoasia-dmc.git)
    echo.
    set /p REPO_URL="Enter your GitHub Repository URL: "
    if "!REPO_URL!"=="" (
        echo [ERROR] Repository URL cannot be empty.
        pause
        exit /b 1
    )
    git remote add origin !REPO_URL!
    echo [OK] Remote origin added.
)
echo.

:: 4. Stage and Commit Files
echo [*] Staging files for deployment (app.py, models, views, requirements.txt, database)...
git add .
git status --short
echo.

set /p COMMIT_MSG="Enter commit message (Press Enter for default: 'Deploy TriptoAsia DMC Streamlit App'): "
if "!COMMIT_MSG!"=="" set COMMIT_MSG=Deploy TriptoAsia DMC Streamlit App

git commit -m "!COMMIT_MSG!" >nul 2>nul
if %errorlevel% neq 0 (
    echo [*] No new changes to commit, or commit already up to date.
) else (
    echo [OK] Changes committed successfully.
)
echo.

:: 5. Ensure Main Branch & Push to GitHub
echo [*] Setting main branch...
git branch -M main

echo [*] Pushing files to GitHub repository...
echo Note: If prompted, log in with your GitHub credentials or Personal Access Token.
echo.
git push -u origin main
if %errorlevel% neq 0 (
    echo.
    echo [!] Push failed. Trying force push or checking if remote has existing commits...
    set /p RETRY_FORCE="Do you want to force push to main? (Y/N) [Default: N]: "
    if /i "!RETRY_FORCE!"=="Y" (
        git push -u origin main --force
    ) else (
        echo.
        echo [NOTICE] Please verify your GitHub permissions or resolve branch conflicts.
        pause
        exit /b 1
    )
)

echo.
echo ========================================================================
echo   SUCCESS! YOUR CODE IS NOW LIVE ON GITHUB!
echo ========================================================================
echo.
echo NEXT STEP: Deploy on Streamlit Community Cloud (100%% Free):
echo.
echo   1. Visit Streamlit Cloud: https://share.streamlit.io
echo   2. Sign in with your GitHub account.
echo   3. Click "New app".
echo   4. Select your repository: (the one pushed above)
echo   5. Branch: main
echo   6. Main file path: app.py
echo   7. Click "Deploy!"
echo.
echo Your TriptoAsia DMC app will be live on a public URL in 1-2 minutes!
echo ========================================================================
echo.

set /p OPEN_BROWSER="Open share.streamlit.io in your browser now? (Y/N) [Default: Y]: "
if /i not "!OPEN_BROWSER!"=="N" (
    start https://share.streamlit.io
)

echo.
pause
