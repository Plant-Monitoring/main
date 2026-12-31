"""Sensor inputs: STM32 over a serial port and light-data files (.bin / .npz)."""

from __future__ import annotations

import io
import re
import threading
import time
from pathlib import Path

import numpy as np

_KEYS = {
    "lux": "lux", "light": "lux", "l": "lux",
    "temp": "temp", "temperature": "temp", "t": "temp",
    "moisture": "moisture", "soil": "moisture", "m": "moisture", "hum": "moisture",
}


def parse_line(line: str) -> dict[str, float]:
    """Parse one sensor line.

    Accepted formats:
      ``lux=812.4,temp=22.1,moisture=64``  (any separator, keys case-insensitive)
      ``812.4,22.1,64``                    (lux, temp, moisture — trailing fields optional)
      ``812.4``                            (lux only)
    """
    line = line.strip()
    if not line:
        return {}
    pairs = re.findall(r"([A-Za-z_]+)\s*[=:]\s*(-?\d+(?:\.\d+)?)", line)
    if pairs:
        out = {}
        for k, v in pairs:
            key = _KEYS.get(k.lower())
            if key:
                out[key] = float(v)
        return out
    nums = re.findall(r"-?\d+(?:\.\d+)?", line)
    return {k: float(v) for k, v in zip(("lux", "temp", "moisture"), nums)}


def parse_light_file(name: str, data: bytes) -> list[float]:
    """Same formats as the Tkinter dashboard: .npz (all arrays) or raw float32 .bin."""
    ext = Path(name).suffix.lower()
    if ext == ".npz":
        loaded = np.load(io.BytesIO(data), allow_pickle=False)
        values: list[float] = []
        for key in loaded.files:
            arr = np.asarray(loaded[key], dtype=float).ravel()
            values.extend(arr[np.isfinite(arr)].tolist())
        return values
    if ext == ".bin":
        arr = np.frombuffer(data[: len(data) // 4 * 4], dtype=np.float32).astype(float)
        return arr[np.isfinite(arr)].tolist()
    raise ValueError("Unsupported file type, use .bin or .npz")


class SerialSensor:
    """Background reader for the STM32 board; keeps the latest values in `latest`."""

    def __init__(self, port: str, baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.latest: dict[str, float] = {}
        self.updated = 0.0
        self.error: str | None = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> "SerialSensor":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()

    @property
    def connected(self) -> bool:
        return self.error is None and time.time() - self.updated < 10

    def _run(self) -> None:
        try:
            import serial
        except ImportError:
            self.error = "pyserial is not installed"
            return
        while not self._stop.is_set():
            try:
                with serial.serial_for_url(self.port, self.baudrate, timeout=1) as ser:
                    self.error = None
                    while not self._stop.is_set():
                        raw = ser.readline().decode("utf-8", errors="ignore")
                        values = parse_line(raw)
                        if values:
                            self.latest.update(values)
                            self.updated = time.time()
            except Exception as ex:
                self.error = str(ex)
                self._stop.wait(3)
