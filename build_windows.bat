@echo off
REM Builds dist\MLSignalGateway (admin console). Run from a Windows machine with Python 3.11+.
cd /d %~dp0
pip install -r requirements-dev.txt
pyinstaller --noconfirm --windowed --name MLSignalGateway --icon app\assets\logo.ico --add-data "app\assets;app\assets" --add-data "db;db" --collect-submodules sklearn gateway.py
