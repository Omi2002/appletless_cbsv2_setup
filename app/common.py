import ctypes
import datetime
import ipaddress
import json
import os
import re
import socket
import sys
import time

import config

IS_WINDOWS = sys.platform == "win32"


# ── logging ──────────────────────────────────────────────────────────────────
def log(entry):
    try:
        entry = dict(entry, timestamp=datetime.datetime.now().isoformat(timespec="seconds"),
                     machine=socket.gethostname())
        with open(os.path.join(config.LOG_DIR, "cbs_appletless.log"), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass


# ── system helpers ───────────────────────────────────────────────────────────
def is_admin():
    if IS_WINDOWS:
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return os.geteuid() == 0


def port_open(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1)
    try:
        return s.connect_ex(("127.0.0.1", int(port))) == 0
    finally:
        s.close()


def wait_for_port(port, seconds=25):
    end = time.time() + seconds
    while time.time() < end:
        if port_open(port):
            return True
        time.sleep(1)
    return False


def get_system_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))                  # no traffic is sent; it only picks the route
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            ip = socket.gethostbyname(socket.gethostname())
            return "" if ip.startswith("127.") else ip
        except Exception:
            return ""


# ── prompts ──────────────────────────────────────────────────────────────────
def ask(label, default=None, validator=None):
    """Prompt with an editable default. Enter = accept the default."""
    while True:
        hint = f" [{default}]" if default else ""
        value = input(f"  {label}{hint}: ").strip()
        if not value and default is not None:
            value = default
        if not value:
            print("     This value is required.")
            continue
        if validator:
            error = validator(value)
            if error:
                print(f"     {error}")
                continue
        return value


def ask_yes_no(label, default=True):
    hint = "Y/n" if default else "y/N"
    answer = input(f"  {label} [{hint}]: ").strip().lower()
    return default if answer == "" else answer in ("y", "yes")


# ── validators ───────────────────────────────────────────────────────────────
def v_code(v):
    return None if re.fullmatch(r"[A-Za-z0-9_-]{1,20}", v) else "Use letters, digits, - or _ only (max 20)."


def v_ip(v):
    try:
        ipaddress.ip_address(v)
        return None
    except ValueError:
        return "Enter a valid IP address, e.g. 192.168.1.10"


def v_port(v):
    return None if v.isdigit() and 1 <= int(v) <= 65535 else "Enter a port number between 1 and 65535."


def normalize_drive(v):
    """'d', 'D:', 'D:\\' -> 'D:\\'   (None if not a drive)"""
    m = re.fullmatch(r"([A-Za-z]):?[\\/]?", v.strip())
    return f"{m.group(1).upper()}:\\" if m else None


def v_drive(v):
    return None if normalize_drive(v) else "Enter a drive letter such as D or D:\\"


def v_existing_file(v):
    return None if os.path.isfile(v.strip().strip('"')) else "File not found."
