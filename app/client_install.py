r"""
Installs the appletless client and makes it start automatically and silently.

What ClientSideApplication.jar does (read from the jar):
  * starts a small local web server on `appletless.port` (code default 80), path /cbsv2
  * reads config.dat from the USER's home folder:
        Windows: %USERPROFILE%\config.dat          Linux: /home/<logname>/config.dat
So:
  * Windows - started hidden when a user logs on, running as that user (not SYSTEM)
  * Linux   - systemd service at boot; `logname` fails without a login terminal, so the
              service gets a small `logname` shim that returns the chosen user.
"""
import datetime
import getpass
import os
import shutil
import subprocess
import time
from xml.sax.saxutils import escape

import config
from app.common import IS_WINDOWS, ask, ask_yes_no, port_open, v_port, wait_for_port

TASK_NAME = "CBS_V2_ClientApplication"
SERVICE_NAME = "cbs-client"
FIREWALL_RULE = "CBS V2 appletless client"


def _run(cmd, **_ignored):
    """Run an external command; a missing program (no systemctl / powershell) is a failure, not a crash."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True)
    except OSError as e:
        return subprocess.CompletedProcess(cmd, 127, "", str(e))


def security_jar_for(java_version):
    return "Securitymanager7.jar" if (java_version or "").startswith("1.7") else "Securitymanager8.jar"


def default_install_dir():
    return config.INSTALL_DIR_WINDOWS if IS_WINDOWS else config.INSTALL_DIR_LINUX


# ── inputs ───────────────────────────────────────────────────────────────────

def collect_install_settings():
    print("\n  ── Appletless client settings (Enter = accept value in [ ]) ───")
    install_dir = os.path.abspath(ask("Install folder", default=default_install_dir()))

    port = None
    while port is None:
        candidate = int(ask("Appletless port (must be the same as appletless.port on the server)",
                            default=str(config.DEFAULT_PORT), validator=v_port))
        if port_open(candidate):
            print(f"     Port {candidate} is in use - possibly an earlier install of this client, or another program.")
            if ask_yes_no("Stop the existing client and continue?"):
                stop_client()
                time.sleep(2)
            if port_open(candidate):
                print(f"     Port {candidate} is still in use. Stop that program or choose another port.")
                continue
        port = candidate

    owner = None
    if IS_WINDOWS:
        home_dir = ask("User profile folder where config.dat is stored", default=os.path.expanduser("~"))
    else:
        owner = ask("Linux user whose /home/<user> holds config.dat",
                    default=os.environ.get("SUDO_USER") or getpass.getuser())
        home_dir = f"/home/{owner}"
    return {"install_dir": install_dir, "port": port, "home_dir": home_dir, "owner": owner}


def describe(s):
    return [f"Install folder       : {s['install_dir']}",
            f"Port                 : {s['port']}",
            f"config.dat placed in : {os.path.join(s['home_dir'], 'config.dat')}",
            "Starts               : hidden, every time a user logs on" if IS_WINDOWS
            else "Starts               : at every boot (systemd service, root)"]


# ── files ────────────────────────────────────────────────────────────────────

def copy_client_files(install_dir, port, sm_jar, src_dir=None):
    src = src_dir or config.CLIENT_SRC_DIR
    launcher = "ClientApplicationLaunch.bat" if IS_WINDOWS else "run-client.sh"
    for needed in ("ClientSideApplication.jar", sm_jar, launcher):
        if not os.path.exists(os.path.join(src, needed)):
            raise FileNotFoundError(f"Missing in {src}: {needed}")

    os.makedirs(os.path.join(install_dir, "lib"), exist_ok=True)
    shutil.copy2(os.path.join(src, "ClientSideApplication.jar"), install_dir)
    shutil.copy2(os.path.join(src, sm_jar), os.path.join(install_dir, "lib", "Securitymanager.jar"))   # name the jar expects

    if IS_WINDOWS:
        shutil.copy2(os.path.join(src, launcher), install_dir)
    else:
        target = os.path.join(install_dir, launcher)
        with open(os.path.join(src, launcher), "rb") as f:
            data = f.read().replace(b"\r\n", b"\n")                  # Linux needs LF line endings
        with open(target, "wb") as f:
            f.write(data)
        os.chmod(target, 0o755)

    props = os.path.join(install_dir, "ClientSystemUrl.properties")
    if os.path.exists(props):
        shutil.copy2(props, props + ".bak-" + datetime.datetime.now().strftime("%Y%m%d%H%M%S"))
    with open(props, "w", encoding="utf-8", newline="\n") as f:
        f.write("# CBS V2 appletless client - written by the installer\n"
                "# appletless.port must be the same as appletless.port in the server's repinfo.properties\n"
                f"appletless.port={port}\n")
    return props


def place_config(config_src, home_dir, owner=None):
    """Copy the config to <home>/config.dat - the name and place the client reads."""
    os.makedirs(home_dir, exist_ok=True)
    dest = os.path.join(home_dir, "config.dat")
    if os.path.exists(dest):                                           # never overwrite silently
        shutil.copy2(dest, dest + ".bak-" + datetime.datetime.now().strftime("%Y%m%d%H%M%S"))
    shutil.copy2(config_src, dest)
    if owner and not IS_WINDOWS:
        shutil.chown(dest, user=owner)
    return dest


# ── Windows: hidden start at logon ───────────────────────────────────────────

TASK_XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>CBS V2 appletless client application - starts hidden when a user logs on</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <GroupId>S-1-5-32-545</GroupId>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>true</Hidden>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>wscript.exe</Command>
      <Arguments>//B //Nologo "@@VBS@@"</Arguments>
      <WorkingDirectory>@@DIR@@</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"""


