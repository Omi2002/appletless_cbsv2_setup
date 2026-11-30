@echo off
REM Builds dist\CBS_Appletless_Setup.exe  -  run from a NORMAL (non-admin) Command Prompt
REM in the project folder.

echo [1/4] Checking resources...
if not exist "resources\AppletlessClient\ClientSideApplication.jar"   (echo MISSING: resources\AppletlessClient\ClientSideApplication.jar & goto :fail)
if not exist "resources\AppletlessClient\Securitymanager8.jar"        (echo MISSING: resources\AppletlessClient\Securitymanager8.jar & goto :fail)
if not exist "resources\AppletlessClient\ClientApplicationLaunch.bat" (echo MISSING: resources\AppletlessClient\ClientApplicationLaunch.bat & goto :fail)
if not exist "resources\Config_Creator\configFileCreator.jar"         (echo MISSING: resources\Config_Creator\configFileCreator.jar & goto :fail)
if exist "resources\jdk-8u161-windows-i586.exe" (echo        JDK installer found - it WILL be bundled ^(larger exe^)) else (echo        No JDK installer in resources - exe stays small, Java must already be on the PC)

echo [2/4] Installing build tools...
python -m pip install --quiet -r requirements.txt || goto :fail

echo [3/4] Cleaning old build...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q CBS_Appletless_Setup.spec 2>nul

echo [4/4] Building...
python -m PyInstaller --onefile --console --uac-admin --add-data "resources;resources" --name CBS_Appletless_Setup main.py || goto :fail

echo.
echo ===== BUILD OK =====
dir dist\CBS_Appletless_Setup.exe
echo SHA-256 (publish this next to the exe):
certutil -hashfile dist\CBS_Appletless_Setup.exe SHA256
pause
exit /b 0

:fail
echo.
echo ===== BUILD FAILED - see the message above =====
pause
exit /b 1
