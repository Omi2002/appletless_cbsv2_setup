import os
import sys

# ── Folders ───────────────────────────────────────────────────────────────────
if getattr(sys, "frozen", False):                       # running as the built .exe
    BUNDLE_DIR = sys._MEIPASS                           # files packed inside the exe (temporary, read-only)
    APP_DIR = os.path.dirname(sys.executable)           # folder the .exe sits in (logs / output go here)
else:                                                   # running as: python main.py
    BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_DIR = BUNDLE_DIR

RESOURCES_DIR = os.path.join(BUNDLE_DIR, "resources")
LOG_DIR = APP_DIR
CONFIG_BACKUP_DIR = os.path.join(APP_DIR, "output")     # a copy of every generated config is kept here

# ── Bundled files ─────────────────────────────────────────────────────────────
CLIENT_SRC_DIR = os.path.join(RESOURCES_DIR, "AppletlessClient")
CONFIG_CREATOR_JAR = os.path.join(RESOURCES_DIR, "Config_Creator", "configFileCreator.jar")  # only used to read the key
JDK_INSTALLER_PATH = os.path.join(RESOURCES_DIR, "jdk-8u161-windows-i586.exe")               # OPTIONAL - see README

# ── Defaults shown at the prompts (every one can be edited while running) ─────
DEFAULT_PORT = 80                       # must be the same as appletless.port on the server
DEFAULT_SERVER_IP = "202.54.101.10"
DEFAULT_LOCAL_DRIVE = "D:\\"
INSTALL_DIR_WINDOWS = r"C:\CBS_V2\AppletlessClient"
INSTALL_DIR_LINUX = "/opt/cbs-client"
MIN_JAVA_MAJOR = 8                      # the client jar is compiled for Java 8
