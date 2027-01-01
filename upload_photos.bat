@echo off
cd /d "%~dp0"
python -m pip install -q pillow pillow-heif
python import_drive.py
pause
