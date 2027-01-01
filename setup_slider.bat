@echo off
cd /d "%~dp0"
python -m pip install -q pillow
python -X utf8 setup_slider.py
pause