def build_task_xml(install_dir):
    vbs = os.path.join(install_dir, "start_hidden.vbs")
    return TASK_XML.replace("@@VBS@@", escape(vbs)).replace("@@DIR@@", escape(install_dir))


def build_vbs(install_dir):
    launcher = os.path.join(install_dir, "ClientApplicationLaunch.bat")
    # window style 0 = hidden; True = wait (keeps the task "running" while the client runs)
    return ('Set sh = CreateObject("WScript.Shell")\r\n'
            f'sh.CurrentDirectory = "{install_dir}"\r\n'
            f'sh.Run Chr(34) & "{launcher}" & Chr(34), 0, True\r\n')


def _kill_client_windows():
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*ClientSideApplication.jar*' } "
          "| ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    _run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)


def _register_windows(install_dir, port):
    with open(os.path.join(install_dir, "start_hidden.vbs"), "w", newline="") as f:
        f.write(build_vbs(install_dir))
    xml_path = os.path.join(install_dir, "cbs_client_task.xml")
    with open(xml_path, "w", encoding="utf-16") as f:                  # Task Scheduler expects UTF-16
        f.write(build_task_xml(install_dir))
    r = _run(["schtasks", "/Create", "/TN", TASK_NAME, "/XML", xml_path, "/F"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"     {(r.stdout + r.stderr).strip()}")
        return False
    # local-only firewall rule so Windows does not pop up an "allow access" box for the listener
    _run(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={FIREWALL_RULE}"], capture_output=True)
    _run(["netsh", "advfirewall", "firewall", "add", "rule", f"name={FIREWALL_RULE}", "dir=in",
                    "action=allow", "protocol=TCP", f"localport={port}", "remoteip=127.0.0.1", "profile=any"],
                   capture_output=True)
    return True


def _start_windows():
    return _run(["schtasks", "/Run", "/TN", TASK_NAME], capture_output=True).returncode == 0


# ── Linux: systemd service ───────────────────────────────────────────────────

UNIT = """[Unit]
Description=CBS V2 appletless client application
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=@@DIR@@
Environment=PATH=@@DIR@@/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
ExecStart=/bin/bash @@DIR@@/run-client.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""


def write_logname_shim(install_dir, owner):
    """The client runs `logname` to find /home/<user>; with no login terminal that command fails."""
    shim_dir = os.path.join(install_dir, "bin")
    os.makedirs(shim_dir, exist_ok=True)
    shim = os.path.join(shim_dir, "logname")
    with open(shim, "w", newline="\n") as f:
        f.write(f"#!/bin/sh\necho {owner}\n")
    os.chmod(shim, 0o755)
    return shim


def _register_linux(install_dir, owner):
    if not shutil.which("systemctl"):
        print("     systemctl not found - cannot create the boot service on this system.")
        return False
    write_logname_shim(install_dir, owner)
    with open(f"/etc/systemd/system/{SERVICE_NAME}.service", "w") as f:
        f.write(UNIT.replace("@@DIR@@", install_dir))
    _run(["systemctl", "daemon-reload"], capture_output=True)
    return _run(["systemctl", "enable", SERVICE_NAME], capture_output=True).returncode == 0


def _start_linux():
    return _run(["systemctl", "restart", SERVICE_NAME], capture_output=True).returncode == 0


# ── start / stop / install / uninstall ───────────────────────────────────────

def stop_client():
    if IS_WINDOWS:
        _run(["schtasks", "/End", "/TN", TASK_NAME], capture_output=True)
        _kill_client_windows()
    else:
        _run(["systemctl", "stop", SERVICE_NAME], capture_output=True)


def install(settings, config_src, java_version):
    """Returns a results dict. Steps are independent so one warning does not hide the others."""
    r = {"files": False, "config_dat": None, "autostart": False, "started": False, "listening": False}
    d, port = settings["install_dir"], settings["port"]

    try:
        copy_client_files(d, port, security_jar_for(java_version))
        r["files"] = True
        print(f"  ✓ Client files installed in {d}")
    except Exception as e:
        print(f"  ⚠️  Could not install client files: {e}")
        return r

    try:
        r["config_dat"] = place_config(config_src, settings["home_dir"], settings["owner"])
        print(f"  ✓ config.dat placed: {r['config_dat']}")
    except Exception as e:
        print(f"  ⚠️  Could not place config.dat: {e}")

    r["autostart"] = _register_windows(d, port) if IS_WINDOWS else _register_linux(d, settings["owner"])
    print("  ✓ Auto-start registered." if r["autostart"] else "  ⚠️  Auto-start could not be registered.")

    if r["autostart"]:
        r["started"] = _start_windows() if IS_WINDOWS else _start_linux()
        r["listening"] = wait_for_port(port)
        if r["listening"]:
            print(f"  ✓ Client is running and listening on port {port}.")
        else:
            print(f"  ⚠️  Client did not open port {port} within 25 seconds.")
            print("     It starts automatically at the next logon" if IS_WINDOWS else
                  "     Check:  systemctl status cbs-client")
    return r


def uninstall(install_dir):
    stop_client()
    if IS_WINDOWS:
        _run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True)
        _run(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={FIREWALL_RULE}"],
                       capture_output=True)
    else:
        _run(["systemctl", "disable", SERVICE_NAME], capture_output=True)
        try:
            os.remove(f"/etc/systemd/system/{SERVICE_NAME}.service")
        except OSError:
            pass
        _run(["systemctl", "daemon-reload"], capture_output=True)
    shutil.rmtree(install_dir, ignore_errors=True)
    return not os.path.exists(install_dir)
