@echo off
setlocal

cd /d "%~dp0"

echo [1/4] Verification de Python...
python --version >nul 2>&1
if errorlevel 1 (
  echo Python n'est pas installe ou non disponible dans PATH.
  echo Installe Python 3.10+ puis relance ce script.
  pause
  exit /b 1
)

echo [2/4] Verification de l'environnement virtuel...
if not exist ".venv\Scripts\activate.bat" (
  echo Creation de l'environnement virtuel .venv ...
  python -m venv .venv
  if errorlevel 1 (
    echo Echec lors de la creation de l'environnement virtuel.
    pause
    exit /b 1
  )
)

echo [3/4] Activation de l'environnement et installation des dependances...
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Echec lors de l'installation des dependances.
  pause
  exit /b 1
)

echo [4/4] Lancement de l'application OCR sur http://127.0.0.1:5059
python app.py

endlocal
