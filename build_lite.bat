@echo off
cd /d "%~dp0"
python -m pip install -r requirements_lite.txt
if errorlevel 1 (
  echo.
  echo Install failed. Check your Python version with: python --version
  pause
  exit /b 1
)
python -m PyInstaller --noconsole --onefile --icon icon.ico --add-data "icon.ico;." --add-data "icon_template.png;." --add-data "kofi.png;." --hidden-import pystray._win32 --name GujabossLite gujaboss_lite.py
if errorlevel 1 (
  echo.
  echo Build failed.
  pause
  exit /b 1
)
powershell -NoProfile -Command "$h=(Get-FileHash -Algorithm SHA256 'dist\GujabossLite.exe').Hash.ToLower(); ($h + '  GujabossLite.exe') | Set-Content -Encoding ascii 'dist\SHA256SUMS-Lite.txt'; Write-Host ''; Write-Host ('SHA-256: ' + $h)"
echo.
echo Done. Upload both files from the dist folder to the GitHub release:
echo   dist\GujabossLite.exe
echo   dist\SHA256SUMS-Lite.txt
pause
