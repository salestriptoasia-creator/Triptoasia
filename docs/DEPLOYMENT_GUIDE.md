# TRIPTOASIA DMC - MULTI-PLATFORM DEPLOYMENT GUIDE

This document provides production deployment instructions for the TriptoAsia DMC platform across local Windows PCs, hosted servers, Streamlit Community Cloud, and GitHub-based CI/CD workflows.

---

## 1. Local Windows PC Deployment

### System Requirements
- Windows 10 / 11 or Windows Server 2019+
- Python 3.10+ (Python 3.12 recommended)
- Git for Windows

### Automated Launcher Setup
1. Extract or clone the project to your desired directory (e.g., `C:\Triptoasia`).
2. Run `run_app.bat` to launch the application. The batch script automatically sets the current directory, starts the Streamlit daemon on port 6501, and opens your default browser.
3. To configure autostart on Windows startup:
   - Press `Win + R`, type `shell:startup`, and press Enter.
   - Right-click and create a shortcut pointing to `run_app.bat`.

---

## 2. Streamlit Community Cloud Deployment

1. Fork or push the project to the repository: `https://github.com/salestriptoasia-creator/Triptoasia` (branch: `main`).
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/).
3. Click **New app** and select:
   - **Repository:** `salestriptoasia-creator/Triptoasia`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. In **App settings** → **Secrets**, configure:
   ```toml
   [github]
   token = "ghp_your_token_here"
   repository = "salestriptoasia-creator/Triptoasia"
   branch = "main"

   [security]
   admin_passcode = "your_secure_passcode"
   ```
5. Click **Deploy!**

---

## 3. GitHub-Based CI/CD & Auto-Deployment

The application features built-in direct synchronization with GitHub using the GitHub Git Data API (`views/github_sync.py` & `github_sync_engine.py`).

### Workflow:
1. Make changes or updates within the local application.
2. Navigate to **Developer Tools → Project Export & GitHub Sync**.
3. Verify pending changes in the **File Change Detection** matrix.
4. Click **UPLOAD / SYNC TO GITHUB** to commit and push changes in a single atomic commit.
5. If paired with Streamlit Cloud or an auto-deploy webhook on GitHub, the live production application automatically rebuilds with zero downtime.

---

## 4. Environment Variables & Secrets Configuration

All sensitive settings must be placed in `.streamlit/secrets.toml` or OS environment variables. Never commit credentials to version control.

| Setting | Location | Description |
|---|---|---|
| `github.token` | `secrets.toml` or `GITHUB_TOKEN` | GitHub Personal Access Token (with `repo` or `Contents: Read & Write` scope) |
| `github.repository` | `secrets.toml` | Target repo (`salestriptoasia-creator/Triptoasia`) |
| `github.branch` | `secrets.toml` | Target branch (`main`) |
| `security.admin_passcode` | `secrets.toml` | Master passcode for developer tools |

---

## 5. SQLite Database Management & Backup

### Database Location
The primary database file is `triptoasia.db` located at the root of the project directory.

### Backup Strategy
1. **Automated Daily File Copy:**
   Create a scheduled task on Windows:
   ```powershell
   Copy-Item "E:\0 Prexa\QUICK TRIPTOASIA\triptoasia.db" -Destination "D:\Backups\triptoasia_$(Get-Date -Format 'yyyyMMdd').db"
   ```
2. **Master Sheets Excel Export:**
   Go to **🗂️ 10 Master Sheets & Rates** and click **Export All 10 Masters to Excel (.xlsx)** for an instant portable offline backup of all catalogs and rates.
3. **Restoration:**
   To restore from a backup, stop Streamlit, replace `triptoasia.db` with the backup file, and restart Streamlit.

---

## 6. Security & Hardening Checklist

- [x] `.gitignore` excludes `triptoasia.db`, `.env`, `secrets.toml`, and cache folders.
- [x] Project Export ZIP generator filters out database files and credentials.
- [x] GitHub Sync uses fine-grained Personal Access Tokens over HTTPS.
- [x] Input validation prevents path traversal during file scanning.
