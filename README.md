# CBS V2 Appletless Client Setup

Installs the appletless client (`ClientSideApplication.jar`) and starts it automatically and hidden.
Separate from the applet setup (no Firefox 50, no Java plugin settings).

## What it does
1. Checks Java (8 or newer). Optionally installs a bundled JDK 8 (see below).
2. Asks for the config details (Bank Code, Branch Code, IPs, drive) and creates the config file,
   or uses an existing one. System IP is auto-detected and editable.
3. Asks for the install folder and the port (default **80** - must equal `appletless.port` on the server).
4. Copies the client, writes `ClientSystemUrl.properties`, puts the config at the place the client reads it
   (`%USERPROFILE%\config.dat`), registers auto-start, starts the client and checks the port is listening.

Auto-start: Windows = scheduled task at user logon (hidden, runs as the user, because the client reads
`config.dat` from the user's profile). Linux = systemd service at boot.

## Build (Windows)
Needs Python 3.8+. In a NORMAL (non-admin) Command Prompt in this folder:

    build.bat

Result: `dist\CBS_Appletless_Setup.exe` (SHA-256 is printed - publish it with the file).
To bundle Java, copy `jdk-8u161-windows-i586.exe` into `resources\` before building (it is not stored in Git;
the exe becomes ~220 MB). Without it the exe is small and Java must already be on the PC.

## Run
Double-click the exe (it asks for Administrator permission) or: `python main.py` in an Administrator prompt.
Linux: `sudo python3 main.py`  (pip install pycryptodome first).

## Check it worked (Windows)
    schtasks /Query /TN CBS_V2_ClientApplication /V /FO LIST
    netstat -ano | findstr :80
    dir %USERPROFILE%\config.dat
Then sign out and in again: the port must be listening again, with no window shown.

## Uninstall
    CBS_Appletless_Setup.exe --uninstall
Stops the client and removes auto-start, the firewall rule and the install folder. `config.dat` is kept.

## Files
- `resources\AppletlessClient\`   client jar, Securitymanager7/8.jar, launchers (Securitymanager8 is installed as lib\Securitymanager.jar)
- `resources\Config_Creator\configFileCreator.jar`   only used to read the config key at run time
- Logs: `cbs_appletless.log` (next to the exe). Generated config copies: `output\`.

## New repo
    git init
    git add .
    git commit -m "CBS V2 appletless client setup"
    git branch -M main
    git remote add origin <your-repo-url>
    git push -u origin main
