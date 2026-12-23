@echo off
rem Drag a sprite folder onto this file to make a moving portrait that also talks.
if "%~1"=="" (set /p "DIR=Sprite folder: ") else set "DIR=%~1"
python "%~dp0worldkit.py" "%DIR%" --talk
pause
