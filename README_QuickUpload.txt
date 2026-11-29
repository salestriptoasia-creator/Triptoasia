============================================================================
TRIPTOASIA DMC - QUICK GITHUB UPLOAD INSTRUCTIONS
============================================================================

1. PURPOSE:
-----------
The 'quickupload.bat' script automatically collects and packages all 
clean, production-ready source code files of the TriptoAsia DMC application 
into a dedicated folder ('GITHUB_UPLOAD') and generates a standalone ZIP archive 
('TriptoAsia_GitHub_Upload.zip') ready for manual upload to GitHub.

It strictly excludes:
- Local database files (*.db, *.sqlite)
- Secret credentials (.env, secrets.toml)
- Personal Access Tokens (PAT)
- Python cache files (__pycache__, *.pyc)
- Virtual environments (.venv, venv)
- Temporary log and session files

Target Repository:
https://github.com/salestriptoasia-creator/Triptoasia
Branch: main


2. HOW TO RUN:
--------------
Simply double-click:
  quickupload.bat

The script will:
a) Validate that the source project directory and 'app.py' exist.
b) Create a fresh, clean 'GITHUB_UPLOAD' folder containing all eligible files.
c) Generate 'TriptoAsia_GitHub_Upload.zip'.
d) Generate 'UPLOAD_SUMMARY.txt' with detailed metrics.
e) Prompt to open the 'GITHUB_UPLOAD' folder in Windows Explorer.


3. CONFIGURING SOURCE DIRECTORY (IF MOVED):
-------------------------------------------
By default, 'quickupload.bat' automatically detects the folder where it is 
located (%~dp0), which is:
  E:\0 Prexa\QUICK TRIPTOASIA

If you ever move the batch file or run it from another drive or folder, 
open 'quickupload.bat' in Notepad and adjust line 23:
  set "SOURCE_DIR=E:\0 Prexa\QUICK TRIPTOASIA"


4. MANUAL UPLOAD TO GITHUB (STEP-BY-STEP):
------------------------------------------
Step 1: Open your web browser and go to:
        https://github.com/salestriptoasia-creator/Triptoasia

Step 2: Ensure you are on the 'main' branch.

Step 3: Click the "Add file" button (top right of file list) and select 
        "Upload files".

Step 4: Open your local 'GITHUB_UPLOAD' folder:
        E:\0 Prexa\QUICK TRIPTOASIA\GITHUB_UPLOAD

Step 5: Select all files and folders inside 'GITHUB_UPLOAD' (press Ctrl+A) 
        and drag them into the GitHub upload area in your browser.

Step 6: In the commit message box at the bottom, enter:
        Update TriptoAsia DMC Application

Step 7: Click the green "Commit changes" button.

All files are now live and synchronized on GitHub!


============================================================================
© 2026 TriptoAsia DMC Co., Ltd. • Bangkok, Thailand & Rajkot, India.
============================================================================
