"""Share the STM32 serial port over TCP so the GUI container can read it.

Docker Desktop (macOS/Windows) cannot pass USB devices to containers, so this
runs on the host, on any OS:

    pip install pyserial
    python docker/serial_bridge.py                  (finds the board itself)
    python docker/serial_bridge.py --port COM3
"""
import argparse
import platform
import socket
import subprocess
import sys
import threading
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("pyserial is not installed. Run: python -m pip install pyserial")

ST_VENDOR_ID = 0x0483


def find_port():
    ports = [p for p in list_ports.comports() if p.vid is not None]
    ports.sort(key=lambda p: p.vid != ST_VENDOR_ID)
    return ports[0].device if ports else None


def docker_gateway():
    """Address of the host as containers see it on native Linux Docker."""
    try:
        out = subprocess.run(
            ["docker", "network", "inspect", "bridge",
             "-f", "{{(index .IPAM.Config 0).Gateway}}"],
            capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def open_server(listen, tcp_port):
    if listen:
        return socket.create_server((listen, tcp_port))
    # Docker Desktop forwards host.docker.internal to the host's loopback.
    # Native Linux Docker uses the bridge gateway. Neither is open to the LAN.
    if platform.system() == "Linux":
        gateway = docker_gateway()
        if gateway:
            try:
                return socket.create_server((gateway, tcp_port))
            except OSError as ex:
                print(f"[bridge] {gateway}:{tcp_port} not usable ({ex}), using 127.0.0.1")
    return socket.create_server(("127.0.0.1", tcp_port))


class Bridge:
    def __init__(self):
        self._clients = set()
        self._lock = threading.Lock()

    def accept_loop(self, server):
        while True:
            client, addr = server.accept()
            client.settimeout(2)
            with self._lock:
                self._clients.add(client)
            print(f"[bridge] client connected: {addr[0]}")

    def send(self, data):
        with self._lock:
            clients = list(self._clients)
        for client in clients:
            try:
                client.sendall(data)
            except OSError:
                with self._lock:
                    self._clients.discard(client)
                client.close()
                print("[bridge] client disconnected")

    def serial_loop(self, port, baud):
        waiting = False
        while True:
            device = port or find_port()
            if device is None:
                if not waiting:
                    print("[bridge] no USB serial device found, waiting for one ...")
                    waiting = True
                time.sleep(2)
                continue
            try:
                with serial.serial_for_url(device, baud, timeout=1) as ser:
                    print(f"[bridge] reading {device} at {baud} baud")
                    waiting = False
                    while True:
                        data = ser.readline()
                        if data:
                            self.send(data)
            except (serial.SerialException, OSError) as ex:
                if not waiting:
                    print(f"[bridge] {device}: {ex}, retrying ...")
                    waiting = True
                time.sleep(2)


def main():
    parser = argparse.ArgumentParser(description="Share the STM32 serial port over TCP.")
    parser.add_argument("--port", help="COM3, /dev/cu.usbmodem1101, /dev/ttyACM0 (default: automatic)")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--listen", help="address to listen on (default: automatic)")
    parser.add_argument("--tcp-port", type=int, default=7777)
    args = parser.parse_args()

    server = open_server(args.listen, args.tcp_port)
    print("[bridge] listening on {}:{}".format(*server.getsockname()[:2]))
    bridge = Bridge()
    threading.Thread(target=bridge.accept_loop, args=(server,), daemon=True).start()
    try:
        bridge.serial_loop(args.port, args.baud)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
