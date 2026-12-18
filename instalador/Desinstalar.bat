@echo off
rem Usa el desinstalador de la copia instalada (sabe si VB-Cable lo instalamos nosotros); si no, el de esta carpeta.
set "INST=%LOCALAPPDATA%\Programs\DS4WirelessAudio\desinstalar.ps1"
if exist "%INST%" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%INST%"
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0desinstalar.ps1"
)
