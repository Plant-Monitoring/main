"""Start Plant Monitor in Docker on Linux, macOS or Windows.

    python docker/run.py                    API + GUI + web UI
    python docker/run.py --sensor           also share the STM32 (automatic port)
    python docker/run.py --sensor COM3      ... on a given port

Ctrl+C stops everything.
"""
import argparse
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

DOCKER_DIR = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose", "-f", str(DOCKER_DIR / "docker-compose.yml")]
GUI_URL = "http://localhost:6080"


def gui_ready():
    try:
        with urllib.request.urlopen(GUI_URL, timeout=2):
            return True
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser(description="Start Plant Monitor in Docker.")
    parser.add_argument("--sensor", nargs="?", const="auto", metavar="PORT",
                        help="share the STM32 with the container")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    if shutil.which("docker") is None:
        sys.exit("Docker is not installed: https://docs.docker.com/get-docker/")
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        sys.exit("Docker is not running (or you may not use it). Start Docker and try again.")

    bridge = None
    try:
        if args.sensor:
            cmd = [sys.executable, "-u", str(DOCKER_DIR / "serial_bridge.py")]
            if args.sensor != "auto":
                cmd += ["--port", args.sensor]
            bridge = subprocess.Popen(cmd)
            time.sleep(2)
            if bridge.poll() is not None:
                sys.exit("The sensor bridge did not start.")

        if subprocess.run(COMPOSE + ["up", "--build", "-d"]).returncode != 0:
            sys.exit("docker compose failed.")

        for _ in range(60):
            if gui_ready():
                break
            time.sleep(1)
        else:
            subprocess.run(COMPOSE + ["logs", "--tail", "50"])
            sys.exit("The GUI did not start.")

        print(f"\nPlant Monitor: {GUI_URL}   web UI: http://localhost:8080   (Ctrl+C to stop)\n", flush=True)
        if not args.no_browser:
            webbrowser.open(GUI_URL)
        subprocess.run(COMPOSE + ["logs", "-f"])
    except KeyboardInterrupt:
        pass
    finally:
        if bridge is not None:
            bridge.terminate()
        subprocess.run(COMPOSE + ["down"])


if __name__ == "__main__":
    main()
