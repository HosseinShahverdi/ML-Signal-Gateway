@echo off
REM Builds dist\PSB\PSB.exe on Windows (Python 3.11+). Releases are built automatically by GitHub Actions on tags vX.Y.Z.
cd /d %~dp0
pip install -r requirements-dev.txt
if "%PSB_API_URL%"=="" (
  echo PSB_API_URL is not set. Set it to the central API URL before building.
  exit /b 1
)
python -c "import json,os;json.dump({'api_url':os.environ['PSB_API_URL']},open('connection.json','w'))"
pyinstaller --noconfirm --windowed --name PSB --icon app\assets\logo.ico --add-data "app\assets;app\assets" --add-data "db;db" --add-data "connection.json;." --add-binary "%SystemRoot%\System32\vcruntime140.dll;." --add-binary "%SystemRoot%\System32\msvcp140.dll;." --add-binary "%SystemRoot%\System32\vcruntime140_1.dll;." --collect-submodules sklearn --hidden-import sklearn.utils._typedefs gateway.py
echo Done: dist\PSB\PSB.exe

for /f %%v in ('python -c "from app.core.engine import VERSION; print(VERSION)"') do set VER=%%v
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" (
  "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" /DMyAppVersion=%VER% installer.iss
  echo Installer: dist\PSB-Gateway-Setup-%VER%.exe
) else (
  echo Inno Setup 6 not found - skipped the installer ^(the exe folder is in dist\PSB^).
)
