"""Process-wide services shared by every browser tab."""

from __future__ import annotations

import asyncio
import time

from . import config
from .core.api_client import PlantApi
from .core.sensors import SerialSensor
from .core.state import Simulation

sim = Simulation(config.DATA_DIR)
api = PlantApi(config.API_URL)
serial_sensor: SerialSensor | None = None

water_events = 0  # bumped on every watering so each open tab can animate it
api_status: dict = {"online": False, "detail": "not checked yet", "models": {}}
movement_log: list[tuple[str, str]] = []


def log_movement(text: str) -> None:
    movement_log.insert(0, (time.strftime("%H:%M:%S"), text))
    del movement_log[20:]


def water_now() -> bool:
    global water_events
    if sim.water():
        water_events += 1
        return True
    return False


async def _sim_loop() -> None:
    global water_events
    last = time.monotonic()
    last_record = 0.0
    prev_lux: float | None = None
    while True:
        await asyncio.sleep(0.5)
        now = time.monotonic()
        dt, last = now - last, now
        if serial_sensor is not None and serial_sensor.connected:
            sim.sensor_override = dict(serial_sensor.latest)
            sim.sensor_source = "stm32"
        else:
            sim.sensor_override = {}
            sim.sensor_source = "simulated"
        if sim.advance(dt):
            water_events += 1
        if now - last_record >= 2.0:
            last_record = now
            r = sim.record()
            if sim.sensor_source == "stm32" and prev_lux and prev_lux > 50:
                change = abs(r.lux - prev_lux) / prev_lux
                if change > 0.6:
                    log_movement(f"Light changed by {change:.0%} within 2 s, plant may have been moved")
            prev_lux = r.lux


async def _api_loop() -> None:
    while True:
        try:
            h = await api.health()
            api_status.update(online=True, detail=f"v{h.get('version', '?')}", models=h.get("models", {}))
        except Exception as ex:
            api_status.update(online=False, detail=str(ex), models={})
        await asyncio.sleep(15)


async def startup() -> None:
    global serial_sensor
    if config.SERIAL_PORT:
        serial_sensor = SerialSensor(config.SERIAL_PORT, config.SERIAL_BAUD).start()
    asyncio.create_task(_sim_loop())
    asyncio.create_task(_api_loop())


async def shutdown() -> None:
    if serial_sensor is not None:
        serial_sensor.stop()
    sim.save()
