import argparse
import os
import sys
import traceback


def _console():
    """UTF-8 console so the check marks display; harmless if unsupported."""
    if sys.platform == "win32":
        os.system("chcp 65001 >nul")
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


_console()

import config                                                     # noqa: E402
from app import client_install, config_step                      # noqa: E402
from app.common import ask, ask_yes_no, is_admin, log            # noqa: E402
from app.java_check import ensure_java                           # noqa: E402

LINE = "=" * 60


def _pause():
    if sys.platform == "win32":
        os.system("pause")


def _fail(message, exc=None):
    print(f"\n  ❌ {message}")
    if exc is not None:
        try:
            with open(os.path.join(config.LOG_DIR, "cbs_appletless_error.log"), "a", encoding="utf-8") as f:
                f.write(traceback.format_exc() + "\n")
            print(f"     Details saved in {os.path.join(config.LOG_DIR, 'cbs_appletless_error.log')}")
        except Exception:
            pass
    print("     Please contact your IT administrator.\n")
    _pause()
    sys.exit(1)


def run_uninstall():
    print("\n  Uninstall the appletless client")
    install_dir = os.path.abspath(ask("Install folder", default=client_install.default_install_dir()))
    print("  This stops the client, removes the auto-start, the firewall rule and the install folder.")
    print("  config.dat in the user's home folder is NOT removed.")
    if not ask_yes_no("Continue?"):
        print("  Cancelled.")
        return
    ok = client_install.uninstall(install_dir)
    log({"action": "uninstall", "install_dir": install_dir, "removed": ok})
    print("  ✅ Uninstalled." if ok else "  ⚠️  Uninstall finished, but the install folder could not be fully removed.")


def main():
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--uninstall", action="store_true", help="remove the appletless client and its auto-start")
    args, _ = parser.parse_known_args()

    os.system("cls" if os.name == "nt" else "clear")
    print(LINE)
    print("       CBS V2 APPLETLESS CLIENT SETUP")
    print("       Version 1.0  |  IT Department")
    print(LINE)

    if not is_admin():
        _fail("Administrator rights are required." if sys.platform == "win32"
              else "Run as root:  sudo python3 main.py")

    if args.uninstall:
        run_uninstall()
        _pause()
        return

    # Step 1 - Java
    print("\n  [Step 1/4] Checking Java...")
    java_ok, java_version = ensure_java()
    if not java_ok:
        _fail("Java 8 or newer is required for the appletless client.")

    # Step 2 + 3 - ask everything first, then confirm once
    print("\n  [Step 2/4] Configuration details...")
    try:
        cfg_inputs = config_step.collect_config_inputs()
        print("\n  [Step 3/4] Client settings...")
        settings = client_install.collect_install_settings()
    except KeyboardInterrupt:
        _fail("Cancelled by user.")

    print("\n  ── Please confirm ───────────────────────────────────────────")
    for line in config_step.describe(cfg_inputs) + client_install.describe(settings):
        print(f"  {line}")
    if not ask_yes_no("\n  Proceed?"):
        print("  Cancelled.")
        _pause()
        return

    # Step 4 - do it
    print("\n  [Step 4/4] Installing...")
    try:
        config_src = config_step.create_config(cfg_inputs)
        results = client_install.install(settings, config_src, java_version)
    except Exception as e:
        _fail(f"Installation failed: {e}", e)

    ok = results["files"] and bool(results["config_dat"]) and results["autostart"] and results["listening"]
    log({"action": "install", "port": settings["port"], "install_dir": settings["install_dir"],
         "java": java_version, "results": results})

    print("\n" + LINE)
    if ok:
        print("  ✅ SETUP COMPLETE - the appletless client is installed and running.")
    else:
        print("  ⚠️  SETUP FINISHED WITH WARNINGS - review the lines marked ⚠️ above.")
    print(LINE + "\n")
    _pause()


if __name__ == "__main__":
    main()
