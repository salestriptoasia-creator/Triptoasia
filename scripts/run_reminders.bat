@echo off
cd /d "%~dp0\.."
echo Running TriptoAsia DMC Daily Vendor Reconfirmation Reminder Scheduler...
python reminder_scheduler.py --run-once
if %errorlevel% equ 9009 (
    py reminder_scheduler.py --run-once
)
