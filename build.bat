@echo off
cd /d "%~dp0"
python -m pip install pyinstaller mss numpy pillow pystray opencv-python rapidocr-onnxruntime
if errorlevel 1 (
  echo.
  echo Install failed. Check your Python version with: python --version
  echo The text reader needs Python 3.12 or older.
  pause
  exit /b 1
)
python -m PyInstaller --noconsole --onefile --icon icon.ico --add-data "icon.ico;." --add-data "icon_template.png;." --add-data "kofi.png;." --hidden-import pystray._win32 --collect-all rapidocr_onnxruntime --collect-all onnxruntime --name Gujaboss gujaboss.py
if errorlevel 1 (
  echo.
  echo Build failed.
  pause
  exit /b 1
)
powershell -NoProfile -Command "$h=(Get-FileHash -Algorithm SHA256 'dist\Gujaboss.exe').Hash.ToLower(); ($h + '  Gujaboss.exe') | Set-Content -Encoding ascii 'dist\SHA256SUMS.txt'; Write-Host ''; Write-Host ('SHA-256: ' + $h)"
echo.
echo Done. Upload both files from the dist folder to the GitHub release:
echo   dist\Gujaboss.exe
echo   dist\SHA256SUMS.txt
pause
