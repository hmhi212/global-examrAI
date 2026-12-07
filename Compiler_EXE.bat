@echo off
title Compilation GlobalExam Studio (.EXE)
color 0A
cd /d "%~dp0"

echo ========================================================
echo      COMPILATION DE GLOBALEXAM STUDIO EN .EXE
echo ========================================================
echo.

python --version >nul 2>&1
if %errorlevel% equ 0 (
    set PY_CMD=python
    goto :build
)

py --version >nul 2>&1
if %errorlevel% equ 0 (
    set PY_CMD=py
    goto :build
)

echo [ERREUR] Python n'est pas installe ou introuvable dans le PATH.
pause
exit /b

:build
echo [1/3] Verification et installation des bibliotheques...
%PY_CMD% -m pip install --upgrade pip >nul 2>&1
%PY_CMD% -m pip install pyinstaller customtkinter playwright google-genai pydantic

echo.
echo [2/3] Compilation en cours (creation de GlobalExam_Studio.exe)...
%PY_CMD% -m PyInstaller --noconfirm --onefile --windowed --name "GlobalExam_Studio" --collect-all customtkinter --collect-all playwright globalexam_bot.py

echo.
echo [3/3] Nettoyage des fichiers temporaires...
rmdir /s /q build >nul 2>&1
del /q GlobalExam_Studio.spec >nul 2>&1

echo.
echo ========================================================
echo  SUCCES ! Votre executable est pret dans :
echo  dist\GlobalExam_Studio.exe
echo ========================================================
pause