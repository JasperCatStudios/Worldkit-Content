@echo off
rem Run this once. It needs Python from python.org.
python -m pip install pillow numpy opencv-python onnxruntime
python "%~dp0get_model.py"
pause
