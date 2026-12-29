@echo off
cd /d "%~dp0"
py -3 -m venv .venv || exit /b 1
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || exit /b 1
python -m unittest discover -s tests -v || exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_engine.ps1 || exit /b 1
python -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all keyring --collect-all jwt --collect-all cryptography --add-data "assets;assets" --name PROJECT-OMNI app.py || exit /b 1
echo Ready: dist\PROJECT-OMNI.exe
pause
