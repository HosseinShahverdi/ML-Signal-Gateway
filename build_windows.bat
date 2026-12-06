@echo off
REM Builds dist\PSB\PSB.exe on Windows (Python 3.11+). Releases are built automatically by GitHub Actions on tags vX.Y.Z.
cd /d %~dp0
pip install -r requirements-dev.txt
pyinstaller --noconfirm --windowed --name PSB --icon app\assets\logo.ico --add-data "app\assets;app\assets" --add-data "db;db" --collect-submodules sklearn --hidden-import sklearn.utils._typedefs gateway.py
echo Done: dist\PSB\PSB.exe
