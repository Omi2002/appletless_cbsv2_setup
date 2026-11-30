"""Appletless needs Java 8 or newer to run the client jar. Optionally installs a bundled JDK."""
import glob
import os
import shutil
import subprocess

import config
from app.common import IS_WINDOWS, ask_yes_no

if IS_WINDOWS:
    import ctypes
    import winreg
    ENV_KEY = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"


def java_major(version):
    """'1.8.0_161' -> 8   '17.0.2' -> 17   '1.7.0_80' -> 7"""
    if not version:
        return 0
    parts = version.replace("_", ".").replace("-", ".").split(".")
    try:
        n = int(parts[0])
        return int(parts[1]) if n == 1 and len(parts) > 1 else n
    except ValueError:
        return 0


def check_java():
    """Returns (installed, version, java_home)."""
    java_home = os.environ.get("JAVA_HOME")
    java_exe = None
    if java_home:
        candidate = os.path.join(java_home, "bin", "java.exe" if IS_WINDOWS else "java")
        if os.path.exists(candidate):
            java_exe = candidate
    if not java_exe:
        java_exe = shutil.which("java")
    if not java_exe:
        return False, None, java_home
    try:
        r = subprocess.run([java_exe, "-version"], stderr=subprocess.PIPE, stdout=subprocess.PIPE)
        lines = r.stderr.decode(errors="ignore").splitlines()
        line = next((l for l in lines if 'version "' in l), lines[0])     # skip "Picked up JAVA_TOOL_OPTIONS"
        return True, line.split('"')[1], java_home
    except Exception:
        return True, None, java_home


def _find_jdk8_path():
    for pattern in (r"C:\Program Files (x86)\Java\jdk1.8*", r"C:\Program Files\Java\jdk1.8*",
                    r"C:\Program Files\OpenLogic\jdk-8*", r"C:\Program Files\Eclipse Adoptium\jdk-8*"):
        matches = sorted(glob.glob(pattern))
        if matches:
            return matches[-1]
    return None


def _set_java_home():
    """JAVA_HOME + JDK first on the machine PATH, written to the registry (no 1024-character limit)."""
    jdk_path = _find_jdk8_path()
    if not jdk_path:
        print("  ⚠️  JDK folder not found after install - JAVA_HOME not set.")
        return False
    jdk_bin = os.path.join(jdk_path, "bin")
    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ENV_KEY, 0, winreg.KEY_READ | winreg.KEY_WRITE)
    try:
        winreg.SetValueEx(key, "JAVA_HOME", 0, winreg.REG_SZ, jdk_path)
        current, _ = winreg.QueryValueEx(key, "Path")
        parts = [p for p in current.split(";") if p and p.lower().rstrip("\\") != jdk_bin.lower().rstrip("\\")]
        parts.insert(0, jdk_bin)
        winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, ";".join(parts))
    finally:
        winreg.CloseKey(key)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)
    os.environ["JAVA_HOME"] = jdk_path
    os.environ["PATH"] = jdk_bin + ";" + os.environ.get("PATH", "")
    print(f"  ✓ JAVA_HOME set to {jdk_path}")
    return True


def ensure_java():
    """Returns (ok, version). Installs the bundled JDK only if one was packed into the build."""
    installed, version, _ = check_java()
    if installed and java_major(version) >= config.MIN_JAVA_MAJOR:
        print(f"  ✓ Java {version} found.")
        return True, version

    found = f"Java {version} found, but" if installed else "Java was not found, and"
    if IS_WINDOWS and os.path.exists(config.JDK_INSTALLER_PATH):
        print(f"  {found} Java {config.MIN_JAVA_MAJOR} or newer is required.")
        if not ask_yes_no("Install the bundled JDK 8 now?"):
            return False, version
        r = subprocess.run([config.JDK_INSTALLER_PATH, "/s"])
        if r.returncode != 0:
            print(f"  ⚠️  JDK installer failed (exit code {r.returncode}).")
            return False, version
        _set_java_home()
        installed, version, _ = check_java()
        ok = installed and java_major(version) >= config.MIN_JAVA_MAJOR
        print(f"  ✓ Java {version} installed." if ok else "  ⚠️  Java still not usable after install.")
        return ok, version

    print(f"  ⚠️  {found} Java {config.MIN_JAVA_MAJOR} or newer is required.")
    print("     Install Java 8 or newer and run this again "
          "(or rebuild with the JDK installer in resources - see README).")
    return False, version
