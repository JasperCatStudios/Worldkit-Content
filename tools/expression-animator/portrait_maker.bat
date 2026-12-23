@echo off
rem Drag a folder with expression pictures onto this file. A page opens where you see the moving portrait and can mend it.
if "%~1"=="" (set /p "DIR=Folder with the pictures: ") else set "DIR=%~1"
python "%~dp0portrait_maker.py" "%DIR%"
if errorlevel 1 pause
