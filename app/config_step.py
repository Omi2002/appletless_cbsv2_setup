"""Collects the config details (or an existing config file) and produces the file to install."""
import os

import config
from app.common import (ask, get_system_ip, normalize_drive, v_code, v_drive, v_existing_file, v_ip)
from app.config_file import read_config, write_config, common_path, find_key


def collect_config_inputs():
    print("\n  ── Client configuration (Enter = accept value in [ ]) ───────")
    print("    1) Create a new config from details")
    print("    2) Use an existing config file (for example one made earlier by Config Creator)")
    choice = ask("Select", default="1", validator=lambda v: None if v in ("1", "2") else "Enter 1 or 2.")

    if choice == "2":
        path = os.path.abspath(ask("Path of the existing config file", validator=v_existing_file).strip('"'))
        return {"mode": "existing", "path": path}

    bank = ask("Customer (Bank) Code", validator=v_code).upper()
    branch = ask("Branch Code", validator=v_code).upper()
    system_ip = ask("System IP (auto-detected, editable)", default=get_system_ip() or None, validator=v_ip)
    server_ip = ask("Server IP", default=config.DEFAULT_SERVER_IP, validator=v_ip)
    local_ip = ask("Local Server IP", default=server_ip, validator=v_ip)
    drive = normalize_drive(ask("Local Drive", default=config.DEFAULT_LOCAL_DRIVE, validator=v_drive))
    return {"mode": "new", "bank": bank, "branch": branch, "system_ip": system_ip,
            "server_ip": server_ip, "local_ip": local_ip, "drive": drive}


def describe(c):
    if c["mode"] == "existing":
        return [f"Config file         : {c['path']}  (existing)"]
    return [f"Customer (Bank) Code : {c['bank']}",
            f"Branch Code          : {c['branch']}",
            f"System IP            : {c['system_ip']}",
            f"Server IP            : {c['server_ip']}",
            f"Local Server IP      : {c['local_ip']}",
            f"Local Drive          : {c['drive']}   (common path {common_path(c['drive'], c['bank'], c['branch'])})"]


def create_config(c):
    """Returns the path of the config file to install. A copy of a new file is kept in output\\."""
    if c["mode"] == "existing":
        try:
            read_config(c["path"], find_key(config.CONFIG_CREATOR_JAR))
        except Exception:
            print("  ⚠️  Could not read that file with the Config Creator key - installing it anyway.")
        return c["path"]

    path, key = write_config(config.CONFIG_BACKUP_DIR, c["bank"], c["branch"], c["server_ip"],
                             c["local_ip"], c["drive"], config.CONFIG_CREATOR_JAR)
    stored = read_config(path, key)
    expected = {"branch": c["branch"], "branch.server.ip": c["server_ip"], "local.server.ip": c["local_ip"],
                "common_path": common_path(c["drive"], c["bank"], c["branch"])}
    if stored != expected:
        raise RuntimeError("Config file was written but could not be verified.")
    print(f"  ✓ Config created and verified (copy kept in {config.CONFIG_BACKUP_DIR})")
    return path
