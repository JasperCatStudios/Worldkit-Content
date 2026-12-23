@echo off
rem Drag a sprite folder onto this file.
if "%~1"=="" (set /p "DIR=Sprite folder: ") else set "DIR=%~1"
python "%~dp0animate.py" "%DIR%"
pause
