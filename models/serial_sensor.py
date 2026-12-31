"""Live light readings from the STM32.

The port can be a real one (COM3, /dev/ttyACM0, /dev/cu.usbmodem1101) or
socket://host:port, which is how the Docker container reaches the board through
docker/serial_bridge.py.
"""
import os
import re
import threading
import time
from collections import deque

SERIAL_PORT = os.environ.get("PLANT_SERIAL_PORT", "")
SERIAL_BAUD = int(os.environ.get("PLANT_SERIAL_BAUD", "115200"))
# Firmware line "A1: 812, A2: 40, A3: 7, t: 23": which channel is the light sensor
SENSOR_CHANNEL = os.environ.get("PLANT_SENSOR_CHANNEL", "A1")

_LUX_KEYS = ("lux", "light", "l")
_PAIR = re.compile(r"([A-Za-z_]\w*)\s*[=:]\s*(-?\d+(?:\.\d+)?)")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def parse_light(line, channel=SENSOR_CHANNEL):
    """Return (value, unit) for one line, or None. Unit is "lx" or "raw <channel>".

    Accepts "lux=812.4,temp=22.1", "812.4,22.1,64" (light first) and the STM32
    firmware format "A1: 812, A2: 40, A3: 7, t: 23" (raw 12-bit ADC values).
    """
    line = line.strip()
    pairs = {k.lower(): float(v) for k, v in _PAIR.findall(line)}
    if pairs:
        for key in _LUX_KEYS:
            if key in pairs:
                return pairs[key], "lx"
        if channel.lower() in pairs:
            return pairs[channel.lower()], f"raw {channel}"
        return None
    match = _NUMBER.match(line)
    return (float(match.group()), "lx") if match else None


def find_port():
    from serial.tools import list_ports
    ports = [p for p in list_ports.comports() if p.vid is not None]
    ports.sort(key=lambda p: p.vid != 0x0483)  # STMicroelectronics first
    return ports[0].device if ports else None


class SerialSensor:
    """Reads the board in a background thread and reconnects when it is lost."""

    def __init__(self, port=SERIAL_PORT, baud=SERIAL_BAUD, keep=2000):
        self.port = port
        self.baud = baud
        self.values = deque(maxlen=keep)
        self.unit = "lx"
        self.count = 0
        self.updated = 0.0
        self.status = "Connecting to the sensor..."
        self._stop = threading.Event()

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()
        return self

    def stop(self):
        self._stop.set()

    def _run(self):
        try:
            import serial
        except ImportError:
            self.status = "pyserial is not installed (pip install pyserial)"
            return
        while not self._stop.is_set():
            try:
                port = self.port or find_port()
                if port is None:
                    raise OSError("no USB serial device found")
                with serial.serial_for_url(port, self.baud, timeout=1) as ser:
                    self.status = "Connected, waiting for readings..."
                    self._read(ser)
            except Exception as ex:
                self.status = f"Sensor not available: {ex}"
                self._stop.wait(3)

    def _read(self, ser):
        pending = b""
        while not self._stop.is_set():
            # A timeout can end a read in the middle of a line, so keep the rest.
            pending += ser.readline()
            if not pending.endswith(b"\n"):
                pending = pending[-1024:]
                continue
            reading = parse_light(pending.decode("utf-8", errors="ignore"))
            pending = b""
            if reading:
                value, self.unit = reading
                self.values.append(value)
                self.count += 1
                self.updated = time.time()
                self.status = "Live"
