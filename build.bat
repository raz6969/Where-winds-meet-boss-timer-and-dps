@echo off
cd /d "%~dp0"
python -m pip install pyinstaller mss numpy pillow pystray rapidocr-onnxruntime
if errorlevel 1 (
  echo.
  echo Install failed. Check your Python version with: python --version
  echo The text reader needs Python 3.12 or older.
  pause
  exit /b 1
)
python -m PyInstaller --noconsole --onefile --icon icon.ico --add-data "icon.ico;." --add-data "icon_template.png;." --add-data "kofi.png;." --hidden-import pystray._win32 --collect-all rapidocr_onnxruntime --collect-all onnxruntime --name Gujaboss gujaboss.py
pause
